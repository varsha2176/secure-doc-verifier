from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import User, Document
from ..schemas import DocumentResponse, DocumentVerification
from ..auth import get_current_active_user
from ..services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    use_blockchain: bool = Form(False),   # ✅ blockchain only on admin approval
    send_email: bool = Form(False),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    document = await DocumentService.upload_document(
        file, document_type, current_user, db,
        use_blockchain=False,  # ✅ never on upload — only on admin approve
        send_email=send_email
    )
    return document


@router.get("/my-documents")
def get_my_documents(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    docs = DocumentService.get_user_documents(current_user, db)
    result = []
    for d in docs:
        # ✅ Only show blockchain info after verified
        bc_verified = d.blockchain_verified if d.status.value == "verified" else False
        bc_tx       = d.blockchain_tx        if d.status.value == "verified" else None

        result.append({
            "id":                  d.id,
            "file_name":           d.file_name,
            "document_type":       d.document_type,
            "document_hash":       d.document_hash,
            "fraud_score":         d.fraud_score,
            "risk_level":          d.risk_level.value,
            "status":              d.status.value,
            "blockchain_verified": bc_verified,
            "blockchain_tx":       bc_tx,
            "created_at":          d.created_at,
            "verified_at":         d.verified_at
        })
    return result


@router.get("/document/{document_id}")
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    document = DocumentService.get_document_by_id(document_id, current_user, db)
    return document


@router.get("/verify/{document_hash}")
def verify_document(
    document_hash: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    from ..models import Document as DocModel
    doc = db.query(DocModel).filter(DocModel.document_hash == document_hash).first()

    if not doc:
        return {
            "valid":               False,
            "fraud_score":         0.0,
            "risk_level":          "unknown",
            "status":              "not_found",
            "verified_at":         None,
            "blockchain_verified": False,
            "blockchain_tx":       None,
            "message":             "Document not found in system"
        }

    is_valid = doc.status.value == "verified"

    return {
        "valid":               is_valid,
        "fraud_score":         doc.fraud_score,
        "risk_level":          doc.risk_level.value,
        "status":              doc.status.value,
        "verified_at":         doc.verified_at,
        "blockchain_verified": doc.blockchain_verified if is_valid else False,
        "blockchain_tx":       doc.blockchain_tx        if is_valid else None,
        "message": (
            "✅ Document verified and on blockchain"   if (is_valid and doc.blockchain_verified) else
            "✅ Document approved by admin"             if is_valid else
            "❌ Document rejected by admin"             if doc.status.value == "rejected" else
            "⏳ Document pending admin review"
        )
    }


@router.get("/analyze/{document_id}")
def analyze_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    result = DocumentService.get_fraud_details(document_id, current_user, db)
    doc    = result["document"]
    fd     = result["fraud_detail"]
    return {
        "document_id":         doc.id,
        "fraud_score":         doc.fraud_score,
        "risk_level":          doc.risk_level.value,
        "ela_score":           doc.ela_score,
        "noise_score":         doc.noise_score,
        "edge_score":          doc.edge_score,
        "format_valid":        doc.format_valid,
        "blockchain_verified": doc.blockchain_verified,
        "blockchain_tx":       doc.blockchain_tx,
        "ocr_text":            (doc.ocr_text[:500]+"...") if doc.ocr_text and len(doc.ocr_text)>500 else doc.ocr_text,
        "fraud_details": {
            "ela_analysis":      fd.ela_analysis      if fd else None,
            "noise_analysis":    fd.noise_analysis    if fd else None,
            "edge_analysis":     fd.edge_analysis     if fd else None,
            "metadata_analysis": fd.metadata_analysis if fd else None,
        } if fd else None
    }