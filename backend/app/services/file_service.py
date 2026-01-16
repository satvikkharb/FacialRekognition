import os
import shutil
from pathlib import Path
from typing import List
from fastapi import UploadFile, HTTPException
from datetime import datetime


class FileService:
    """Handles file upload and storage operations"""
    
    ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    @staticmethod
    def validate_file_extension(filename: str) -> bool:
        """Validate file extension"""
        extension = filename.split('.')[-1].lower()
        return extension in FileService.ALLOWED_EXTENSIONS
    
    @staticmethod
    async def save_document(file: UploadFile, destination_folder: str) -> dict:
        """Save uploaded document to destination folder"""
        if not FileService.validate_file_extension(file.filename):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed types: {', '.join(FileService.ALLOWED_EXTENSIONS)}"
            )
        
        # Create safe filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = Path(destination_folder) / safe_filename
        
        # Save file
        try:
            with open(file_path, "wb") as buffer:
                content = await file.read()
                
                # Check file size
                if len(content) > FileService.MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail=f"File size exceeds maximum allowed size of {FileService.MAX_FILE_SIZE / (1024*1024)}MB"
                    )
                
                buffer.write(content)
            
            return {
                "filename": safe_filename,
                "file_path": str(file_path),
                "file_size": len(content),
                "uploaded_at": datetime.now()
            }
        except Exception as e:
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    @staticmethod
    async def save_multiple_documents(files: List[UploadFile], destination_folder: str) -> List[dict]:
        """Save multiple uploaded documents"""
        saved_files = []
        
        for file in files:
            try:
                file_info = await FileService.save_document(file, destination_folder)
                saved_files.append(file_info)
            except HTTPException as e:
                # Clean up already saved files if one fails
                for saved_file in saved_files:
                    try:
                        Path(saved_file['file_path']).unlink()
                    except:
                        pass
                raise e
        
        return saved_files
    
    @staticmethod
    def list_files(folder_path: str) -> List[dict]:
        """List all files in a folder"""
        folder = Path(folder_path)
        if not folder.exists():
            return []
        
        files = []
        for file_path in folder.iterdir():
            if file_path.is_file():
                files.append({
                    "filename": file_path.name,
                    "file_path": str(file_path),
                    "file_size": file_path.stat().st_size,
                    "created_at": datetime.fromtimestamp(file_path.stat().st_ctime)
                })
        
        return files