"""
Authentication API routes module.

Provides endpoints for user registration, login, token refresh,
email confirmation, and password reset.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Security, BackgroundTasks, Request
from fastapi.security import OAuth2PasswordRequestForm, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.db import get_db
from src.schemas.users import UserModel, UserResponse, TokenModel, RefreshTokenModel, RequestEmail, PasswordResetRequest, PasswordResetConfirm
from src.services.users import UserService
from src.services.auth import Hash, create_access_token, get_email_from_token, create_refresh_token, decode_refresh_token, get_email_from_password_reset_token
from src.services.email import send_email, send_password_reset_email
from src.services.cache import invalidate_user_cache

router = APIRouter(prefix="/auth", tags=["auth"])
hash_handler = Hash()
security = HTTPBearer()


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: UserModel, background_tasks: BackgroundTasks, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Register a new user account.

    Sends an email confirmation message in the background.

    :param body: User registration data.
    :param background_tasks: FastAPI background task manager.
    :param request: The incoming HTTP request (used for base URL).
    :param db: Async database session.
    :returns: The newly created user profile.
    :raises HTTPException: 409 if the email is already registered.
    """
    user_service = UserService(db)
    exist_user = await user_service.get_user_by_email(body.email)
    if exist_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Account already exists")
    body.password = hash_handler.get_password_hash(body.password)
    new_user = await user_service.create_user(body)
    background_tasks.add_task(send_email, new_user.email, new_user.username, str(request.base_url))
    return new_user


@router.post("/login", response_model=TokenModel)
async def login(body: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """
    Authenticate a user and return an access token.

    :param body: OAuth2 form with ``username`` (email) and ``password``.
    :param db: Async database session.
    :returns: JWT access token.
    :raises HTTPException: 401 for invalid credentials or unconfirmed email.
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_email(body.username)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email")
    if not hash_handler.verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")
    if not user.confirmed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email not confirmed")
    
    access_token = await create_access_token(data={"sub": user.email})
    refresh_token = await create_refresh_token(data={"sub": user.email})
    await user_service.update_token(user, refresh_token)
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/refresh_token", response_model=RefreshTokenModel)
async def refresh_token(credentials: HTTPAuthorizationCredentials = Security(security), db: AsyncSession = Depends(get_db)):
    """
    Refresh the access and refresh tokens using a valid refresh token.

    :param credentials: Bearer token from the Authorization header.
    :param db: Async database session.
    :returns: New access and refresh tokens.
    :raises HTTPException: 401 if the refresh token is invalid or revoked.
    """
    token = credentials.credentials
    email = await decode_refresh_token(token)
    user_service = UserService(db)
    user = await user_service.get_user_by_email(email)
    if user.refresh_token != token:
        await user_service.update_token(user, None)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    access_token = await create_access_token(data={"sub": email})
    refresh_token = await create_refresh_token(data={"sub": email})
    await user_service.update_token(user, refresh_token)
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@router.get("/confirmed_email/{token}")
async def confirmed_email(token: str, db: AsyncSession = Depends(get_db)):
    """
    Confirm a user's email address using a verification token.

    :param token: JWT email verification token from the confirmation link.
    :param db: Async database session.
    :returns: Confirmation status message.
    :raises HTTPException: 400 if the token is invalid.
    """
    email = await get_email_from_token(token)
    user_service = UserService(db)
    user = await user_service.get_user_by_email(email)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification error")
    if user.confirmed:
        return {"message": "Your email is already confirmed"}
    await user_service.confirmed_email(email)
    return {"message": "Email confirmed"}


@router.post("/request_email")
async def request_email(body: RequestEmail, background_tasks: BackgroundTasks, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Resend the email confirmation message.

    :param body: Request body containing the email address.
    :param background_tasks: FastAPI background task manager.
    :param request: The incoming HTTP request.
    :param db: Async database session.
    :returns: Status message.
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_email(body.email)
    if user.confirmed:
        return {"message": "Your email is already confirmed"}
    if user:
        background_tasks.add_task(send_email, user.email, user.username, str(request.base_url))
    return {"message": "Check your email for confirmation."}


@router.post("/password-reset/request")
async def request_password_reset(body: PasswordResetRequest, background_tasks: BackgroundTasks, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Request a password reset email.

    Always returns a success message to prevent email enumeration.

    :param body: Request body containing the email address.
    :param background_tasks: FastAPI background task manager.
    :param request: The incoming HTTP request.
    :param db: Async database session.
    :returns: Status message.
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_email(body.email)
    if user:
        background_tasks.add_task(send_password_reset_email, user.email, user.username, str(request.base_url))
    return {"message": "If your email is registered, you will receive a password reset link."}


@router.post("/password-reset/confirm/{token}")
async def confirm_password_reset(token: str, body: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    """
    Reset a user's password using a valid reset token.

    :param token: JWT password reset token from the reset email.
    :param body: Request body containing the new password.
    :param db: Async database session.
    :returns: Success message.
    :raises HTTPException: 422 if the token is invalid; 400 if user not found.
    """
    email = await get_email_from_password_reset_token(token)
    user_service = UserService(db)
    user = await user_service.get_user_by_email(email)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User not found")
    new_hashed_password = hash_handler.get_password_hash(body.new_password)
    await user_service.update_password(user, new_hashed_password)
    await invalidate_user_cache(email)
    return {"message": "Password has been reset successfully"}
