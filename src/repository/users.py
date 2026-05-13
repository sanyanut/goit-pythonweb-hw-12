"""
User repository module.

Provides data access methods for the ``User`` model, handling
all direct database interactions for user management.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.database.models import User
from src.schemas.users import UserModel


class UserRepository:
    """
    Repository for user-related database operations.

    :param session: An async SQLAlchemy session.
    """
    def __init__(self, session: AsyncSession):
        self.db = session

    async def get_user_by_email(self, email: str) -> User | None:
        """
        Retrieve a user by their email address.

        :param email: The email to search for.
        :returns: The ``User`` object if found, otherwise ``None``.
        """
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(self, body: UserModel, avatar: str | None = None) -> User:
        """
        Create a new user record in the database.

        :param body: User registration data.
        :param avatar: Optional avatar URL (e.g., from Gravatar).
        :returns: The newly created ``User`` object.
        """
        data = body.model_dump()
        hashed_password = data.pop("password")
        new_user = User(**data, hashed_password=hashed_password, avatar=avatar)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return new_user

    async def confirmed_email(self, email: str) -> None:
        """
        Mark a user's email as confirmed.

        :param email: The email address to confirm.
        """
        user = await self.get_user_by_email(email)
        if user:
            user.confirmed = True
            await self.db.commit()

    async def update_avatar(self, email: str, url: str) -> User | None:
        """
        Update a user's avatar URL.

        :param email: The user's email address.
        :param url: The new avatar URL.
        :returns: The updated ``User`` object, or ``None`` if not found.
        """
        user = await self.get_user_by_email(email)
        if user:
            user.avatar = url
            await self.db.commit()
            await self.db.refresh(user)
        return user

    async def update_token(self, user: User, token: str | None) -> None:
        """
        Update or clear a user's refresh token.

        :param user: The user object to update.
        :param token: New refresh token string, or ``None`` to clear.
        """
        user.refresh_token = token
        await self.db.commit()

    async def update_password(self, user: User, hashed_password: str) -> None:
        """
        Update a user's password hash.

        :param user: The user object to update.
        :param hashed_password: The new bcrypt-hashed password.
        """
        user.hashed_password = hashed_password
        await self.db.commit()
