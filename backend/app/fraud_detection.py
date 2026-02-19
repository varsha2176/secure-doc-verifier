import pytesseract
from PIL import Image
import cv2
import numpy as np
import re
import os
from typing import Tuple, Dict

class FraudDetector:
    
    @staticmethod
    def extract_text(image_path: str) -> str:
        """Extract text using OCR"""
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            print(f"OCR Error: {e}")
            return ""
    
    @staticmethod
    def perform_ela(image_path: str) -> float:
        """Perform Error Level Analysis for tamper detection"""
        try:
            # Read original image
            original = cv2.imread(image_path)
            if original is None:
                return 0.0
            
            # Save with quality 90
            temp_filename = "temp_ela.jpg"
            cv2.imwrite(temp_filename, original, [cv2.IMWRITE_JPEG_QUALITY, 90])
            
            # Read compressed image
            compressed = cv2.imread(temp_filename)
            
            # Calculate difference
            ela = cv2.absdiff(original, compressed)
            
            # Clean up temp file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
            
            # Return mean difference (higher = more suspicious)
            return float(np.mean(ela))
        except Exception as e:
            print(f"ELA Error: {e}")
            return 0.0
    
    @staticmethod
    def validate_aadhar_format(text: str) -> bool:
        """Validate Aadhar card number format"""
        pattern = r"\d{4}\s?\d{4}\s?\d{4}"
        return bool(re.search(pattern, text))
    
    @staticmethod
    def validate_pan_format(text: str) -> bool:
        """Validate PAN card format"""
        pattern = r"[A-Z]{5}\d{4}[A-Z]"
        return bool(re.search(pattern, text))
    
    @staticmethod
    def validate_document_format(document_type: str, text: str) -> bool:
        """Validate document format based on type"""
        if document_type.lower() == "aadhar":
            return FraudDetector.validate_aadhar_format(text)
        elif document_type.lower() == "pan":
            return FraudDetector.validate_pan_format(text)
        else:
            # Generic validation - check if text exists
            return len(text) > 50
    
    @staticmethod
    def calculate_fraud_score(ela_score: float, format_valid: bool, ocr_text: str) -> Tuple[float, str]:
        """Calculate fraud score and risk level"""
        score = 0.0
        
        # ELA Score contribution (50% weight)
        # Higher ELA = more tampering
        if ela_score > 20:
            score += 50
        elif ela_score > 15:
            score += 35
        elif ela_score > 10:
            score += 20
        
        # Format validation contribution (30% weight)
        if not format_valid:
            score += 30
        
        # OCR text quality (20% weight)
        if len(ocr_text) < 50:
            score += 20
        elif len(ocr_text) < 100:
            score += 10
        
        # Determine risk level
        if score >= 60:
            risk_level = "high"
        elif score >= 30:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return min(score, 100.0), risk_level
    
    @staticmethod
    def analyze_document(image_path: str, document_type: str) -> Dict:
        """Complete fraud analysis"""
        # Extract text
        ocr_text = FraudDetector.extract_text(image_path)
        
        # Perform ELA
        ela_score = FraudDetector.perform_ela(image_path)
        
        # Validate format
        format_valid = FraudDetector.validate_document_format(document_type, ocr_text)
        
        # Calculate fraud score
        fraud_score, risk_level = FraudDetector.calculate_fraud_score(
            ela_score, format_valid, ocr_text
        )
        
        return {
            "ocr_text": ocr_text,
            "ela_score": ela_score,
            "format_valid": format_valid,
            "fraud_score": fraud_score,
            "risk_level": risk_level,
            "details": {
                "ela_analysis": "High" if ela_score > 15 else "Normal",
                "format_check": "Valid" if format_valid else "Invalid",
                "text_quality": "Good" if len(ocr_text) > 100 else "Poor"
            }
        }