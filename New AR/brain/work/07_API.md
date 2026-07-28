# 07_API.md — API Design Standards & Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: All REST API endpoints, design patterns, versioning  
> Last Updated: 2026-07-03

---

## Objective

Define API design standards, complete endpoint specifications, error code catalogue, versioning strategy, and the acceptance criteria for all API development. Every API endpoint must conform to these standards.

---

## API Design Principles

1. **RESTful**: Follow REST conventions (HTTP methods, status codes)
2. **Typed**: All request/response schemas explicitly typed in TypeScript
3. **Validated**: All inputs validated with Zod before processing
4. **Consistent**: Same error shape across all endpoints
5. **Documented**: Every endpoint documented in `brain/API.md` upon creation
6. **Tested**: Every endpoint has integration tests
7. **Rate Limited**: Public endpoints rate limited
8. **Secure**: No secrets in responses; sensitive fields never logged

---

## Standard Response Shapes

### Success Response
```typescript
// Generic success (no data)
{ "success": true }

// Success with data
{ "success": true, "data": T }

// Success with pagination
{
  "success": true,
  "data": T[],
  "pagination": {
    "page": number,
    "limit": number,
    "total": number,
    "totalPages": number,
    "hasNext": boolean,
    "hasPrev": boolean
  }
}

// Success with method info
{ "success": true, "method": "queue" | "direct" }
```

### Error Response
```typescript
{
  "error": string,           // User-facing message (always present)
  "code"?: string,           // Machine-readable code (optional)
  "details"?: unknown        // Validation errors (optional, non-sensitive)
}
```

### Standard HTTP Status Codes

| Code | Meaning | When to Use |
|------|---------|-------------|
| 200 | OK | Successful GET, successful action |
| 201 | Created | Resource successfully created |
| 400 | Bad Request | Validation failed, missing required field |
| 401 | Unauthorized | Authentication required |
| 403 | Forbidden | Valid auth, insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Duplicate resource |
| 422 | Unprocessable | Request understood but invalid (semantic error) |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unhandled exception |
| 503 | Service Unavailable | External dependency down |
| 408 | Request Timeout | External service timeout |

---

## Complete API Catalogue

---

### ── PHASE 1 (CURRENT) ──────────────────────────────────────

---

### POST /api/enquiry

**Status**: ✅ Active  
**Rate Limit**: 5/hour/IP (Phase 2)  
**Auth**: None  
**Purpose**: Submit product enquiry → WhatsApp notification

**Request Schema** (Zod — Phase 2):
```typescript
const EnquirySchema = z.object({
  tile: z.object({
    id: z.string().min(1).max(100),
    name: z.string().min(1).max(200),
    size: z.string().max(50).default('Unknown'),
    finish: z.string().max(50).default('Unknown'),
    catalog: z.string().max(100).default('Unknown'),
  }),
  contact: z.object({
    name: z.string().min(2, 'Name must be at least 2 characters').max(100),
    mobile: z.string()
      .regex(/^[6-9]\d{9}$/, 'Enter a valid 10-digit Indian mobile number'),
    address: z.string().min(5, 'Address too short').max(500),
    details: z.string().max(1000).optional(),
  }),
  productLink: z.string().url('Must be a valid URL').max(500),
});
```

**Response**:
```typescript
// 200 Success
{ "success": true, "method": "queue" | "direct" }

// 400 Validation error
{ "error": "Validation failed", "code": "VALIDATION_ERROR", "details": {...} }

// 429 Rate limited
{ "error": "Too many requests. Please try again in 1 hour.", "code": "RATE_LIMIT" }

// 500 Server error
{ "error": "Internal server error", "code": "INTERNAL_ERROR" }
```

**Logging**:
```
[EnquiryRoute] Received enquiry for tile: {tile.id} from: {contact.mobile[-4:]}
[EnquiryRoute] Enqueued successfully for {N} recipients
[EnquiryRoute] Queue failed, attempting direct. Error: {message}
[EnquiryRoute] Direct send complete. Success: {N}/{total}
```

---

### POST /api/contact

**Status**: ✅ Active  
**Rate Limit**: 5/hour/IP (Phase 2)  
**Auth**: None  
**Purpose**: General contact form → WhatsApp notification

**Request Schema** (Zod — Phase 2):
```typescript
const ContactSchema = z.object({
  name: z.string().min(2).max(100),
  mobile: z.string().regex(/^[6-9]\d{9}$/, 'Enter valid mobile number'),
  message: z.string().min(10, 'Message too short').max(2000),
});
```

**Response**:
```typescript
// 200 Success
{ "success": true }

// 400 Validation error
{ "error": "...", "code": "VALIDATION_ERROR", "details": {...} }
```

---

### ── PHASE 3 (PLANNED) ───────────────────────────────────────

---

### GET /api/tiles

**Status**: ⬜ Planned (Phase 3)  
**Rate Limit**: 100/minute/IP  
**Auth**: None (public)  
**Cache**: `Cache-Control: public, max-age=300` (5 minute cache)  
**Purpose**: Fetch tile catalog from Supabase with filtering and pagination

