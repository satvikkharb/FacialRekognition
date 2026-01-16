from fastapi import APIRouter, HTTPException
from datetime import datetime
from models import UserRegistration, UserResponse, StatusResponse
from utils.folder_manager import FolderManager

router = APIRouter()
folder_manager = FolderManager()


@router.post("/register", response_model=UserResponse)
async def register_user(user: UserRegistration):
    """
    Register a new user and create folder structure
    """
    try:
        # Check if user already exists
        if folder_manager.folder_exists(user.email):
            existing_folder = folder_manager.get_user_folder(user.email)
            raise HTTPException(
                status_code=400,
                detail=f"User with email {user.email} already exists. Folder: {existing_folder['user_folder']}"
            )
        
        # Create folder structure
        folder_info = folder_manager.create_user_folder(user.email)
        
        return UserResponse(
            user_id=folder_info['safe_email'],
            username=user.username,
            email=user.email,
            folder_path=folder_info['user_folder'],
            created_at=datetime.now()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating user: {str(e)}")


@router.get("/info/{email}", response_model=UserResponse)
async def get_user_info(email: str):
    """
    Get user information by email
    """
    folder_info = folder_manager.get_user_folder(email)
    
    if not folder_info:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(
        user_id=folder_manager.sanitize_email(email),
        username="",  # Username not stored, could be enhanced
        email=email,
        folder_path=folder_info['user_folder'],
        created_at=datetime.now()
    )


@router.get("/check/{email}")
async def check_user_exists(email: str):
    """
    Check if user exists
    """
    exists = folder_manager.folder_exists(email)
    return StatusResponse(
        status="success" if exists else "not_found",
        message=f"User {'exists' if exists else 'does not exist'}",
        data={"email": email, "exists": exists}
    )