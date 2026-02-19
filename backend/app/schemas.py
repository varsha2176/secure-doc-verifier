from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List
from .models import UserRole, DocumentStatus, RiskLevel


# ─── USER SCHEMAS ────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: str
    name: str

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role: Optional[UserRole] = UserRole.USER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─── TOKEN SCHEMAS ────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None


# ─── DOCUMENT SCHEMAS ─────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: int
    user_id: int
    file_name: str
    document_type: str
    document_hash: str
    fraud_score: float
    risk_level: RiskLevel
    status: DocumentStatus
    blockchain_verified: bool
    blockchain_tx: Optional[str] = None
    created_at: datetime
    verified_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class DocumentVerification(BaseModel):
    valid: bool
    fraud_score: float
    risk_level: str
    status: str
    verified_at: Optional[datetime] = None
    blockchain_verified: bool = False
    blockchain_tx: Optional[str] = None
    message: str

class FraudAnalysis(BaseModel):
    fraud_score: float
    risk_level: RiskLevel
    ela_score: float
    format_valid: bool
    ocr_text: str
    details: dict