**Query Parameters** (Zod):
```typescript
const TilesQuerySchema = z.object({
  catalog: z.string().max(100).optional(),
  finish: z.string().max(50).optional(),
  size: z.string().max(50).optional(),
  application: z.enum(['Wall', 'Ground', 'Both']).optional(),
  search: z.string().max(200).optional(),
  page: z.coerce.number().int().min(1).default(1),
  limit: z.coerce.number().int().min(1).max(100).default(24),
});
```

**Response**:
```typescript
{
  "success": true,
  "data": Tile[],
  "pagination": {
    "page": 1,
    "limit": 24,
    "total": 247,
    "totalPages": 11,
    "hasNext": true,
    "hasPrev": false
  }
}
```

**Supabase query**:
```typescript
let query = supabase
  .from('tiles')
  .select('*', { count: 'exact' })
  .eq('is_active', true);

if (params.catalog) query = query.eq('catalog', params.catalog);
if (params.finish) query = query.eq('finish', params.finish);
if (params.application) query = query.eq('application', params.application);
if (params.search) query = query.textSearch('name', params.search);

const from = (params.page - 1) * params.limit;
query = query.range(from, from + params.limit - 1);
```

---

### GET /api/tiles/[slug]

**Status**: ⬜ Planned (Phase 3)  
**Auth**: None  
**Cache**: `Cache-Control: public, max-age=300`  
**Purpose**: Fetch single tile by slug

**Response**:
```typescript
// 200 Found
{ "success": true, "data": Tile }

// 404 Not found
{ "error": "Tile not found", "code": "NOT_FOUND" }
```

---

### GET /api/tiles/filters

**Status**: ⬜ Planned (Phase 3)  
**Auth**: None  
**Cache**: `Cache-Control: public, max-age=3600` (1 hour)  
**Purpose**: Fetch all available filter options (catalogs, finishes, sizes)

**Response**:
```typescript
{
  "success": true,
  "data": {
    "catalogs": string[],
    "finishes": string[],
    "sizes": string[],
    "applications": ["Wall", "Ground", "Both"]
  }
}
```

---

### POST /api/analytics/event

**Status**: ⬜ Planned (Phase 3)  
**Rate Limit**: 1000/minute/IP (analytics events are high volume)  
**Auth**: None  
**Purpose**: Track tile views, visualizations, and other events server-side

**Request Schema**:
```typescript
const AnalyticsEventSchema = z.object({
  event_type: z.enum(['VIEW', 'VISUALIZE', 'SHARE', 'ENQUIRY']),
  tile_id: z.string().max(100).optional(),
  session_id: z.string().uuid(),
  metadata: z.record(z.unknown()).optional(),
});
```

**Response**: `{ "success": true }`  
**Note**: Non-blocking — if insert fails, log error but don't fail the client request.

---

### ── PHASE 4 (PLANNED) ───────────────────────────────────────

---

### POST /api/ai/analyze

**Status**: ⬜ Planned (Phase 4)  
**Rate Limit**: 10/hour/IP (expensive operation)  
**Auth**: None  
**Timeout**: 15 seconds  
**Purpose**: Analyze room photo — detect surfaces, room type, generate depth map

**Request Schema**:
```typescript
const AnalyzeRequestSchema = z.object({
  imageData: z.string().min(100),  // Base64 image
  // OR
  imageUrl: z.string().url().optional(),  // If uploaded to Supabase Storage
});
```

**Response** (on success):
```typescript
// Reference: brain/work/06_ROOM_ANALYZER.md → RoomAnalysisResult
{ "success": true, "data": RoomAnalysisResult }
```

**Error responses**:
```typescript
// 408 Timeout
{ "error": "Analysis timed out. Please try manual selection.", "code": "TIMEOUT" }

// 503 AI service down
{ "error": "AI analysis unavailable. Using manual mode.", "code": "SERVICE_UNAVAILABLE" }
```

---

### POST /api/ai/segment

**Status**: ⬜ Planned (Phase 4)  
**Rate Limit**: 10/hour/IP  
**Auth**: None  
**Purpose**: Run SAM 2 segmentation on a surface bounding box

**Request**:
```typescript
const SegmentSchema = z.object({
  imageHash: z.string(),             // Reference to cached image
  boundingBox: z.object({
    x: z.number(), y: z.number(),
    width: z.number(), height: z.number()
  }),
  surfaceType: z.enum(['floor', 'wall']),
});
```

---

### GET /api/admin/queue

**Status**: ⬜ Planned (Phase 3)  
**Auth**: Required (admin token)  
**Purpose**: View message queue status for operations monitoring

**Response**:
```typescript
{
  "success": true,
  "data": {
    "pending": number,
    "processing": number,
    "retrying": number,
    "failed_today": number,
    "sent_today": number,
    "recent": MessageQueueItem[]
  }
}
```

---

### POST /api/visualizations

**Status**: ⬜ Planned (Phase 5)  
**Auth**: None  
**Purpose**: Save visualization for sharing

