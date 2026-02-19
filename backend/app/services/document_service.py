from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException
from datetime import datetime
import os

from ..models import (
    Document,
    User,
    VerificationLog,
    DocumentStatus,
    FraudDetail,
    Notification,
    NotificationStatus
)
from ..utils import generate_file_hash, save_upload_file, validate_file, ensure_upload_dir
from .fraud_detection import AdvancedFraudDetector
from ..config import settings


class DocumentService:
    @staticmethod
    async def upload_document(
        file: UploadFile,
        document_type: str,
        user: User,
        db: Session,
        use_blockchain: bool = True,
        send_email: bool = True
    ) -> Document:
        """Upload and analyze document"""
        # Validate file
        validate_file(file)
        ensure_upload_dir()

        # Read file content
        file_content = file.file.read()
        file.file.seek(0)

        # Check file size
        if len(file_content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Max size: {settings.MAX_FILE_SIZE} bytes"
            )

        # Generate hash
        file_hash = generate_file_hash(file_content)

        # Check if document already exists
        existing_doc = db.query(Document).filter(
            Document.document_hash == file_hash
        ).first()

        if existing_doc:
            raise HTTPException(
                status_code=400,
                detail="Document already exists in system"
            )

        # Save file
        ext = os.path.splitext(file.filename)[1]
        file_path = os.path.join(settings.UPLOAD_DIR, f"{file_hash}{ext}")
        save_upload_file(file, file_path)

        # Perform advanced fraud analysis
        analysis = AdvancedFraudDetector.analyze_document(file_path, document_type)

        # Blockchain registration (optional)
        blockchain_tx = None
        blockchain_verified = False
        if use_blockchain:
            try:
                from .blockchain_service import BlockchainService
                blockchain = BlockchainService()
                if blockchain.is_connected():
                    result = blockchain.register_document(file_hash)
                    if result and result.get('success'):
                        blockchain_tx = result.get('transaction_hash')
                        blockchain_verified = True
            except Exception as e:
                print(f"Blockchain error (non-critical): {e}")

        # ✅ ALWAYS pending — admin decides approve/reject
        doc_status = DocumentStatus.PENDING

        # Create document record
        document = Document(
            user_id=user.id,
            file_path=file_path,
            file_name=file.filename,
            document_type=document_type,
            document_hash=file_hash,
            fraud_score=analysis["fraud_score"],
            risk_level=analysis["risk_level"],
            ocr_text=analysis.get("ocr_text", ""),
            ela_score=analysis.get("ela_score", 0.0),
            noise_score=analysis.get("noise_score", 0.0),
            edge_score=analysis.get("edge_score", 0.0),
            format_valid=analysis.get("format_valid", False),
            blockchain_hash=file_hash if blockchain_verified else None,
            blockchain_tx=blockchain_tx,
            blockchain_verified=blockchain_verified,
            status=doc_status
        )

        db.add(document)
        db.flush()  # Get document ID

        # Save fraud details
        fraud_detail = FraudDetail(
            document_id=document.id,
            ela_analysis=analysis.get("details", {}).get("ela", ""),
            noise_analysis=analysis.get("details", {}).get("noise", ""),
            edge_analysis=analysis.get("details", {}).get("edge", ""),
            metadata_analysis=str(analysis.get("metadata", {})),
            anomalies_detected=str(analysis.get("details", {}))
        )
        db.add(fraud_detail)
        db.commit()
        db.refresh(document)

        # Send email notification (optional)
        if send_email:
            try:
                from .email_service import EmailService
                await EmailService.send_verification_email(
                    to_email=user.email,
                    user_name=user.name,
                    document_name=file.filename,
                    fraud_score=analysis["fraud_score"],
                    risk_level=analysis["risk_level"],
                    document_id=document.id
                )

                # Log notification
                notification = Notification(
                    user_id=user.id,
                    subject="Document Verification Complete",
                    message=f"Your document {file.filename} has been analyzed.",
                    status=NotificationStatus.SENT,
                    sent_at=datetime.utcnow()
                )
                db.add(notification)
                db.commit()
            except Exception as e:
                print(f"Email error (non-critical): {e}")

        return document

    @staticmethod
    def verify_document_by_hash(
        document_hash: str,
        verifier: str,
        db: Session
    ) -> dict:
        """Verify document by hash"""
        document = db.query(Document).filter(
            Document.document_hash == document_hash
        ).first()

        if not document:
            return {
                "valid": False,
                "fraud_score": 0.0,
                "risk_level": "unknown",
                "status": "not_found",
                "verified_at": None,
                "blockchain_verified": False,
                "message": "Document not found in system"
            }

        # Log verification
        log = VerificationLog(
            document_id=document.id,
            verified_by=verifier,
            result="verified" if document.fraud_score < 60 else "rejected"
        )
        db.add(log)

        # Update document
        document.verified_at = datetime.utcnow()
        if document.fraud_score < 60:
            document.status = DocumentStatus.VERIFIED

        db.commit()

        return {
            "valid": document.fraud_score < 60,
            "fraud_score": document.fraud_score,
            "risk_level": document.risk_level.value,
            "status": document.status.value,
            "verified_at": document.verified_at,
            "blockchain_verified": document.blockchain_verified,
            "blockchain_tx": document.blockchain_tx,
            "message": (
                "Document verified successfully"
                if document.fraud_score < 60
                else "Document flagged as high risk"
            )
        }

    @staticmethod
    def get_user_documents(user: User, db: Session):
        """Get all documents for a user"""
        return db.query(Document).filter(
            Document.user_id == user.id
        ).all()

    @staticmethod
    def get_document_by_id(document_id: int, user: User, db: Session):
        """Get specific document by ID"""
        document = db.query(Document).filter(
            Document.id == document_id,
            Document.user_id == user.id
        ).first()

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        return document

    @staticmethod
    def get_fraud_details(document_id: int, user: User, db: Session):
        """Get detailed fraud analysis"""
        document = DocumentService.get_document_by_id(document_id, user, db)

        fraud_detail = db.query(FraudDetail).filter(
            FraudDetail.document_id == document_id
        ).first()

        return {
            "document": document,
            "fraud_detail": fraud_detail
        }