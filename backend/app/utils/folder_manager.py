import os
import re
from pathlib import Path
from datetime import datetime


class FolderManager:
    """Manages user folder structure for document storage"""
    
    def __init__(self, base_dir: str = "./uploads"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
    
    def sanitize_email(self, email: str) -> str:
        """Convert email to safe folder name"""
        # Replace @ and . with underscores
        safe_email = email.replace('@', '_').replace('.', '_')
        # Remove any other special characters
        safe_email = re.sub(r'[^a-zA-Z0-9_-]', '', safe_email)
        return safe_email.lower()
    
    def create_user_folder(self, email: str) -> dict:
        """
        Create folder structure for user based on email
        Structure: uploads/{email}/uploaded_documents/ and uploads/{email}/livepic/
        """
        safe_email = self.sanitize_email(email)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create main user folder
        user_folder = self.base_dir / f"{safe_email}_{timestamp}"
        
        # Create subfolders
        uploaded_docs_folder = user_folder / "uploaded_documents"
        livepic_folder = user_folder / "livepic"
        
        # Create all folders
        uploaded_docs_folder.mkdir(parents=True, exist_ok=True)
        livepic_folder.mkdir(parents=True, exist_ok=True)
        
        return {
            "user_folder": str(user_folder),
            "uploaded_documents": str(uploaded_docs_folder),
            "livepic": str(livepic_folder),
            "email": email,
            "safe_email": safe_email
        }
    
    def get_user_folder(self, email: str) -> dict:
        """Get existing user folder by email"""
        safe_email = self.sanitize_email(email)
        
        # Find folder matching the email pattern
        matching_folders = list(self.base_dir.glob(f"{safe_email}_*"))
        
        if not matching_folders:
            return None
        
        # Get the most recent folder
        user_folder = max(matching_folders, key=os.path.getctime)
        
        return {
            "user_folder": str(user_folder),
            "uploaded_documents": str(user_folder / "uploaded_documents"),
            "livepic": str(user_folder / "livepic"),
            "email": email
        }
    
    def folder_exists(self, email: str) -> bool:
        """Check if user folder exists"""
        safe_email = self.sanitize_email(email)
        matching_folders = list(self.base_dir.glob(f"{safe_email}_*"))
        return len(matching_folders) > 0