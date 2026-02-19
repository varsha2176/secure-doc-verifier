from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from .database import Base


class UserRole(str, enum.Enum):
    USER = "user"
    VERIFIER = "verifier"
    ADMIN = "admin"


class DocumentStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class NotificationStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"
    PENDING = "pending"


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    name          = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role          = Column(Enum(UserRole), default=UserRole.USER)
    api_key       = Column(String, unique=True, nullable=True)
    is_active     = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    created_at    = Column(DateTime, default=datetime.utcnow)
    last_login    = Column(DateTime, nullable=True)

    documents     = relationship("Document", back_populates="owner")
    notifications = relationship("Notification", back_populates="user")


class Document(Base):
    __tablename__ = "documents"

    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, ForeignKey("users.id"))
    file_path     = Column(String, nullable=False)
    file_name     = Column(String, nullable=False)
    document_type = Column(String, nullable=False)
    document_hash = Column(String, unique=True, index=True, nullable=False)

    # Fraud scores
    fraud_score   = Column(Float, default=0.0)
    risk_level    = Column(Enum(RiskLevel), default=RiskLevel.LOW)

    # AI analysis
    ocr_text      = Column(Text, nullable=True)
    ela_score     = Column(Float, nullable=True)
    noise_score   = Column(Float, nullable=True)
    edge_score    = Column(Float, nullable=True)
    format_valid  = Column(Boolean, default=False)

    # Blockchain
    blockchain_hash     = Column(String, nullable=True)
    blockchain_tx       = Column(String, nullable=True)
    blockchain_verified = Column(Boolean, default=False)

    # Status
    status       = Column(Enum(DocumentStatus), default=DocumentStatus.PENDING)
    created_at   = Column(DateTime, default=datetime.utcnow)
    verified_at  = Column(DateTime, nullable=True)

    owner          = relationship("User", back_populates="documents")
    verifications  = relationship("VerificationLog", back_populates="document")
    fraud_details  = relationship("FraudDetail", back_populates="document", uselist=False)


class VerificationLog(Base):
    __tablename__ = "verification_logs"

    id          = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    verified_by = Column(String, nullable=False)
    result      = Column(String, nullable=False)
    ip_address  = Column(String, nullable=True)
    timestamp   = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="verifications")


class FraudDetail(Base):
    __tablename__ = "fraud_details"

    id          = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), unique=True)

    ela_analysis      = Column(String, nullable=True)
    noise_analysis    = Column(String, nullable=True)
    edge_analysis     = Column(String, nullable=True)
    metadata_analysis = Column(String, nullable=True)

    ml_prediction    = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)

    anomalies_detected  = Column(Text, nullable=True)
    suspicious_regions  = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="fraud_details")


class Notification(Base):
    __tablename__ = "notifications"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"))
    subject    = Column(String, nullable=False)
    message    = Column(Text, nullable=False)
    status     = Column(Enum(NotificationStatus), default=NotificationStatus.PENDING)
    sent_at    = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")


class BlockchainLog(Base):
    __tablename__ = "blockchain_logs"

    id               = Column(Integer, primary_key=True, index=True)
    document_hash    = Column(String, nullable=False)
    transaction_hash = Column(String, nullable=False)
    block_number     = Column(Integer, nullable=True)
    gas_used         = Column(Integer, nullable=True)
    status           = Column(String, nullable=False)
    created_at       = Column(DateTime, default=datetime.utcnow)