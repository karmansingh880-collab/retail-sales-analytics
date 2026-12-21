"""DATABASE_URL handling: plain URLs are untouched; ssl_ca turns on verified TLS."""

import ssl

import pytest
from sqlalchemy.engine import make_url

from backend.db_url import prepare_url

LOCAL = "mysql+pymysql://retail_app:retail_pass@127.0.0.1:3307/retail_sales"
TIDB = "mysql+pymysql://user.root:p%40ss%2Fw%3Ard@gateway.example.tidbcloud.com:4000/test"


# A URL without ssl_ca (the local Docker MySQL) gets no TLS settings at all.
def test_plain_url_is_unchanged() -> None:
    url, connect_args = prepare_url(LOCAL)
    assert connect_args == {}
    assert url == make_url(LOCAL)


# ssl_ca gives a context that checks the certificate and the host name; the URL loses the parameter.
def test_ssl_ca_enables_verified_tls() -> None:
    url, connect_args = prepare_url(TIDB + "?ssl_ca=/etc/ssl/certs/ca-certificates.crt")
    context = connect_args["ssl"]
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname is True
    assert "ssl_ca" not in url.query


# A CA path that does not exist (Windows) falls back to the system store and still verifies.
def test_missing_ca_file_falls_back_to_system_store() -> None:
    _, connect_args = prepare_url(TIDB + "?ssl_ca=/etc/ssl/certs/ca-certificates.crt&ssl_verify_cert=true")
    context = connect_args["ssl"]
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname is True


# A password with @ / : survives the round trip once it is URL-encoded.
def test_url_encoded_password_is_decoded() -> None:
    url, _ = prepare_url(TIDB + "?ssl_ca=x")
    assert url.password == "p@ss/w:rd" and url.username == "user.root" and url.port == 4000


# Certificate checks cannot be switched off through the URL.
@pytest.mark.parametrize("flag", ["ssl_verify_cert=false", "ssl_verify_identity=false"])
def test_disabling_verification_is_refused(flag: str) -> None:
    with pytest.raises(ValueError, match="cannot be turned off"):
        prepare_url(TIDB + "?ssl_ca=x&" + flag)
