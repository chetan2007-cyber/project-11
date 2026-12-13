import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.models.audit_log import AuditLog
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenPair


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.settings = get_settings()

    async def register(
        self,
        payload: RegisterRequest,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> tuple[User, TokenPair]:
        existing = await self.repo.get_by_email(payload.email)
        if existing:
            raise ConflictError("An account with this email already exists.", code="EMAIL_EXISTS")

        user = User(
            full_name=payload.full_name.strip(),
            email=payload.email.lower().strip(),
            password_hash=hash_password(payload.password),
            preferred_language=payload.preferred_language.value,
            timezone=payload.timezone,
        )
        await self.repo.create(user)

        tokens = await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)
        self.db.add(
            AuditLog(
                user_id=user.id,
                action="USER_REGISTERED",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
            )
        )
        await self.db.flush()
        return user, tokens

    async def login(
        self,
        payload: LoginRequest,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> tuple[User, TokenPair]:
        user = await self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise AuthenticationError("Invalid email or password.", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise AuthenticationError("User account is deactivated.", code="ACCOUNT_INACTIVE")

        tokens = await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)
        self.db.add(
            AuditLog(
                user_id=user.id,
                action="USER_LOGGED_IN",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
            )
        )
        await self.db.flush()
        return user, tokens

    async def refresh(
        self,
        refresh_token: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> TokenPair:
        payload = decode_refresh_token(refresh_token)
        jti = payload.get("jti")
        user_id_str = payload.get("sub")
        family_id = payload.get("family_id")
        if not jti or not user_id_str or not family_id:
            raise AuthenticationError("Malformed refresh token.", code="INVALID_REFRESH_TOKEN")

        session = await self.repo.get_session_by_jti(jti)
        if session is None or session.is_revoked:
            # Refresh token reuse detected -> revoke entire token family and persist before raising
            await self.repo.revoke_session_family(family_id)
            await self.db.commit()
            raise AuthenticationError("Refresh token has been revoked or reused.", code="REFRESH_TOKEN_REVOKED")

        user = await self.repo.get_by_id(uuid.UUID(user_id_str))
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive.", code="UNAUTHORIZED")

        # Rotate token: revoke old jti and issue new token in same family
        session.is_revoked = True
        await self.db.flush()
        return await self._issue_tokens(user, family_id=family_id, user_agent=user_agent, ip_address=ip_address)

    async def logout(
        self,
        user_id: uuid.UUID,
        refresh_token: Optional[str] = None,
        revoke_all: bool = False,
    ) -> None:
        if revoke_all:
            await self.repo.revoke_all_user_sessions(user_id)
        elif refresh_token:
            try:
                payload = decode_refresh_token(refresh_token)
                family_id = payload.get("family_id")
                if family_id:
                    await self.repo.revoke_session_family(family_id)
            except AuthenticationError:
                pass
        self.db.add(
            AuditLog(
                user_id=user_id,
                action="USER_LOGGED_OUT",
                resource_type="user",
                resource_id=str(user_id),
            )
        )
        await self.db.flush()

    async def create_password_reset_token(self, email: str) -> Optional[str]:
        import jwt
        from datetime import timedelta
        from app.utils.datetime_utils import utc_now

        user = await self.repo.get_by_email(email)
        if not user or not user.is_active:
            return None
        now = utc_now()
        payload = {
            "sub": str(user.id),
            "type": "password_reset",
            "iat": now,
            "exp": now + timedelta(minutes=30),
        }
        return jwt.encode(payload, self.settings.SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    async def reset_password(self, reset_token: str, new_password: str) -> None:
        import jwt

        try:
            payload = jwt.decode(reset_token, self.settings.SECRET_KEY, algorithms=[self.settings.JWT_ALGORITHM])
            if payload.get("type") != "password_reset":
                raise AuthenticationError("Invalid reset token.", code="INVALID_RESET_TOKEN")
            user_id = uuid.UUID(payload["sub"])
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError("Invalid or expired password reset token.", code="INVALID_RESET_TOKEN") from exc

        user = await self.repo.get_by_id(user_id)
        if not user:
            raise AuthenticationError("User not found.", code="USER_NOT_FOUND")
        user.password_hash = hash_password(new_password)
        await self.repo.revoke_all_user_sessions(user.id)
        self.db.add(
            AuditLog(
                user_id=user.id,
                action="PASSWORD_RESET",
                resource_type="user",
                resource_id=str(user.id),
            )
        )
        await self.db.flush()

    async def _issue_tokens(
        self,
        user: User,
        family_id: Optional[str] = None,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> TokenPair:
        access_token, _, _ = create_access_token(
            subject=str(user.id),
            extra_claims={"email": user.email, "lang": user.preferred_language},
        )
        refresh_token, refresh_jti, fam_id, refresh_exp = create_refresh_token(
            subject=str(user.id),
            family_id=family_id,
        )
        await self.repo.create_session(
            user_id=user.id,
            family_id=fam_id,
            refresh_jti=refresh_jti,
            expires_at=refresh_exp,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
