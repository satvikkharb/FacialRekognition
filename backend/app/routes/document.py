from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import List
from models import DocumentUploadResponse, LivePhotoResponse, StatusResponse
from services.file_service import FileService
from services.image_service import ImageService
from utils.folder_manager import FolderManager

router = APIRouter()
folder_manager = FolderManager()
file_service = FileService()
image_service = ImageService()


@router.post("/upload", response_model=List[DocumentUploadResponse])
async def upload_documents(
    email: str = Form(...),
    files: List[UploadFile] = File(...)
):
    """
    Upload one or more documents for a user
    """
    # Get user folder
    folder_info = folder_manager.get_user_folder(email)
    if not folder_info:
        raise HTTPException(status_code=404, detail="User not found. Please register first.")
    
    # Save documents
    try:
        saved_files = await file_service.save_multiple_documents(
            files, 
            folder_info['uploaded_documents']
        )
        
        return [
            DocumentUploadResponse(
                filename=file_info['filename'],
                file_path=file_info['file_path'],
                file_size=file_info['file_size'],
                uploaded_at=file_info['uploaded_at']
            )
            for file_info in saved_files
        ]
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading documents: {str(e)}")


@router.post("/live-photo", response_model=LivePhotoResponse)
async def capture_live_photo(
    email: str = Form(...),
    image_data: str = Form(...)
):
    """
    Save live photo captured from camera
    """
    # Get user folder
    folder_info = folder_manager.get_user_folder(email)
    if not folder_info:
        raise HTTPException(status_code=404, detail="User not found. Please register first.")
    
    # Save live photo
    try:
        photo_info = image_service.save_base64_image(
            image_data,
            folder_info['livepic'],
            prefix="live_photo"
        )
        
        return LivePhotoResponse(
            filename=photo_info['filename'],
            file_path=photo_info['file_path'],
            captured_at=photo_info['captured_at']
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving live photo: {str(e)}")


@router.get("/list/{email}")
async def list_user_documents(email: str):
    """
    List all documents and photos for a user
    """
    folder_info = folder_manager.get_user_folder(email)
    if not folder_info:
        raise HTTPException(status_code=404, detail="User not found")
    
    documents = file_service.list_files(folder_info['uploaded_documents'])
    live_photos = file_service.list_files(folder_info['livepic'])
    
    return StatusResponse(
        status="success",
        message="Files retrieved successfully",
        data={
            "email": email,
            "uploaded_documents": documents,
            "live_photos": live_photos,
            "total_documents": len(documents),
            "total_photos": len(live_photos)
        }
    )