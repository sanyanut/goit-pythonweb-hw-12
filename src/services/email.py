"""
Email service module.

Provides functions for sending transactional emails including
email confirmation and password reset messages.
"""

from pathlib import Path
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from fastapi_mail.errors import ConnectionErrors
from pydantic import EmailStr

from src.services.auth import create_email_token, create_password_reset_token
from src.conf.config import settings

conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
    TEMPLATE_FOLDER=Path(__file__).parent / 'templates',
)

async def send_email(email: EmailStr, username: str, host: str):
    """
    Send an email confirmation message to a newly registered user.

    :param email: Recipient's email address.
    :param username: The user's display name.
    :param host: Base URL of the application for building the confirmation link.
    """
    try:
        token_verification = await create_email_token({"sub": email})
        message = MessageSchema(
            subject="Confirm your email",
            recipients=[email],
            template_body={"host": host, "username": username, "token": token_verification},
            subtype=MessageType.html
        )

        fm = FastMail(conf)
        await fm.send_message(message, template_name="email_template.html")
    except ConnectionErrors as err:
        print(err)


async def send_password_reset_email(email: EmailStr, username: str, host: str):
    """
    Send a password reset email with a secure one-time link.

    The link contains a JWT token valid for 1 hour.

    :param email: Recipient's email address.
    :param username: The user's display name.
    :param host: Base URL of the application for building the reset link.
    """
    try:
        token = await create_password_reset_token({"sub": email})
        message = MessageSchema(
            subject="Password Reset Request",
            recipients=[email],
            template_body={"host": host, "username": username, "token": token},
            subtype=MessageType.html
        )

        fm = FastMail(conf)
        await fm.send_message(message, template_name="password_reset_template.html")
    except ConnectionErrors as err:
        print(err)
