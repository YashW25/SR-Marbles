# API.md — API Endpoint Reference
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## Overview

The application uses **Next.js API Route Handlers** (App Router) located in `src/app/api/`.  
All routes are server-side TypeScript. No external REST framework is used.

Base URL: `https://www.srmarbles.in`  
API Prefix: `/api/`

---

## Endpoint: POST /api/enquiry

**Purpose**: Submit a product enquiry from a catalog page. Sends a formatted WhatsApp message to the business owner(s) with customer and product details.

**Authentication**: None (public endpoint)  
**Rate Limiting**: None implemented (planned)

### Request

```http
POST /api/enquiry
Content-Type: application/json
```

```json
{
  "tile": {
    "id": "string",       // Design ID (e.g., "SRM-WALL-001")
    "name": "string",     // Product display name
    "size": "string",     // e.g., "600x600mm"
    "finish": "string",   // e.g., "Polished"
    "catalog": "string"   // Catalog/brand name
  },
  "contact": {
    "name": "string",     // Customer full name (required)
    "mobile": "string",   // Customer phone number (required)
    "address": "string",  // Customer address (required)
    "details": "string"   // Additional message (optional)
  },
  "productLink": "string" // Full URL to the product page
}
```

### Response — Success

```json
{
  "success": true,
  "method": "queue" | "direct"
}
```

- `"queue"` — Message enqueued in Supabase for async delivery
- `"direct"` — Message sent directly via OpenWA API

### Response — Errors

| Status | Body | Cause |
|--------|------|-------|
| 500 | `{"error": "Server misconfiguration"}` | WhatsApp number not set in env |
| 500 | `{"error": "Failed to send messages to all numbers"}` | All direct send attempts failed |
| 500 | `{"error": "Internal server error"}` | Unhandled exception |

### Implementation Logic

1. Validate `WHATSAPP_NUMBER` config exists
2. Parse comma-separated phone numbers
3. Build formatted WhatsApp message text
4. **Attempt**: Enqueue messages in Supabase `message_queue`
5. **Fallback**: If queue unavailable, call OpenWA API directly for each number
6. On partial failure: return success if at least one number received the message

### WhatsApp Message Format

```
*New Product Enquiry*

*Customer Details:*
Name: [name]
Mobile: [mobile]
Address: [address]
Additional Details: [details or "None"]

*Product Details:*
Product: [name]
ID: [id]
Size: [size]
Finish: [finish]
Catalog: [catalog]
Link: [productLink]
```

---

## Endpoint: POST /api/contact

**Purpose**: Submit a general contact message (from home page contact form). Sends a WhatsApp message to the business owner(s).

**Authentication**: None (public endpoint)  
**Rate Limiting**: None implemented (planned)

### Request

```http
POST /api/contact
Content-Type: application/json
```

```json
{
  "name": "string",     // Sender name (required)
  "mobile": "string",   // Sender phone (required)
  "message": "string"   // Message content (required)
}
```

### Response — Success

```json
{
  "success": true
}
```

### Response — Errors

| Status | Body | Cause |
|--------|------|-------|
| 400 | `{"error": "...validation message..."}` | Missing required fields |
| 500 | `{"error": "..."}` | Server or WhatsApp API error |

### WhatsApp Message Format (Approximate)

```
*New Contact Message*

Name: [name]
Mobile: [mobile]
Message: [message]
```

---

## Planned APIs (Phase 3+)

### GET /api/tiles
**Purpose**: Fetch tile catalog from Supabase database  
**Query Params**: `catalog`, `finish`, `size`, `application`, `page`, `limit`

### GET /api/tiles/[slug]
**Purpose**: Fetch single tile by slug from database

### POST /api/analytics/event
**Purpose**: Track tile view / visualization events server-side

### GET /api/admin/queue
**Purpose**: Admin view of message queue status (protected)

---

## External API Dependencies

### OpenWA REST API
| Field | Value |
|-------|-------|
| Base URL | `OPENWA_API_URL` (default: `http://localhost:2785`) |
| Auth Header | `X-API-Key: [OPENWA_API_KEY]` |
| Send Message | `POST /api/sessions/{sessionId}/messages/send-text` |
| Body | `{ chatId: "91xxxxxxxxxx@c.us", text: "..." }` |
| Phone Format | 10-digit → prepend `91` → append `@c.us` |

### Supabase REST API (via SDK)
| Operation | Table | Purpose |
|-----------|-------|---------|
| INSERT | `message_queue` | Enqueue messages |
| SELECT | `message_queue` | Fetch pending/retrying messages |
| UPDATE | `message_queue` | Update status (PROCESSING/SENT/FAILED) |
| DELETE | `message_queue` | Cleanup old sent/failed messages |
