"""
Database models module.

Defines SQLAlchemy ORM models for the Contacts application,
including ``Contact`` and ``User`` tables, as well as the ``Role`` enum.
"""

import enum
from datetime import date, datetime

from sqlalchemy import Integer, String, Date, DateTime, func, Column, Boolean, ForeignKey, UniqueConstraint, Enum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from typing import Optional


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy declarative models."""
    pass


class Role(enum.Enum):
    """
    Enumeration of user roles.

    :cvar user: Standard user with limited permissions.
    :cvar admin: Administrator with full permissions.
    """
    user = "user"
    admin = "admin"


class Contact(Base):
    """
    Represents a contact entry in the address book.

    Each contact belongs to a specific user and stores personal
    information such as name, email, phone, and birthday.

    :param id: Primary key.
    :param first_name: Contact's first name (max 50 chars).
    :param last_name: Contact's last name (max 50 chars).
    :param email: Contact's email address.
    :param phone: Contact's phone number in E.164 format.
    :param birth_date: Contact's date of birth.
    :param additional_data: Optional extra information.
    :param created_at: Timestamp of creation.
    :param updated_at: Timestamp of last update.
    :param user_id: Foreign key to the owning user.
    """
    __tablename__ = "contacts"
    __table_args__ = (
        UniqueConstraint("email", "user_id", name="uq_contact_email_per_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)

    email: Mapped[str] = mapped_column(String(50), index=True)
    phone: Mapped[str] = mapped_column(String(16))

    birth_date: Mapped[date] = mapped_column(Date)

    additional_data: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        "created_at", DateTime, default=func.now()
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        "updated_at", DateTime, nullable=True, onupdate=func.now()
    )
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    user: Mapped[Optional["User"]] = relationship("User", backref="contacts", lazy="joined")



class User(Base):
    """
    Represents a registered user of the application.

    :param id: Primary key.
    :param username: Unique username (max 50 chars).
    :param email: Unique email address.
    :param hashed_password: Bcrypt-hashed password.
    :param created_at: Timestamp of registration.
    :param avatar: URL to the user's avatar image.
    :param confirmed: Whether the user's email has been confirmed.
    :param refresh_token: Current refresh JWT token.
    :param role: User role (``user`` or ``admin``).
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(50), unique=True)
    hashed_password: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    avatar: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    refresh_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.user, nullable=False)
