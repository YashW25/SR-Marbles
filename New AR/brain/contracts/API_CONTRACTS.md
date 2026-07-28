# API_CONTRACTS.md — Backend API Specifications
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## Overview
This document defines every API endpoint for the AI Visualizer Backend (FastAPI). It serves as the immutable contract between the Next.js frontend and the Python AI microservice.

---

## 1. Scene Analysis API (AI Pipeline Entry Point)

**Purpose**: Analyzes a room photo, generating floor masks, perspective matrices, and lighting data.

- **Route**: `POST /api/v1/analyze`
- **Auth**: Bearer Token (Service-to-Service from Next.js)
- **Rate Limit**: 10 requests / minute / IP
- **Expected Runtime**: 200ms - 500ms

### Request Schema (JSON)
```json
{
  "image_hash": "a1b2c3d4e5f6g7h8",
  "image_url": "https://[supabase-url]/user_uploads/a1b2c3d4e5f6g7h8.jpg"
}
```
*Note: Image must be resized to max 1024x1024 before uploading to Supabase.*

### Validation Rules
- `image_hash`: Must be 64-char SHA-256 hex string.
- `image_url`: Must be a valid URL pointing to the allowed Supabase bucket.

### Response Schema (JSON)
```json
{
  "session_id": "a1b2c3d4e5f6g7h8",
  "status": "success",
  "data": {
    "scene_type": "living_room",
    "floor": {
      "mask_url": "https://[supabase-url]/ai_cache/a1b2c3d4e5f6g7h8_floor.png",
      "homography_matrix": [
        1.0, 0.0, 0.0,
        0.0, 1.0, 0.0,
        0.0, 0.0, 1.0
      ],
      "perspective_confidence": 0.85
    },
    "lighting": {
      "shadow_mask_url": "https://[supabase-url]/ai_cache/a1b2c3d4e5f6g7h8_shadow.png",
      "mean_luminance": 140.5,
      "color_temp_shift": { "a": 5.2, "b": -3.1 }
    }
  },
  "metadata": {
    "processing_time_ms": 320,
    "cached": false
  }
}
```

### Status & Error Codes
- **200 OK**: Success (or successfully retrieved from cache)
- **400 Bad Request**: Invalid hash or URL format
- **401 Unauthorized**: Missing or invalid Bearer token
- **404 Not Found**: Image URL unreachable
- **422 Unprocessable Entity**: Image format not supported or corrupted
- **500 Internal Server Error**: AI model inference failed
- **503 Service Unavailable**: GPU resources exhausted

---

## 2. Session Status API (Polling)

**Purpose**: Check status of an async analysis job (if processing takes > 5s).

- **Route**: `GET /api/v1/analyze/{image_hash}`
- **Auth**: Bearer Token
- **Rate Limit**: 30 requests / minute / IP
- **Expected Runtime**: < 50ms

### Response Schema (JSON)
```json
{
  "session_id": "a1b2c3d4e5f6g7h8",
  "status": "processing",  // pending | processing | success | failed
  "progress": 45,
  "data": null
}
```
*(If status == "success", `data` matches the POST response schema)*

---

## 3. Health Check API

**Purpose**: Verifies that the FastAPI server and GPU models are loaded and healthy.

- **Route**: `GET /api/v1/health`
- **Auth**: None
- **Rate Limit**: Unlimited
- **Expected Runtime**: < 10ms

### Response Schema (JSON)
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "gpu_available": true,
  "models_loaded": ["sam2", "depth_anything_v2", "yolov11s"]
}
```

---

## Next.js API Routes (Frontend to DB)

These routes handle business logic and database interactions.

### 4. Create Enquiry
- **Route**: `POST /api/enquiry`
- **Auth**: None (Public)
- **Rate Limit**: 5 requests / hour / IP
- **Req**: `{ "name": "...", "phone": "...", "tile_id": "..." }`
- **Res**: `200 OK { "status": "queued" }`

### 5. Fetch Tiles
- **Route**: `GET /api/tiles`
- **Auth**: None
- **Query**: `?category=floor&finish=glossy&page=1`
- **Res**: `200 OK { "data": [...], "total": 120 }`
