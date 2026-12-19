"""CRUD and PostgreSQL authentication service for managing users."""

import hashlib
import hmac
import secrets
from contextlib import contextmanager
from uuid import uuid4

from edu_db.models import Institution, User
from edu_db.session import get_session_factory
from sqlalchemy.exc import IntegrityError

from edu_core.exceptions import NotFoundError
from edu_core.schemas.users import UserDto

DEFAULT_INSTITUTION_ID = "11111111-1111-1111-1111-111111111111"


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"pbkdf2_sha256${salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$", 2)
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt, expected_hex = parts
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(derived.hex(), expected_hex)


class UserService:
    """Service for managing users and PostgreSQL authentication."""

    def __init__(self) -> None:
        """Initialize the user service."""
        pass

    def get_user(self, user_id: str) -> UserDto:
        """Get a user by ID."""
        with self._get_db_session() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise NotFoundError(f"User {user_id} not found")
            return self._model_to_dto(user)

    def get_user_by_email(self, email: str) -> UserDto | None:
        """Get a user by normalized email, or None if not found."""
        normalized = email.strip().lower()
        with self._get_db_session() as db:
            user = db.query(User).filter(User.email == normalized).first()
            return self._model_to_dto(user) if user else None

    def list_users(self) -> list[UserDto]:
        """List all users."""
        with self._get_db_session() as db:
            users = db.query(User).order_by(User.created_at.desc()).all()
            return [self._model_to_dto(user) for user in users]

    def delete_user(self, user_id: str) -> None:
        """Delete a user."""
        with self._get_db_session() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise NotFoundError(f"User {user_id} not found")

            db.delete(user)
            db.commit()

    def register_user(
        self,
        email: str,
        password: str,
        name: str | None = None,
        role: str = "student",
        institution_id: str | None = DEFAULT_INSTITUTION_ID,
    ) -> UserDto:
        """Register a new user in PostgreSQL."""
        normalized = email.strip().lower()
        with self._get_db_session() as db:
            existing = db.query(User).filter(User.email == normalized).first()
            if existing:
                raise ValueError("An account with this email already exists")

            if institution_id:
                inst = db.query(Institution).filter(Institution.id == institution_id).first()
                if not inst:
                    institution_id = None

            user = User(
                id=str(uuid4()),
                email=normalized,
                name=(name or normalized.split("@")[0]).strip(),
                password_hash=hash_password(password),
                role=role,
                institution_id=institution_id,
            )
            db.add(user)
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise ValueError("An account with this email already exists") from exc
            db.refresh(user)
            return self._model_to_dto(user)

    def authenticate_user(self, email: str, password: str) -> UserDto:
        """Authenticate an email/password pair against PostgreSQL."""
        normalized = email.strip().lower()
        with self._get_db_session() as db:
            user = db.query(User).filter(User.email == normalized).first()
            if not user or not verify_password(password, user.password_hash):
                raise ValueError("Invalid email or password")
            return self._model_to_dto(user)

    def ensure_demo_users(self) -> None:
        """Seed default institution and demo role accounts in PostgreSQL if missing."""
        demo_accounts = [
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "email": "admin@agentcampus.edu",
                "password": "admin123",
                "name": "System Administrator",
                "role": "admin",
            },
            {
                "id": "00000000-0000-0000-0000-000000000002",
                "email": "coordinator@agentcampus.edu",
                "password": "coord123",
                "name": "Dr. Sarah Connor",
                "role": "coordinator",
            },
            {
                "id": "00000000-0000-0000-0000-000000000003",
                "email": "faculty@agentcampus.edu",
                "password": "faculty123",
                "name": "Prof. Alan Turing",
                "role": "faculty",
            },
            {
                "id": "00000000-0000-0000-0000-000000000004",
                "email": "student@agentcampus.edu",
                "password": "student123",
                "name": "Alex Johnson",
                "role": "student",
            },
        ]
        with self._get_db_session() as db:
            inst = db.query(Institution).filter(Institution.id == DEFAULT_INSTITUTION_ID).first()
            if not inst:
                inst = Institution(
                    id=DEFAULT_INSTITUTION_ID,
                    name="AgentCampus MIT",
                    code="MIT-CS",
                    domain="mit.agentcampus.edu",
                    settings={},
                )
                db.add(inst)
                db.commit()

            for acc in demo_accounts:
                existing = db.query(User).filter(User.email == acc["email"]).first()
                if not existing:
                    db.add(
                        User(
                            id=acc["id"],
                            institution_id=DEFAULT_INSTITUTION_ID,
                            email=acc["email"],
                            name=acc["name"],
                            password_hash=hash_password(acc["password"]),
                            role=acc["role"],
                        )
                    )
                elif not existing.password_hash:
                    existing.password_hash = hash_password(acc["password"])
                    existing.role = acc["role"]
                    existing.institution_id = existing.institution_id or DEFAULT_INSTITUTION_ID
            db.commit()

    def get_or_create_user_from_token(
        self,
        user_id: str,
        email: str | None = None,
        name: str | None = None,
    ) -> UserDto:
        """Get or create a user from JWT token data."""
        with self._get_db_session() as db:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if not user and email:
                    user = db.query(User).filter(User.email == email).first()

                if user:
                    updated = False
                    if email and user.email != email:
                        user.email = email
                        updated = True
                    if name and user.name != name:
                        user.name = name
                        updated = True

                    if updated:
                        db.commit()
                        db.refresh(user)

                    return self._model_to_dto(user)

                fallback_name = email.split("@")[0] if email else f"user_{user_id[:8]}"
                new_user = User(
                    id=user_id,
                    email=email,
                    name=name or fallback_name,
                )
                db.add(new_user)
                db.commit()
                db.refresh(new_user)
                return self._model_to_dto(new_user)
            except IntegrityError:
                db.rollback()
                existing = (
                    db.query(User)
                    .filter(
                        (User.id == user_id) | (User.email == email)
                        if email
                        else (User.id == user_id)
                    )
                    .first()
                )
                if existing:
                    return self._model_to_dto(existing)
                raise

    def _model_to_dto(self, user: User) -> UserDto:
        """Convert User model to UserDto."""
        return UserDto(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role or "student",
            institution_id=user.institution_id,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @contextmanager
    def _get_db_session(self):
        """Context manager for database sessions."""
        SessionLocal = get_session_factory()
        db = SessionLocal()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
