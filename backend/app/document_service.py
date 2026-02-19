from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException
from datetime import datetime
import os
from .models import Document, User, VerificationLog, DocumentStatus
from .utils import generate_file_hash, save_upload_file, validate_file, ensure_upload_dir
from .fraud_detection import FraudDetector
from .config import settings

class DocumentService:
    
    @staticmethod
    def upload_document(
        file: UploadFile,
        document_type: str,
        user: User,
        db: Session
    ) -> Document:
        """Upload and analyze document"""
        
        # Validate file
        validate_file(file)
        
        # Ensure upload directory exists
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
        file_path = os.path.join(settings.UPLOAD_DIR, f"{file_hash}{os.path.splitext(file.filename)[1]}")
        save_upload_file(file, file_path)
        
        # Perform fraud analysis
        analysis = FraudDetector.analyze_document(file_path, document_type)
        
        # Create document record
        document = Document(
            user_id=user.id,
            file_path=file_path,
            file_name=file.filename,
            document_type=document_type,
            document_hash=file_hash,
            fraud_score=analysis["fraud_score"],
            risk_level=analysis["risk_level"],
            ocr_text=analysis["ocr_text"],
            ela_score=analysis["ela_score"],
            format_valid=1 if analysis["format_valid"] else 0,
            status=DocumentStatus.PENDING if analysis["fraud_score"] < 60 else DocumentStatus.REJECTED
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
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
            "message": "Document verified successfully" if document.fraud_score < 60 else "Document flagged as high risk"
        }
    
    @staticmethod
    def get_user_documents(user: User, db: Session):
        """Get all documents for a user"""
        return db.query(Document).filter(Document.user_id == user.id).all()
    
    @staticmethod
    def get_document_by_id(document_id: int, user: User, db: Session):
        """Get specific document"""
        document = db.query(Document).filter(
            Document.id == document_id,
            Document.user_id == user.id
        ).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return document