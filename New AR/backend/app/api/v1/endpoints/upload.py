from fastapi import APIRouter, UploadFile, File
from app.schemas.upload import UploadResponse, UploadResponseData
from app.services.upload import process_upload

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    """
    Upload a room image for temporary storage and validation before AI analysis.
    Validates MIME type, size, generates a secure hash filename, and uploads to storage.
    """
    # Note: FastAPI doesn't read the whole file into memory if it's large, but 
    # we enforce a 5MB limit in the upload service.
    
    file_bytes = await file.read()
    
    image_hash, image_url = await process_upload(file_bytes, file.content_type)
    
    return UploadResponse(
        status="success",
        data=UploadResponseData(
            image_hash=image_hash,
            image_url=image_url
        )
    )
