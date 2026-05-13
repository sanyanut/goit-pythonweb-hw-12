"""
Contact schemas module.

Defines Pydantic models for contact-related request/response
serialization in the Contacts API.
"""

from datetime import date, datetime
from typing import Optional, Annotated, Union

import phonenumbers
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from pydantic_extra_types.phone_numbers import PhoneNumberValidator

E164NumberType = Annotated[
    Union[str, phonenumbers.PhoneNumber], PhoneNumberValidator(number_format="E164")
]


class ContactBase(BaseModel):
    """
    Base schema for contact data shared across create/read operations.

    :param first_name: Contact's first name (max 50 chars).
    :param last_name: Contact's last name (max 50 chars).
    :param email: Contact's email address.
    :param phone: Phone number in E.164 format.
    :param birth_date: Date of birth.
    :param additional_data: Optional extra information (max 256 chars).
    """
    first_name: str = Field(max_length=50)
    last_name: str = Field(max_length=50)
    email: EmailStr
    phone: E164NumberType
    birth_date: date
    additional_data: Optional[str] = Field(default=None, max_length=256)


class ContactModel(ContactBase):
    """Schema for creating a new contact. Inherits all fields from :class:`ContactBase`."""
    pass


class ContactCreate(ContactBase):
    """Schema alias for contact creation. Inherits all fields from :class:`ContactBase`."""
    pass


class ContactUpdate(BaseModel):
    """
    Schema for partially updating a contact. All fields are optional.

    :param first_name: Updated first name.
    :param last_name: Updated last name.
    :param email: Updated email.
    :param phone: Updated phone number.
    :param birth_date: Updated date of birth.
    :param additional_data: Updated extra information.
    """
    first_name: str | None = Field(max_length=50, default=None)
    last_name: str | None = Field(max_length=50, default=None)
    email: EmailStr | None = None
    phone: E164NumberType | None = None
    birth_date: date | None = None
    additional_data: Optional[str] | None = Field(default=None, max_length=256)


class ContactResponse(ContactBase):
    """
    Schema for contact response including server-generated fields.

    :param id: Contact's unique identifier.
    :param created_at: Timestamp of creation.
    :param updated_at: Timestamp of last update, if any.
    """
    id: int
    created_at: datetime
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)
