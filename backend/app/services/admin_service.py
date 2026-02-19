from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
from typing import Dict, List

from ..models import (
    User, Document, VerificationLog,
    DocumentStatus, RiskLevel
)


class AdminService:

    @staticmethod
    def get_dashboard_stats(db: Session) -> Dict:
        """Get admin dashboard statistics"""

        total_users       = db.query(User).count()
        total_documents   = db.query(Document).count()
        total_verifications = db.query(VerificationLog).count()

        pending_docs  = db.query(Document).filter(Document.status == DocumentStatus.PENDING).count()
        verified_docs = db.query(Document).filter(Document.status == DocumentStatus.VERIFIED).count()
        rejected_docs = db.query(Document).filter(Document.status == DocumentStatus.REJECTED).count()

        low_risk    = db.query(Document).filter(Document.risk_level == RiskLevel.LOW).count()
        medium_risk = db.query(Document).filter(Document.risk_level == RiskLevel.MEDIUM).count()
        high_risk   = db.query(Document).filter(Document.risk_level == RiskLevel.HIGH).count()

        week_ago = datetime.utcnow() - timedelta(days=7)

        recent_uploads = db.query(Document).filter(
            Document.created_at >= week_ago
        ).count()

        recent_users = db.query(User).filter(
            User.created_at >= week_ago
        ).count()

        avg_fraud_score = db.query(
            func.avg(Document.fraud_score)
        ).scalar() or 0.0

        doc_types = db.query(
            Document.document_type,
            func.count(Document.id).label('count')
        ).group_by(Document.document_type).all()

        return {
            "total_users":           total_users,
            "total_documents":       total_documents,
            "total_verifications":   total_verifications,
            "document_status": {
                "pending":  pending_docs,
                "verified": verified_docs,
                "rejected": rejected_docs
            },
            "risk_distribution": {
                "low":    low_risk,
                "medium": medium_risk,
                "high":   high_risk
            },
            "recent_activity": {
                "uploads_this_week":   recent_uploads,
                "new_users_this_week": recent_users
            },
            "average_fraud_score": round(avg_fraud_score, 2),
            "document_types": [
                {"type": dt[0], "count": dt[1]} for dt in doc_types
            ]
        }

    @staticmethod
    def get_all_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all users"""
        return db.query(User).offset(skip).limit(limit).all()

    @staticmethod
    def get_all_documents(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status: str = None,
        risk_level: str = None
    ) -> List[Document]:
        """Get all documents with optional filters"""
        query = db.query(Document)

        if status:
            query = query.filter(Document.status == status)
        if risk_level:
            query = query.filter(Document.risk_level == risk_level)

        return query.order_by(desc(Document.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def get_recent_verifications(
        db: Session,
        limit: int = 50
    ) -> List[VerificationLog]:
        """Get recent verifications"""
        return db.query(VerificationLog).order_by(
            desc(VerificationLog.timestamp)
        ).limit(limit).all()

    @staticmethod
    def update_document_status(
        db: Session,
        document_id: int,
        new_status: str
    ) -> Document:
        """Update document status"""
        document = db.query(Document).filter(
            Document.id == document_id
        ).first()

        if document:
            document.status = new_status
            if new_status == DocumentStatus.VERIFIED:
                document.verified_at = datetime.utcnow()
            db.commit()
            db.refresh(document)

        return document

    @staticmethod
    def get_fraud_analytics(db: Session) -> Dict:
        """Get fraud analytics"""

        score_ranges = [
            ("0-20",   0,  20),
            ("20-40",  20, 40),
            ("40-60",  40, 60),
            ("60-80",  60, 80),
            ("80-100", 80, 100)
        ]

        distribution = []
        for label, min_score, max_score in score_ranges:
            count = db.query(Document).filter(
                Document.fraud_score >= min_score,
                Document.fraud_score < max_score
            ).count()
            distribution.append({"range": label, "count": count})

        last_30_days = datetime.utcnow() - timedelta(days=30)

        daily_stats = db.query(
            func.date(Document.created_at).label('date'),
            func.count(Document.id).label('count')
        ).filter(
            Document.created_at >= last_30_days
        ).group_by(
            func.date(Document.created_at)
        ).all()

        return {
            "fraud_score_distribution": distribution,
            "daily_uploads": [
                {"date": str(s[0]), "count": s[1]}
                for s in daily_stats
            ]
        }