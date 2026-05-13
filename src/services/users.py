"""
User service module.

Provides business logic for user management, delegating
data access to :class:`UserRepository`.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from libgravatar import Gravatar

from src.repository.users import UserRepository
from src.schemas.users import UserModel
from src.database.models import User

class UserService:
    """
    Service layer for user operations.

    :param db: An async SQLAlchemy session.
    """
    def __init__(self, db: AsyncSession):
        self.repository = UserRepository(db)

    async def get_user_by_email(self, email: str) -> User | None:
        """
        Find a user by their email address.

        :param email: The email to search for.
        :returns: The ``User`` object or ``None``.
        """
        return await self.repository.get_user_by_email(email)

    async def create_user(self, body: UserModel) -> User:
        """
        Register a new user with a Gravatar avatar.

        :param body: User registration data.
        :returns: The newly created ``User`` object.
        """
        avatar = None
        try:
            g = Gravatar(body.email)
            avatar = g.get_image()
        except Exception as e:
            print(e)
        return await self.repository.create_user(body, avatar)

    async def confirmed_email(self, email: str) -> None:
        """
        Mark a user's email as confirmed.

        :param email: The email address to confirm.
        """
        await self.repository.confirmed_email(email)

    async def update_avatar(self, email: str, url: str) -> User | None:
        """
        Update a user's avatar URL.

        :param email: The user's email address.
        :param url: The new avatar URL.
        :returns: The updated ``User`` or ``None``.
        """
        return await self.repository.update_avatar(email, url)

    async def update_token(self, user: User, token: str | None) -> None:
        """
        Update or clear a user's refresh token.

        :param user: The user object.
        :param token: New refresh token or ``None``.
        """
        await self.repository.update_token(user, token)

    async def update_password(self, user: User, hashed_password: str) -> None:
        """
        Update a user's password.

        :param user: The user object.
        :param hashed_password: The new bcrypt-hashed password.
        """
        await self.repository.update_password(user, hashed_password)