**Request**:
```typescript
const SaveVisualizationSchema = z.object({
  imageData: z.string(),             // Canvas PNG as base64
  tileId: z.string(),
  roomType: z.string().optional(),
  polygonPoints: z.array(z.object({ x: z.number(), y: z.number() })),
});
```

**Response**:
```typescript
{
  "success": true,
  "data": {
    "id": "uuid",
    "shareUrl": "https://www.srmarbles.in/share/uuid",
    "expiresAt": "2026-07-10T..."
  }
}
```

---

## Error Code Catalogue

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `VALIDATION_ERROR` | 400 | Zod schema validation failed |
| `MISSING_FIELD` | 400 | Required field not provided |
| `INVALID_FORMAT` | 400 | Field format invalid (e.g., invalid mobile) |
| `NOT_FOUND` | 404 | Requested resource does not exist |
| `RATE_LIMIT` | 429 | Rate limit exceeded |
| `TIMEOUT` | 408 | External service or AI model timeout |
| `SERVICE_UNAVAILABLE` | 503 | External dependency unavailable |
| `INTERNAL_ERROR` | 500 | Unhandled exception |
| `AUTH_REQUIRED` | 401 | Endpoint requires authentication |
| `FORBIDDEN` | 403 | Authenticated but insufficient permissions |
| `MISCONFIGURATION` | 500 | Missing required server configuration |

---

## API Versioning Strategy

**Current**: No versioning (v1 implied in all routes)

**Future (Phase 4+)**:
```
/api/v1/tiles    ← Stable, no breaking changes
/api/v2/tiles    ← New schema if breaking change needed
```

**Rules**:
- Never make breaking changes to existing endpoints
- If breaking change needed: create new version, deprecate old
- Document deprecated endpoints with `Deprecated: true` in `brain/API.md`
- Maintain deprecated endpoints for minimum 90 days before removal

---

## Rate Limiting Implementation

```typescript
// lib/rateLimit.ts
import { NextRequest, NextResponse } from 'next/server';

const rateLimitStore = new Map<string, { count: number; resetAt: number }>();

export function rateLimit(
  request: NextRequest,
  limit: number,
  windowMs: number
): NextResponse | null {
  const ip = request.ip ?? request.headers.get('x-forwarded-for') ?? 'anonymous';
  const key = `${ip}:${request.nextUrl.pathname}`;
  const now = Date.now();
  
  const entry = rateLimitStore.get(key);
  
  if (!entry || entry.resetAt < now) {
    rateLimitStore.set(key, { count: 1, resetAt: now + windowMs });
    return null; // Allow
  }
  
  if (entry.count >= limit) {
    const retryAfter = Math.ceil((entry.resetAt - now) / 1000);
    return NextResponse.json(
      { error: 'Too many requests. Please try again later.', code: 'RATE_LIMIT' },
      { 
        status: 429, 
        headers: { 
          'Retry-After': String(retryAfter),
          'X-RateLimit-Limit': String(limit),
          'X-RateLimit-Remaining': '0',
          'X-RateLimit-Reset': String(Math.ceil(entry.resetAt / 1000))
        } 
      }
    );
  }
  
  entry.count++;
  return null; // Allow
}
```

---

## API Testing Standards

Every endpoint must have:

1. **Happy path test**: valid input → 200 success
2. **Missing required field**: → 400 with field name
3. **Invalid field format**: → 400 with format description
4. **Rate limit test**: > limit requests → 429
5. **External service down**: → 503 or fallback behavior
6. **Unexpected error**: → 500 (never crash unhandled)

---

## Success Criteria

- [ ] All active endpoints return typed responses
- [ ] All active endpoints validated with Zod (Phase 2)
- [ ] All public endpoints rate limited (Phase 2)
- [ ] All endpoints documented in `brain/API.md`
- [ ] All endpoints have integration tests
- [ ] Error responses always include `error` string field
- [ ] No secrets or PII in any response body
- [ ] All endpoints handle external service failure gracefully
- [ ] API versioning strategy implemented before first breaking change
- [ ] Response times within performance targets

---

## Failure Conditions

- ❌ Endpoint returns 200 for invalid input
- ❌ Endpoint exposes stack trace in error response
- ❌ Endpoint crashes (uncaught exception) → returns HTML 500
- ❌ Rate limit not applied to public endpoints (Phase 2+)
- ❌ New endpoint added without `brain/API.md` update
- ❌ Breaking change made to existing endpoint without version bump

---

## Performance Targets

| Endpoint | Target P95 Response Time |
|----------|--------------------------|
| POST /api/enquiry | < 500ms |
| POST /api/contact | < 500ms |
| GET /api/tiles | < 150ms |
| GET /api/tiles/[slug] | < 100ms |
| GET /api/tiles/filters | < 100ms |
| POST /api/analytics/event | < 50ms (fire-and-forget) |
| POST /api/ai/analyze | < 5000ms (with caching) |
| POST /api/ai/analyze (cached) | < 50ms |
