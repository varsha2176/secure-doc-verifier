from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
from typing import List

from ..database import get_db
from ..models import User, Document, VerificationLog, UserRole, DocumentStatus, RiskLevel
from ..schemas import UserResponse, DocumentResponse
from ..auth import get_current_active_user

router = APIRouter(prefix="/admin", tags=["Admin"])


def require_admin(current_user: User = Depends(get_current_active_user)):
    """Dependency — only admin can access"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


# ── Dashboard stats ────────────────────────────────────────────────────────────

@router.get("/dashboard")
def dashboard(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users         = db.query(User).count()
    total_documents     = db.query(Document).count()
    total_verifications = db.query(VerificationLog).count()

    pending_docs  = db.query(Document).filter(Document.status == DocumentStatus.PENDING).count()
    verified_docs = db.query(Document).filter(Document.status == DocumentStatus.VERIFIED).count()
    rejected_docs = db.query(Document).filter(Document.status == DocumentStatus.REJECTED).count()

    low_risk    = db.query(Document).filter(Document.risk_level == RiskLevel.LOW).count()
    medium_risk = db.query(Document).filter(Document.risk_level == RiskLevel.MEDIUM).count()
    high_risk   = db.query(Document).filter(Document.risk_level == RiskLevel.HIGH).count()

    week_ago       = datetime.utcnow() - timedelta(days=7)
    recent_uploads = db.query(Document).filter(Document.created_at >= week_ago).count()
    recent_users   = db.query(User).filter(User.created_at >= week_ago).count()

    avg_score = db.query(func.avg(Document.fraud_score)).scalar() or 0.0

    doc_types = db.query(
        Document.document_type,
        func.count(Document.id).label('count')
    ).group_by(Document.document_type).all()

    return {
        "total_users":         total_users,
        "total_documents":     total_documents,
        "total_verifications": total_verifications,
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
        "average_fraud_score": round(avg_score, 2),
        "document_types": [{"type": dt[0], "count": dt[1]} for dt in doc_types]
    }


# ── Get all documents with user info ─────────────────────────────────────────

@router.get("/documents")
def get_all_documents(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    risk_level: str = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = db.query(Document, User).join(User, Document.user_id == User.id)

    if status:
        query = query.filter(Document.status == status)
    if risk_level:
        query = query.filter(Document.risk_level == risk_level)

    results = query.order_by(desc(Document.created_at)).offset(skip).limit(limit).all()

    return [
        {
            "id":                   doc.id,
            "file_name":            doc.file_name,
            "document_type":        doc.document_type,
            "document_hash":        doc.document_hash,
            "fraud_score":          doc.fraud_score,
            "risk_level":           doc.risk_level.value,
            "status":               doc.status.value,
            "blockchain_verified":  doc.blockchain_verified,
            "blockchain_tx":        doc.blockchain_tx,
            "created_at":           doc.created_at,
            "verified_at":          doc.verified_at,
            "user_id":              user.id,
            "user_name":            user.name,
            "user_email":           user.email,
        }
        for doc, user in results
    ]


# ── ✅ APPROVE document ───────────────────────────────────────────────────────

@router.post("/approve/{doc_id}")
def approve_document(
    doc_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status      = DocumentStatus.VERIFIED
    doc.verified_at = datetime.utcnow()

    # Try blockchain registration on approval
    try:
        from ..services.blockchain_service import BlockchainService
        bc = BlockchainService()
        if bc.is_connected():
            result = bc.register_document(doc.document_hash)
            if result and result.get("success"):
                doc.blockchain_verified = True
                doc.blockchain_tx       = result.get("transaction_hash")
                doc.blockchain_hash     = doc.document_hash
    except Exception as e:
        print(f"Blockchain (non-critical): {e}")

    # Log
    log = VerificationLog(
        document_id=doc.id,
        verified_by=admin.email,
        result="verified"
    )
    db.add(log)
    db.commit()
    db.refresh(doc)

    return {
        "message":              "Document approved and registered",
        "document_id":          doc.id,
        "status":               doc.status.value,
        "blockchain_verified":  doc.blockchain_verified,
        "blockchain_tx":        doc.blockchain_tx
    }


# ── ✅ REJECT document ────────────────────────────────────────────────────────

@router.post("/reject/{doc_id}")
def reject_document(
    doc_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status      = DocumentStatus.REJECTED
    doc.verified_at = datetime.utcnow()

    log = VerificationLog(
        document_id=doc.id,
        verified_by=admin.email,
        result="rejected"
    )
    db.add(log)
    db.commit()

    return {"message": "Document rejected", "document_id": doc.id}


# ── Update status (generic) ───────────────────────────────────────────────────

@router.put("/documents/{document_id}/status")
def update_status(
    document_id: int,
    new_status: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status = new_status
    if new_status == DocumentStatus.VERIFIED:
        doc.verified_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)
    return {"message": "Updated", "status": new_status}


# ── Users ──────────────────────────────────────────────────────────────────────

@router.get("/users")
def get_all_users(
    skip: int = 0,
    limit: int = 100,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    users = db.query(User).offset(skip).limit(limit).all()
    return [
        {
            "id":         u.id,
            "name":       u.name,
            "email":      u.email,
            "role":       u.role.value,
            "is_active":  u.is_active,
            "created_at": u.created_at,
            "last_login": u.last_login
        }
        for u in users
    ]


# ── Verifications ──────────────────────────────────────────────────────────────

@router.get("/verifications")
def get_verifications(
    limit: int = 50,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    logs = db.query(VerificationLog).order_by(
        desc(VerificationLog.timestamp)
    ).limit(limit).all()

    return [
        {
            "id":          l.id,
            "document_id": l.document_id,
            "verified_by": l.verified_by,
            "result":      l.result,
            "timestamp":   l.timestamp
        }
        for l in logs
    ]


# ── Analytics ──────────────────────────────────────────────────────────────────

@router.get("/analytics")
def get_analytics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ranges = [("0-20",0,20),("20-40",20,40),("40-60",40,60),("60-80",60,80),("80-100",80,100)]
    dist = [
        {"range": lbl, "count": db.query(Document).filter(Document.fraud_score >= mn, Document.fraud_score < mx).count()}
        for lbl, mn, mx in ranges
    ]
    return {"fraud_score_distribution": dist}