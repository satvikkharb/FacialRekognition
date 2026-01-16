import base64
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime
from fastapi import HTTPException


class ImageService:
    """Handles image processing operations"""
    
    @staticmethod
    def save_base64_image(base64_string: str, destination_folder: str, prefix: str = "live_photo") -> dict:
        """Save base64 encoded image to file"""
        try:
            # Remove data URL prefix if present
            if ',' in base64_string:
                base64_string = base64_string.split(',')[1]
            
            # Decode base64 string
            img_data = base64.b64decode(base64_string)
            
            # Convert to numpy array
            nparr = np.frombuffer(img_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                raise ValueError("Invalid image data")
            
            # Create filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{prefix}_{timestamp}.jpg"
            file_path = Path(destination_folder) / filename
            
            # Save image
            cv2.imwrite(str(file_path), img)
            
            return {
                "filename": filename,
                "file_path": str(file_path),
                "captured_at": datetime.now()
            }
        
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error processing image: {str(e)}")
    
    @staticmethod
    def validate_image(file_path: str) -> bool:
        """Validate if file is a valid image"""
        try:
            img = cv2.imread(file_path)
            return img is not None
        except:
            return False