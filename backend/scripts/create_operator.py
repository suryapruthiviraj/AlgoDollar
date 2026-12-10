from __future__ import annotations

import asyncio
import getpass

from sqlalchemy import func, select

from app.core.security import hash_password
from app.database.models import User
from app.database.session import async_session_maker, engine


async def _create_operator(email: str, password: str) -> int:
    normalized_email = email.strip().lower()
    if not normalized_email or "@" not in normalized_email:
        raise ValueError("Enter a valid email address.")
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    async with async_session_maker() as session:
        existing = await session.execute(
            select(User.id).where(func.lower(User.email) == normalized_email)
        )
        if existing.scalar_one_or_none() is not None:
            raise ValueError("An account with that email already exists.")

        user = User(
            email=normalized_email,
            hashed_password=hash_password(password),
            is_active=True,
        )
        session.add(user)
        await session.commit()
        return int(user.id)


def main() -> None:
    print("Create an AlgoDollar operator account")
    email = input("Email: ").strip()
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    try:
        user_id = asyncio.run(_create_operator(email, password))
    except Exception as exc:
        raise SystemExit(f"Could not create operator account: {exc}") from exc
    finally:
        asyncio.run(engine.dispose())

    print(f"Operator account created for {email.lower()} (user ID: {user_id}).")
    print(f"Set OPERATOR_USER_ID={user_id} in the backend environment before deployment.")


if __name__ == "__main__":
    main()
