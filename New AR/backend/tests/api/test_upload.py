import io
from fastapi.testclient import TestClient
from app.core.config import settings

def test_upload_image_success(client: TestClient):
    # Create a dummy image (1x1 transparent PNG)
    dummy_png = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0bIDAT\x08\x99c\xf8\x0f\x04\x00\x09\xfb\x03\xfd\xe3U\xf2\x9c\x00\x00\x00\x00IEND\xaeB`\x82'
    
    response = client.post(
        f"{settings.API_V1_STR}/upload",
        files={"file": ("test.png", io.BytesIO(dummy_png), "image/png")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "image_hash" in data["data"]
    assert "image_url" in data["data"]
    assert data["data"]["image_url"].startswith("file://") or data["data"]["image_url"].startswith("http")

def test_upload_invalid_mime(client: TestClient):
    # Dummy text file
    dummy_txt = b"Hello, world!"
    
    response = client.post(
        f"{settings.API_V1_STR}/upload",
        files={"file": ("test.txt", io.BytesIO(dummy_txt), "text/plain")}
    )
    
    assert response.status_code == 415
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "INVALID_FILE_TYPE"

def test_upload_invalid_content(client: TestClient):
    # Spoofed mime type
    dummy_txt = b"Hello, world!"
    
    response = client.post(
        f"{settings.API_V1_STR}/upload",
        files={"file": ("test.png", io.BytesIO(dummy_txt), "image/png")}
    )
    
    assert response.status_code == 415
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "INVALID_IMAGE_CONTENT"
