"""
Contact management API routes module.

Provides CRUD endpoints for managing personal contacts
and searching for upcoming birthdays.
"""

from typing import List

from fastapi import APIRouter, status, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.db import get_db
from src.database.models import User
from src.schemas.contacts import ContactResponse, ContactModel, ContactUpdate
from src.services.contacts import ContactService
from src.services.auth import get_current_user

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("/birthdays", response_model=list[ContactResponse])
async def get_upcoming_birthdays(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Get contacts with birthdays in the next 7 days.

    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: List of contacts with upcoming birthdays.
    """
    contact_service = ContactService(db=db)
    return await contact_service.get_upcoming_birthdays(current_user)


@router.get("/", response_model=list[ContactResponse])
async def get_contacts(
    first_name: str | None = Query(default=None, description="Search by first name"),
    last_name: str | None = Query(default=None, description="Search by last name"),
    email: str | None = Query(default=None, description="Search by exact or partial email"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a paginated list of contacts, optionally filtered.

    :param first_name: Filter by first name (partial match).
    :param last_name: Filter by last name (partial match).
    :param email: Filter by email (partial match).
    :param skip: Number of records to skip (default: 0).
    :param limit: Maximum records to return (default: 100, max: 100).
    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: List of matching contacts.
    """
    contact_service = ContactService(db=db)
    contacts = await contact_service.get_contacts(skip, limit, current_user, first_name, last_name, email)
    return contacts


@router.post("/", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(contact: ContactModel, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Create a new contact.

    :param contact: Contact data.
    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: The newly created contact.
    :raises HTTPException: 400 if a duplicate email or phone exists.
    """
    contact_service = ContactService(db=db)
    return await contact_service.create_contact(contact, current_user)


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(contact_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Get a single contact by ID.

    :param contact_id: The contact's unique identifier.
    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: The contact data.
    :raises HTTPException: 404 if not found.
    """
    contact_service = ContactService(db=db)
    contact = await contact_service.get_contact(contact_id, current_user)
    return contact


@router.put("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: int, contact: ContactUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """
    Update an existing contact.

    :param contact_id: The contact's unique identifier.
    :param contact: Partial update data.
    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: The updated contact.
    :raises HTTPException: 404 if not found.
    """
    contact_service = ContactService(db=db)
    new_contact = await contact_service.update_contact(contact_id, contact, current_user)
    return new_contact


@router.delete("/{contact_id}", response_model=ContactResponse)
async def delete_contact(contact_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Delete a contact by ID.

    :param contact_id: The contact's unique identifier.
    :param db: Async database session.
    :param current_user: The authenticated user.
    :returns: The deleted contact.
    :raises HTTPException: 404 if not found.
    """
    contact_service = ContactService(db=db)
    deleted_contact = await contact_service.delete_contact(contact_id, current_user)
    return deleted_contact
