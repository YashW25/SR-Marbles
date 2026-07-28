from pydantic import BaseModel

class UploadResponseData(BaseModel):
    image_hash: str
    image_url: str

class UploadResponse(BaseModel):
    status: str
    data: UploadResponseData
