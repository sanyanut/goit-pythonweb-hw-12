"""
Contact service module.

Provides business logic for contact management, delegating
data access to :class:`ContactRepository`.
"""

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.contacts import ContactRepository
from src.schemas.contacts import ContactModel, ContactUpdate
from src.database.models import User

class ContactService:
    """
    Service layer for contact operations.

    :param db: An async SQLAlchemy session.
    """
    def __init__(self, db: AsyncSession):
        self.contacts_repository = ContactRepository(db)

    async def get_contacts(
        self,
        skip: int,
        limit: int,
        user: User,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
    ):
        """
        Retrieve a paginated, optionally filtered list of contacts.

        :param skip: Number of records to skip.
        :param limit: Maximum number of records to return.
        :param user: The owner of the contacts.
        :param first_name: Optional first name filter.
        :param last_name: Optional last name filter.
        :param email: Optional email filter.
        :returns: A list of ``Contact`` objects.
        """
        return await self.contacts_repository.get_contacts(
            skip, limit, user, first_name, last_name, email
        )

    async def get_upcoming_birthdays(self, user: User):
        """
        Retrieve contacts with birthdays in the next 7 days.

        :param user: The owner of the contacts.
        :returns: A list of ``Contact`` objects.
        """
        return await self.contacts_repository.get_upcoming_birthdays(user)

    async def get_contact(self, contact_id: int, user: User):
        """
        Retrieve a single contact by ID.

        :param contact_id: The contact's ID.
        :param user: The owner of the contact.
        :returns: The ``Contact`` object.
        :raises HTTPException: 404 if not found.
        """
        contact = await self.contacts_repository.get_contact_by_id(contact_id, user)
        if contact is None:
            raise HTTPException(status_code=404, detail="Contact not found")
        return contact

    async def create_contact(self, contact: ContactModel, user: User):
        """
        Create a new contact, checking for duplicates.

        :param contact: Contact data.
        :param user: The owner of the new contact.
        :returns: The newly created ``Contact`` object.
        :raises HTTPException: 400 if a contact with the same email or phone exists.
        """
        existing_contact = await self.contacts_repository.get_contact_by_email_or_phone(
            contact.email, contact.phone, user
        )

        if existing_contact:
            if existing_contact.email == contact.email:
                raise HTTPException(
                    status_code=400, detail="Contact with this email already exists"
                )

            if existing_contact.phone == contact.phone:
                raise HTTPException(
                    status_code=400, detail="Contact with this phone already exists"
                )

        return await self.contacts_repository.create_contact(contact, user)

    async def update_contact(self, contact_id: int, contact: ContactUpdate, user: User):
        """
        Update an existing contact.

        :param contact_id: The contact's ID.
        :param contact: Partial update data.
        :param user: The owner of the contact.
        :returns: The updated ``Contact`` object.
        :raises HTTPException: 404 if not found.
        """
        updated_contact = await self.contacts_repository.update_contact(
            contact_id, contact, user
        )

        if not updated_contact:
            raise HTTPException(status_code=404, detail="Contact not found")

        return updated_contact

    async def delete_contact(self, contact_id: int, user: User):
        """
        Delete a contact by ID.

        :param contact_id: The contact's ID.
        :param user: The owner of the contact.
        :returns: The deleted ``Contact`` object.
        :raises HTTPException: 404 if not found.
        """
        deleted_contact = await self.contacts_repository.delete_contact(contact_id, user)

        if not deleted_contact:
            raise HTTPException(status_code=404, detail="Contact not found")

        return deleted_contact
