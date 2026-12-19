"""Router for PostgreSQL-backed authentication operations."""

from auth import create_access_token, get_current_user
from edu_core.schemas.users import UserDto
from edu_core.services import UserService
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class AuthRegisterRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)
    name: str | None = None


class AuthLoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserDto


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: AuthRegisterRequest) -> AuthTokenResponse:
    """Register a new user in PostgreSQL and issue a JWT."""
    try:
        user = UserService().register_user(
            email=payload.email,
            password=payload.password,
            name=payload.name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=user)


@router.post("/login", response_model=AuthTokenResponse)
async def login(payload: AuthLoginRequest) -> AuthTokenResponse:
    """Authenticate email/password against PostgreSQL and issue a JWT."""
    user_service = UserService()
    try:
        user_service.ensure_demo_users()
        user = user_service.authenticate_user(
            email=payload.email,
            password=payload.password,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserDto)
async def get_current_user_info(
    current_user: UserDto = Depends(get_current_user),
) -> UserDto:
    """Get authenticated user information (requires auth)."""
    return current_user
