import pytest
import cv2
import numpy as np
from httpx import AsyncClient
from app.models.scene import SceneState

@pytest.fixture
def valid_image_bytes():
    # Create a dummy image that passes validation (256x256, RGB, some variance to pass blur check)
    img = np.random.randint(50, 200, (256, 256, 3), dtype=np.uint8)
    # Add a sharp edge to ensure Laplacian variance is high
    cv2.rectangle(img, (50, 50), (200, 200), (0, 0, 0), -1)
    
    is_success, buffer = cv2.imencode(".jpg", img)
    return buffer.tobytes()

@pytest.fixture
def invalid_blurry_image_bytes():
    # Create a uniform gray image (0 variance -> completely blurry)
    img = np.full((256, 256, 3), 128, dtype=np.uint8)
    is_success, buffer = cv2.imencode(".jpg", img)
    return buffer.tobytes()

def test_upload_scene_valid(client, valid_image_bytes: bytes):
    response = client.post(
        "/api/v1/scenes",
        files={"file": ("test.jpg", valid_image_bytes, "image/jpeg")}
    )
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["status"] == SceneState.AI_READY
    assert data["metadata"]["width"] == 256
    assert data["metadata"]["height"] == 256
    
    # Store ID to test fetch
    scene_id = data["id"]
    
    # Test GET scene
    get_response = client.get(f"/api/v1/scenes/{scene_id}")
    assert get_response.status_code == 200
    get_data = get_response.json()
    assert get_data["id"] == scene_id
    
    # Test Metadata
    meta_response = client.get(f"/api/v1/scenes/{scene_id}/metadata")
    assert meta_response.status_code == 200
    meta_data = meta_response.json()
    assert meta_data["resolution"] == 256 * 256
    
    # Test Benchmarks
    bench_response = client.get(f"/api/v1/scenes/{scene_id}/benchmarks")
    assert bench_response.status_code == 200
    bench_data = bench_response.json()
    assert "validation_time_ms" in bench_data
    
def test_upload_scene_blurry(client, invalid_blurry_image_bytes: bytes):
    response = client.post(
        "/api/v1/scenes",
        files={"file": ("test_blur.jpg", invalid_blurry_image_bytes, "image/jpeg")}
    )
    assert response.status_code == 400
    assert "blurry" in response.json()["error"]["message"].lower()
