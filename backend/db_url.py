"""Builds the SQLAlchemy engine; adds verified TLS when DATABASE_URL asks for it (TiDB Cloud).

Local Docker MySQL: a URL without ssl_ca connects exactly as before (no TLS settings).
TiDB / Render: add ?ssl_ca=/etc/ssl/certs/ca-certificates.crt to the URL. The server certificate
and host name are always verified. If that file does not exist (for example on Windows), the
operating system's own CA store is used instead, so the same URL works on both.
"""

import ssl
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine, make_url

# Query parameters this module consumes (they must not reach the driver as plain strings).
_TLS_PARAMS = ("ssl_ca", "ssl_verify_cert", "ssl_verify_identity")


# Returns an SSL context that verifies the server certificate and its host name.
def build_tls_context(ca_path: str | None) -> ssl.SSLContext:
    if ca_path and Path(ca_path).is_file():
        context = ssl.create_default_context(cafile=ca_path)
    else:
        context = ssl.create_default_context()  # the operating system's CA store
    # Python 3.13 turned on VERIFY_X509_STRICT; PyMySQL turns it off for its own contexts too.
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


# Refuses ssl_verify_cert=false / ssl_verify_identity=false: verification is never optional here.
def _reject_disabled_verification(query: dict[str, Any]) -> None:
    for name in ("ssl_verify_cert", "ssl_verify_identity"):
        if str(query.get(name, "true")).lower() in ("false", "0", "no", "off"):
            raise ValueError(f"{name}=false is not allowed: TLS certificate checks cannot be turned off.")


# Splits DATABASE_URL into a clean URL and the driver's connect_args ({} when TLS is not requested).
def prepare_url(database_url: str) -> tuple[URL, dict[str, Any]]:
    url = make_url(database_url)
    query = dict(url.query)
    if not any(name in query for name in _TLS_PARAMS):
        return url, {}
    _reject_disabled_verification(query)
    context = build_tls_context(query.get("ssl_ca"))
    return url.difference_update_query(_TLS_PARAMS), {"ssl": context}


# Creates the engine; recycling connections keeps a serverless database from dropping idle ones.
def build_engine(database_url: str) -> Engine:
    url, connect_args = prepare_url(database_url)
    return create_engine(url, pool_pre_ping=True, pool_recycle=280, connect_args=connect_args)
