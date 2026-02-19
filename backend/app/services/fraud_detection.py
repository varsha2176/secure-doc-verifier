import os
import re
from typing import Tuple, Dict


class AdvancedFraudDetector:

    @staticmethod
    def extract_text(image_path: str) -> str:
        """Extract text using OCR"""
        try:
            import pytesseract
            from PIL import Image

            image = Image.open(image_path)
            image = image.convert('L')  # Grayscale for better OCR
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            print(f"OCR Error: {e}")
            return ""

    @staticmethod
    def perform_ela(image_path: str) -> float:
        """Error Level Analysis for tamper detection"""
        try:
            import cv2
            import numpy as np

            original = cv2.imread(image_path)
            if original is None:
                return 0.0

            temp_filename = "temp_ela_check.jpg"
            cv2.imwrite(temp_filename, original, [cv2.IMWRITE_JPEG_QUALITY, 90])
            compressed = cv2.imread(temp_filename)

            if compressed is None:
                return 0.0

            ela = cv2.absdiff(original, compressed)
            ela_enhanced = cv2.convertScaleAbs(ela, alpha=10)

            if os.path.exists(temp_filename):
                os.remove(temp_filename)

            mean_diff = float(ela_enhanced.mean())
            max_diff = float(ela_enhanced.max())

            return (mean_diff * 0.7) + (max_diff * 0.3)

        except Exception as e:
            print(f"ELA Error: {e}")
            return 0.0

    @staticmethod
    def detect_noise_patterns(image_path: str) -> float:
        """Detect artificial noise patterns"""
        try:
            import cv2

            image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if image is None:
                return 0.0

            laplacian = cv2.Laplacian(image, cv2.CV_64F)
            noise_variance = laplacian.var()

            return float(min(noise_variance / 10, 100))

        except Exception as e:
            print(f"Noise Detection Error: {e}")
            return 0.0

    @staticmethod
    def detect_edge_inconsistencies(image_path: str) -> float:
        """Detect edge inconsistencies from copy-paste forgery"""
        try:
            import cv2
            import numpy as np

            image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if image is None:
                return 0.0

            edges = cv2.Canny(image, 100, 200)
            h, w = edges.shape

            regions = [
                edges[0:h//2, 0:w//2],
                edges[0:h//2, w//2:w],
                edges[h//2:h, 0:w//2],
                edges[h//2:h, w//2:w]
            ]

            densities = [
                float(region.sum()) / float(region.size)
                for region in regions
            ]

            edge_variance = float(np.var(densities))
            return min(edge_variance * 1000, 100)

        except Exception as e:
            print(f"Edge Detection Error: {e}")
            return 0.0

    @staticmethod
    def check_metadata(image_path: str) -> Dict:
        """Check image metadata for editing signs"""
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS

            image = Image.open(image_path)
            exif_data = image._getexif()

            if not exif_data:
                return {"tampered": False, "reason": "No EXIF data"}

            metadata = {}
            for tag_id, value in exif_data.items():
                tag = TAGS.get(tag_id, tag_id)
                metadata[str(tag)] = str(value)

            suspicious = ['photoshop', 'gimp', 'paint.net', 'adobe', 'inkscape']
            software = str(metadata.get('Software', '')).lower()

            if any(s in software for s in suspicious):
                return {
                    "tampered": True,
                    "reason": f"Edited with: {software}"
                }

            return {"tampered": False, "software": software}

        except Exception as e:
            return {"tampered": False, "reason": str(e)}

    @staticmethod
    def validate_aadhar(text: str) -> bool:
        """Validate Aadhar number format"""
        pattern = r"\d{4}\s?\d{4}\s?\d{4}"
        return bool(re.search(pattern, text))

    @staticmethod
    def validate_pan(text: str) -> bool:
        """Validate PAN card format"""
        pattern = r"[A-Z]{5}\d{4}[A-Z]"
        return bool(re.search(pattern, text))

    @staticmethod
    def validate_format(document_type: str, text: str) -> bool:
        """Validate document format"""
        doc_type = document_type.lower()
        if doc_type == "aadhar":
            return AdvancedFraudDetector.validate_aadhar(text)
        elif doc_type == "pan":
            return AdvancedFraudDetector.validate_pan(text)
        else:
            return len(text) > 50

    @staticmethod
    def calculate_fraud_score(
        ela_score: float,
        noise_score: float,
        edge_score: float,
        format_valid: bool,
        ocr_text: str,
        metadata: Dict
    ) -> Tuple[float, str, Dict]:
        """Calculate comprehensive fraud score"""

        score = 0.0
        details = {}

        # ELA Analysis — 30% weight
        if ela_score > 25:
            score += 30
            details['ela'] = "Critical - High tampering detected"
        elif ela_score > 15:
            score += 20
            details['ela'] = "Warning - Possible tampering"
        else:
            score += 5
            details['ela'] = "Normal"

        # Noise Analysis — 20% weight
        if noise_score > 50:
            score += 20
            details['noise'] = "Suspicious noise patterns"
        elif noise_score > 30:
            score += 10
            details['noise'] = "Moderate noise"
        else:
            details['noise'] = "Normal"

        # Edge Analysis — 20% weight
        if edge_score > 40:
            score += 20
            details['edge'] = "Inconsistent edges detected"
        elif edge_score > 20:
            score += 10
            details['edge'] = "Minor edge inconsistencies"
        else:
            details['edge'] = "Normal"

        # Format Validation — 15% weight
        if not format_valid:
            score += 15
            details['format'] = "Invalid format"
        else:
            details['format'] = "Valid format"

        # OCR Text Quality — 10% weight
        if len(ocr_text) < 50:
            score += 10
            details['ocr'] = "Poor text quality"
        elif len(ocr_text) < 100:
            score += 5
            details['ocr'] = "Moderate text quality"
        else:
            details['ocr'] = "Good text quality"

        # Metadata — 5% weight
        if metadata.get('tampered'):
            score += 5
            details['metadata'] = metadata.get('reason', 'Tampered')
        else:
            details['metadata'] = "No editing detected"

        # Determine risk level
        if score >= 60:
            risk_level = "high"
        elif score >= 30:
            risk_level = "medium"
        else:
            risk_level = "low"

        return min(score, 100.0), risk_level, details

    @staticmethod
    def analyze_document(image_path: str, document_type: str) -> Dict:
        """Run complete fraud analysis"""

        # 1. Extract text
        ocr_text = AdvancedFraudDetector.extract_text(image_path)

        # 2. ELA
        ela_score = AdvancedFraudDetector.perform_ela(image_path)

        # 3. Noise
        noise_score = AdvancedFraudDetector.detect_noise_patterns(image_path)

        # 4. Edge
        edge_score = AdvancedFraudDetector.detect_edge_inconsistencies(image_path)

        # 5. Metadata
        metadata = AdvancedFraudDetector.check_metadata(image_path)

        # 6. Format
        format_valid = AdvancedFraudDetector.validate_format(document_type, ocr_text)

        # 7. Final Score
        fraud_score, risk_level, details = AdvancedFraudDetector.calculate_fraud_score(
            ela_score, noise_score, edge_score,
            format_valid, ocr_text, metadata
        )

        return {
            "ocr_text": ocr_text,
            "ela_score": ela_score,
            "noise_score": noise_score,
            "edge_score": edge_score,
            "format_valid": format_valid,
            "fraud_score": fraud_score,
            "risk_level": risk_level,
            "metadata": metadata,
            "details": details
        }