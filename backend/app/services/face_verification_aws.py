import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, Optional
from PIL import Image
from pdf2image import convert_from_path
import boto3
from botocore.exceptions import BotoCoreError, ClientError
import json
from datetime import datetime
import logging
import io
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FaceVerificationService:
    """
    Facial verification service using Amazon Rekognition
    """

    # Rekognition uses similarity scores (0-100), higher = more similar
    SIMILARITY_THRESHOLD = 80.0  # Adjust this based on your security needs (80-95 recommended)

    def __init__(self, aws_region: str = "ap-south-1", aws_profile: str = "thrivv-dev"):
        self.logger = logger

        try:
            session = boto3.Session(profile_name=aws_profile)

            self.rekognition_client = session.client(
                "rekognition",
                region_name=aws_region
            )

            self.logger.info(
                f"✅ Amazon Rekognition client initialized (region={aws_region}, profile={aws_profile})"
            )

        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Rekognition client: {str(e)}")
            raise


    def _load_image(self, image_path: str) -> np.ndarray:
        """Load image from file path"""
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Unable to read image: {image_path}")
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    def _image_to_bytes(self, image: np.ndarray) -> bytes:
        """Convert numpy array image to bytes for Rekognition"""
        # Convert RGB to BGR for OpenCV
        image_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        # Encode as JPEG
        success, encoded_image = cv2.imencode('.jpg', image_bgr)
        if not success:
            raise ValueError("Failed to encode image")
        return encoded_image.tobytes()

    def _detect_faces_in_image(self, image_bytes: bytes) -> Dict:
        """
        Detect faces in image using Rekognition
        Returns detection result with confidence
        """
        try:
            response = self.rekognition_client.detect_faces(
                Image={'Bytes': image_bytes},
                Attributes=['DEFAULT']
            )
            
            if not response['FaceDetails']:
                return {
                    'success': False,
                    'face_count': 0,
                    'error': 'No face detected'
                }
            
            # Get the face with highest confidence
            faces = response['FaceDetails']
            best_face = max(faces, key=lambda x: x['Confidence'])
            
            return {
                'success': True,
                'face_count': len(faces),
                'confidence': best_face['Confidence'],
                'bounding_box': best_face['BoundingBox']
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = e.response['Error']['Message']
            self.logger.error(f"Rekognition API error: {error_code} - {error_msg}")
            return {
                'success': False,
                'face_count': 0,
                'error': f"API Error: {error_msg}"
            }
        except Exception as e:
            self.logger.error(f"Face detection error: {str(e)}")
            return {
                'success': False,
                'face_count': 0,
                'error': str(e)
            }

    def extract_face_from_image(
        self, image_path: str
    ) -> Tuple[Optional[bytes], Optional[np.ndarray]]:
        """
        Extract face from image and return image bytes for Rekognition
        Returns (image_bytes, original_image) or (None, None)
        """
        try:
            image = self._load_image(image_path)
            self.logger.info(f"Image loaded: {image.shape}")
            
            # Convert to bytes for Rekognition
            image_bytes = self._image_to_bytes(image)
            
            # Detect if face exists
            detection = self._detect_faces_in_image(image_bytes)
            
            if detection['success']:
                self.logger.info(f"✅ Face detected with {detection['confidence']:.2f}% confidence")
                return image_bytes, image
            else:
                self.logger.warning(f"❌ {detection['error']}")
                return None, None
                
        except Exception as e:
            self.logger.error(f"Image processing error: {str(e)}")
            return None, None

    def extract_face_from_pdf(
        self, pdf_path: str
    ) -> Tuple[Optional[bytes], Optional[np.ndarray]]:
        """
        Extract face from PDF document (scans first 3 pages)
        Returns (image_bytes, original_image) or (None, None)
        """
        try:
            pages = convert_from_path(pdf_path, first_page=1, last_page=3)

            for idx, page in enumerate(pages):
                image = np.array(page)
                self.logger.info(f"Processing PDF page {idx + 1}")
                
                # Convert to bytes
                image_bytes = self._image_to_bytes(image)
                
                # Detect face
                detection = self._detect_faces_in_image(image_bytes)
                
                if detection['success']:
                    self.logger.info(f"✅ Face found in PDF page {idx + 1} with {detection['confidence']:.2f}% confidence")
                    return image_bytes, image

            self.logger.warning("❌ No face found in PDF")
            return None, None

        except Exception as e:
            self.logger.error(f"PDF processing error: {str(e)}")
            return None, None

    def extract_face_from_document(
        self, document_path: str
    ) -> Tuple[Optional[bytes], Optional[np.ndarray]]:
        """
        Extract face from document (PDF or image)
        Returns (image_bytes, original_image) or (None, None)
        """
        ext = Path(document_path).suffix.lower()

        if ext == ".pdf":
            return self.extract_face_from_pdf(document_path)
        elif ext in [".jpg", ".jpeg", ".png"]:
            return self.extract_face_from_image(document_path)
        else:
            self.logger.error(f"Unsupported format: {ext}")
            return None, None

    def compare_faces(
        self, source_image_bytes: bytes, target_image_bytes: bytes
    ) -> Dict:
        """
        Compare two faces using Amazon Rekognition CompareFaces API
        Returns comparison result with similarity score and match status
        """
        try:
            response = self.rekognition_client.compare_faces(
                SourceImage={'Bytes': source_image_bytes},
                TargetImage={'Bytes': target_image_bytes},
                SimilarityThreshold=self.SIMILARITY_THRESHOLD
            )
            
            # Check if faces match
            if response['FaceMatches']:
                # Get the best match
                best_match = max(response['FaceMatches'], 
                               key=lambda x: x['Similarity'])
                
                similarity = best_match['Similarity']
                
                return {
                    "match": True,
                    "similarity": round(float(similarity), 2),
                    "confidence": round(float(similarity), 2),  # For compatibility
                    "threshold": float(self.SIMILARITY_THRESHOLD),
                    "model": "Amazon Rekognition",
                    "face_matches": len(response['FaceMatches'])
                }
            else:
                # No match found
                return {
                    "match": False,
                    "similarity": 0.0,
                    "confidence": 0.0,
                    "threshold": float(self.SIMILARITY_THRESHOLD),
                    "model": "Amazon Rekognition",
                    "face_matches": 0,
                    "message": "Faces do not match the similarity threshold"
                }

        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = e.response['Error']['Message']
            
            self.logger.error(f"Rekognition comparison error: {error_code} - {error_msg}")
            
            # Handle specific errors
            if error_code == 'InvalidParameterException':
                error_msg = "Face not detected in one or both images"
            
            return {
                "match": False,
                "similarity": 0.0,
                "confidence": 0.0,
                "error": error_msg,
                "error_code": error_code
            }
            
        except Exception as e:
            self.logger.error(f"Comparison error: {str(e)}")
            return {
                "match": False,
                "similarity": 0.0,
                "confidence": 0.0,
                "error": str(e)
            }

    def verify_user_documents(self, user_folder: str) -> Dict:
        """
        Verify all documents in user folder against live photo
        Returns comprehensive verification results
        """
        try:
            user_path = Path(user_folder)
            live_pic_folder = user_path / "livepic"
            documents_folder = user_path / "uploaded_documents"

            results = {
                "user_folder": str(user_folder),
                "verification_timestamp": datetime.now().isoformat(),
                "verification_service": "Amazon Rekognition",
                "live_photo": None,
                "live_photo_status": "not_found",
                "documents": [],
                "overall_status": "failed",
                "summary": {
                    "total_documents": 0,
                    "documents_passed": 0,
                    "documents_failed": 0,
                    "faces_detected_in_live_photo": 0
                },
            }

            # Find live photo
            live_photos = list(live_pic_folder.glob("*.jpg")) + list(
                live_pic_folder.glob("*.png")
            )

            if not live_photos:
                results["error"] = "Live photo not found"
                results["live_photo_status"] = "not_found"
                self.save_verification_results(user_folder, results)
                return results

            live_photo = max(live_photos, key=lambda p: p.stat().st_ctime)
            results["live_photo"] = live_photo.name

            self.logger.info(f"📸 Processing live photo: {live_photo}")
            live_image_bytes, _ = self.extract_face_from_image(str(live_photo))

            if live_image_bytes is None:
                results["error"] = "No face detected in live photo. Please ensure your face is clearly visible and well-lit."
                results["live_photo_status"] = "no_face_detected"
                self.save_verification_results(user_folder, results)
                return results

            results["live_photo_status"] = "face_detected"
            results["summary"]["faces_detected_in_live_photo"] = 1

            # Find documents
            documents = [
                d
                for d in documents_folder.glob("*")
                if d.suffix.lower() in [".pdf", ".jpg", ".jpeg", ".png"]
            ]

            results["summary"]["total_documents"] = len(documents)

            for doc in documents:
                try:
                    self.logger.info(f"📄 Verifying document: {doc.name}")

                    doc_result = {
                        "document_name": str(doc.name),
                        "file_type": str(doc.suffix.lower()),
                        "status": "failed",
                        "faces_detected": 0,
                        "verification_details": None,
                    }

                    doc_image_bytes, _ = self.extract_face_from_document(str(doc))

                    if doc_image_bytes is None:
                        doc_result["error"] = "No face detected in document"
                        results["summary"]["documents_failed"] += 1
                    else:
                        doc_result["faces_detected"] = 1
                        
                        # Compare faces using Rekognition
                        comparison = self.compare_faces(live_image_bytes, doc_image_bytes)
                        
                        # Store verification details
                        doc_result["verification_details"] = {
                            "match": bool(comparison["match"]),
                            "similarity": float(comparison["similarity"]),
                            "confidence": float(comparison["confidence"]),
                            "threshold": float(self.SIMILARITY_THRESHOLD),
                            "model": "Amazon Rekognition"
                        }

                        if comparison["match"]:
                            doc_result["status"] = "passed"
                            results["summary"]["documents_passed"] += 1
                            self.logger.info(f"✅ PASSED - Similarity: {comparison['similarity']:.2f}%")
                        else:
                            doc_result["error"] = "Face does not match live photo"
                            results["summary"]["documents_failed"] += 1
                            self.logger.warning(f"❌ FAILED - Similarity below threshold")

                    results["documents"].append(doc_result)
                    
                except Exception as doc_error:
                    self.logger.error(f"Error processing document {doc.name}: {str(doc_error)}")
                    results["documents"].append({
                        "document_name": str(doc.name),
                        "file_type": str(doc.suffix.lower()),
                        "status": "failed",
                        "error": f"Processing error: {str(doc_error)}",
                        "faces_detected": 0,
                        "verification_details": None
                    })
                    results["summary"]["documents_failed"] += 1

            # Determine overall status
            results["overall_status"] = (
                "passed"
                if results["summary"]["documents_passed"] > 0
                else "failed"
            )

            self.save_verification_results(user_folder, results)
            self.logger.info(f"✅ Verification complete: {results['overall_status'].upper()}")
            return results
            
        except Exception as e:
            self.logger.error(f"❌ Critical error in verify_user_documents: {str(e)}")
            error_results = {
                "user_folder": str(user_folder),
                "verification_timestamp": datetime.now().isoformat(),
                "verification_service": "Amazon Rekognition",
                "error": f"Verification failed: {str(e)}",
                "overall_status": "failed",
                "summary": {
                    "total_documents": 0,
                    "documents_passed": 0,
                    "documents_failed": 0
                }
            }
            return error_results

    def save_verification_results(self, user_folder: str, results: Dict):
        """Save verification results to JSON file"""
        try:
            path = Path(user_folder) / "verification_results.json"
            with open(path, "w") as f:
                json.dump(results, f, indent=2)
            self.logger.info(f"💾 Verification results saved to {path}")
        except Exception as e:
            self.logger.error(f"Save error: {str(e)}")

    def get_verification_results(self, user_folder: str) -> Optional[Dict]:
        """Load verification results from JSON file"""
        try:
            path = Path(user_folder) / "verification_results.json"
            if not path.exists():
                return None
            with open(path) as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Load error: {str(e)}")
            return None


# Example usage
if __name__ == "__main__":
    # Initialize service (optionally specify AWS region)
    service = FaceVerificationService(
    aws_region="ap-south-1",
    aws_profile="thrivv-dev"
)

    
    # Verify documents for a user
    results = service.verify_user_documents("path/to/user/folder")
    
    print(json.dumps(results, indent=2))