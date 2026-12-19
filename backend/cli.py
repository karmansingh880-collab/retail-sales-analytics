"""Flask commands: create-user and seed (sample data + demo accounts)."""

import click
from flask import Flask

from backend.database import SessionLocal
from backend.errors import DomainError
from backend.seed import DEMO_ACCOUNTS, create_demo_users, load_sample_data
from backend.services import auth as auth_service


# Creates an owner or staff account from the command line.
@click.command("create-user")
@click.argument("email")
@click.argument("password")
@click.option("--role", type=click.Choice(["owner", "staff"]), default="staff", show_default=True)
def create_user_command(email: str, password: str, role: str) -> None:
    with SessionLocal() as session:
        try:
            user = auth_service.create_user(session, email, password, role)
        except DomainError as error:
            raise click.ClickException(str(error))
    click.echo(f"Created {user.role}: {user.email}")


# Loads the sample data (replaces customers, products and sales) and adds the demo logins.
@click.command("seed")
def seed_command() -> None:
    with SessionLocal() as session:
        count = load_sample_data(session)
        create_demo_users(session)
    click.echo(f"Loaded sample data ({count} statements).")
    for email, password, role in DEMO_ACCOUNTS:
        click.echo(f"Demo {role}: {email} / {password}")


# Registers the commands on the app.
def register_commands(app: Flask) -> None:
    app.cli.add_command(create_user_command)
    app.cli.add_command(seed_command)
