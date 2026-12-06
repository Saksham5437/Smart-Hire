import re
import os
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, UserRole
from ..schemas import UserRegister, UserLogin, TokenResponse, UserResponse, ForgotPasswordRequest, ResetPasswordRequest
from ..security import hash_password, verify_password, create_access_token, hash_reset_token
from ..email_service import send_password_reset_email

router = APIRouter(prefix="/api/auth", tags=["Auth"])

def validate_password_rules(password: str, name: str = "", email: str = "") -> None:
    if not password or len(password) < 7:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 7 characters long."
        )
    if not re.search(r"[A-Z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase capital letter."
        )
    if not re.search(r"[a-z]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one lowercase letter."
        )
    if not re.search(r"\d", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one digit (0-9)."
        )
    if not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one symbol (e.g. !@#$%^&*)."
        )

    pwd_lower = password.lower()

    if name:
        name_tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9]+", name) if len(t) >= 2]
        for token in name_tokens:
            if token in pwd_lower:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Password must not include names used in your username or full name ('{token}')."
                )

    if email and "@" in email:
        email_username = email.split("@")[0].lower()
        if len(email_username) >= 3 and email_username in pwd_lower:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must not include your username."
            )


@router.post("/register", response_model=TokenResponse)
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    clean_name = user_in.name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name is required."
        )

    clean_email = user_in.email.strip().lower()
    existing = db.query(User).filter(User.email.ilike(clean_email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already taken."
        )

    # Validate password rules
    validate_password_rules(user_in.password, clean_name, clean_email)

    clean_phone = None
    if user_in.phone is not None and str(user_in.phone).strip():
        digits = re.sub(r"\D", "", str(user_in.phone))
        if len(digits) != 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number must be exactly 10 digits."
            )
        clean_phone = digits

    role_enum = UserRole.HR if user_in.role.lower() == "hr" else UserRole.CANDIDATE

    user = User(
        name=clean_name,
        email=clean_email,
        password_hash=hash_password(user_in.password),
        role=role_enum,
        phone=clean_phone,
        location=user_in.location,
        education=user_in.education,
        experience=user_in.experience,
        skills=user_in.skills,
        profile_summary=user_in.profile_summary,
        company=user_in.company,
        department=user_in.department,
        designation=user_in.designation
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already taken."
        )
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return {"access_token": token, "token_type": "bearer", "user": user}

@router.post("/login", response_model=TokenResponse)
def login(creds: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(creds.email).strip().lower()).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not verify_password(creds.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    # Validate portal / role restriction if requested
    if creds.role:
        expected_role = creds.role.strip().lower()
        if expected_role == "candidate" and user.role != UserRole.CANDIDATE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: This email belongs to an HR / Recruiter account. Please log in through the Recruiter Portal."
            )
        elif expected_role == "hr" and user.role != UserRole.HR:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: This email belongs to a Candidate account. Please log in through the Candidate Portal."
            )

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    # Always return the same response so the endpoint cannot be used to discover accounts.
    user = db.query(User).filter(User.email == str(payload.email).strip().lower()).first()
    if user:
        raw_token = secrets.token_urlsafe(48)
        user.password_reset_token_hash = hash_reset_token(raw_token)
        user.password_reset_expires_at = datetime.utcnow() + timedelta(minutes=30)
        db.commit()

        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
        reset_url = f"{frontend_url}/reset-password?token={raw_token}"
        try:
            delivered = send_password_reset_email(user.email, reset_url)
        except Exception:
            delivered = False
        if not delivered and os.getenv("APP_ENV", "development") != "development":
            raise HTTPException(status_code=503, detail="Email delivery is temporarily unavailable.")
        if not delivered:
            print(f"[DEV] Password reset link for {user.email}: {reset_url}")

    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_reset_token(payload.token)
    user = db.query(User).filter(User.password_reset_token_hash == token_hash).first()
    if not user or not user.password_reset_expires_at or user.password_reset_expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="This password reset link is invalid or has expired.")

    validate_password_rules(payload.password, user.name, user.email)
    user.password_hash = hash_password(payload.password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    db.commit()
    return {"message": "Password reset successfully. You can now sign in."}
