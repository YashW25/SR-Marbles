# 01_BACKEND.md — Backend Development Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Server-Side Logic, API Routes, Queue System, Configuration  
> Last Updated: 2026-07-03

---

## Objective

Define the standards, specifications, acceptance criteria, and test plans for all backend development on this project. "Backend" covers Next.js API Route Handlers, the queue system, service layer, configuration, and all server-side business logic.

---

## Current Backend State

| Component | File | Status |
|-----------|------|--------|
| Enquiry API | `src/app/api/enquiry/route.ts` | ✅ Functional, no validation |
| Contact API | `src/app/api/contact/route.ts` | ✅ Functional, no validation |
| Queue Service | `src/services/QueueService.ts` | ✅ Functional |
| Queue Processor | `src/lib/queueProcessor.ts` | ✅ Functional |
| Queue Worker | `src/workers/queueWorker.ts` | ✅ Functional |
| Configuration | `src/config.ts` | ✅ Functional |

**Critical gaps**: No input validation, no rate limiting, no CAPTCHA, no error monitoring.

---

## Requirements

### REQ-B-001: Input Validation (Zod)
Every API route MUST validate all incoming request bodies before processing.

```typescript
// Pattern: always validate before processing
import { z } from 'zod';

const schema = z.object({ ... });
const result = schema.safeParse(body);
if (!result.success) {
  return NextResponse.json(
    { error: 'Validation failed', details: result.error.flatten() },
    { status: 400 }
  );
}
const data = result.data; // Fully typed and validated
```

**Schemas required**:
- `EnquirySchema` — for `/api/enquiry`
- `ContactSchema` — for `/api/contact`
- `TilesQuerySchema` — for `/api/tiles` (Phase 3)
- `AnalyticsEventSchema` — for `/api/analytics/event` (Phase 3)

### REQ-B-002: Rate Limiting
All public API routes MUST implement IP-based rate limiting.

**Limits**:
- `/api/enquiry` — 5 requests per IP per hour
- `/api/contact` — 5 requests per IP per hour
- `/api/tiles` — 100 requests per IP per minute (Phase 3)

**Implementation**: Use in-memory rate limiter (acceptable for single-server Netlify deployment) or Netlify Edge Middleware.

```typescript
// Rate limit response
return NextResponse.json(
  { error: 'Too many requests. Please try again later.' },
  { status: 429, headers: { 'Retry-After': '3600' } }
);
```

### REQ-B-003: Error Handling
All API routes MUST:
1. Wrap all logic in try/catch
2. Return typed error responses
3. Log errors with module prefix
4. Never expose stack traces or internal details to the client
5. Handle network errors from external APIs gracefully

```typescript
// Standard error response shape
type ErrorResponse = {
  error: string;          // User-facing message
  code?: string;          // Machine-readable code (optional)
  details?: unknown;      // Validation details (optional, non-sensitive)
}
```

### REQ-B-004: Configuration
All environment variables MUST be accessed via the `Config` object in `src/config.ts`. Direct `process.env` access in API routes is PROHIBITED.

```typescript
// Correct
import { Config } from '@/config';
const apiKey = Config.openwa.apiKey;

// Wrong - never do this
const apiKey = process.env.OPENWA_API_KEY;
```

### REQ-B-005: Response Types
All API routes MUST return typed JSON responses using `NextResponse.json()`.

Success response shape:
```typescript
type SuccessResponse<T = void> = {
  success: true;
  data?: T;
  method?: string;
}
```

### REQ-B-006: Logging
All backend logging MUST use the module prefix pattern:
```typescript
console.log('[EnquiryRoute] Processing enquiry for tile:', tile.id);
console.error('[QueueProcessor] Failed to process message:', error.message);
console.warn('[Config] Supabase config missing. Queue disabled.');
```

### REQ-B-007: WhatsApp Message Queue
The queue system MUST:
1. Attempt Supabase enqueue first
2. Fall back to direct API if queue unavailable
3. Never drop an enquiry silently
4. Process messages in FIFO order
5. Retry up to `Config.queue.maxRetries` times
6. Mark as FAILED after max retries
7. Clean up sent/failed messages after retention period

---

## Planned API Endpoints (Phase 3+)

### GET /api/tiles
```typescript
// Query params
interface TilesQuery {
  catalog?: string;
  finish?: string;
  size?: string;
  application?: 'Wall' | 'Ground' | 'Both';
  search?: string;
  page?: number;       // default: 1
  limit?: number;      // default: 24, max: 100
}

// Response
interface TilesResponse {
  tiles: Tile[];
  total: number;
  page: number;
  totalPages: number;
}
```

### POST /api/analytics/event
```typescript
interface AnalyticsEventBody {
  event_type: 'VIEW' | 'VISUALIZE' | 'SHARE' | 'ENQUIRY';
  tile_id?: string;
  session_id: string;
  metadata?: Record<string, unknown>;
}
```

### POST /api/ai/segment (Phase 4)
```typescript
interface SegmentRequest {
  imageUrl: string;       // Uploaded to Supabase Storage
  type: 'floor' | 'wall' | 'auto';
}

interface SegmentResponse {
  masks: Array<{
    polygon: Array<{x: number; y: number}>;
    confidence: number;
    label: 'floor' | 'wall' | 'ceiling' | 'furniture';
  }>;
  processingTimeMs: number;
}
```

---

## Expected Behaviour

### /api/enquiry (POST)
1. Receive JSON body
2. Validate against EnquirySchema (return 400 if invalid)
3. Check rate limit (return 429 if exceeded)
4. Build WhatsApp message text
5. Try to enqueue in Supabase
6. On success: return `{ success: true, method: 'queue' }`
7. On queue failure: try direct OpenWA API for each number
8. On partial success: return `{ success: true, method: 'direct' }`
9. On total failure: return 500 with error message
10. Log every step with `[EnquiryRoute]` prefix

### Queue Processor
1. Poll `message_queue` for PENDING/RETRYING messages every 1000ms
2. Lock message by setting status to PROCESSING
3. Send via OpenWA API
4. On success: mark SENT, set `completed_at`
5. On failure: increment `retry_count`, set RETRYING or FAILED
6. Never process the same message twice (optimistic locking via WHERE clause)

---

## Success Criteria

- [ ] All API routes return TypeScript-typed responses
- [ ] All API routes validate input with Zod before processing
- [ ] All API routes return 400 for missing/invalid fields
- [ ] Rate limiting blocks > 5 requests/hour/IP on enquiry/contact
- [ ] Rate limiting returns 429 with `Retry-After` header
- [ ] Queue enqueues messages to Supabase when configured
- [ ] Queue falls back to direct API when Supabase unavailable
- [ ] Queue retries failed messages up to max_retries
- [ ] Queue marks permanently failed messages as FAILED
- [ ] Cleanup removes SENT/FAILED messages after retention period
- [ ] No `process.env` direct access in API routes
- [ ] No secrets in any response body or logs
- [ ] TypeScript compilation produces zero errors
- [ ] ESLint produces zero warnings

---

## Failure Conditions

- ❌ API route returns 200 for invalid input body
- ❌ API route exposes stack trace or internal error details
- ❌ `OPENWA_API_KEY` or `WHATSAPP_NUMBER` appears in any response
- ❌ Queue silently drops messages
- ❌ Multiple workers process the same message (race condition)
- ❌ Direct `process.env` access in production code
- ❌ TypeScript `any` type in any backend file
- ❌ Missing error handling for external API calls

---

## Performance Targets

| Metric | Target |
|--------|--------|
| `/api/enquiry` response time | < 500ms (excluding OpenWA) |
| `/api/contact` response time | < 500ms |
| Queue enqueue time | < 100ms |
| Queue processor per message | < 3s (including OpenWA wait) |
| Queue poll latency | < 10ms |

---

## Known Risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| OpenWA downtime | Enquiries lost | Queue system buffers; direct fallback |
| Supabase downtime | Queue unavailable | Direct API fallback |
| Rate limit bypass (proxies) | Spam | CAPTCHA as secondary defense |
| WhatsApp number ban | No delivery | Email fallback (Phase 2) |

---

## Test Cases

### Unit Tests
```typescript
// config.ts
test('parseBool: true → true')
test('parseBool: false → false')
test('parseBool: undefined → defaultValue')
test('parseNumber: valid string → number')
test('Queue disabled when Supabase config missing')

// QueueService
test('enqueue: valid items → inserts to Supabase')
test('enqueue: Supabase unavailable → returns false')
```

### Integration Tests
```typescript
// POST /api/enquiry
test('valid body → 200 success')
test('missing tile.id → 400')
test('missing contact.name → 400')
test('missing contact.mobile → 400')
test('invalid mobile format → 400')
test('rate limit exceeded → 429')
test('Supabase down → falls back to direct, returns 200')
test('all channels fail → 500')

// POST /api/contact
test('valid body → 200 success')
test('missing name → 400')
test('missing message → 400')
```

### Queue Integration Tests
```typescript
test('PENDING message → processed → marked SENT')
test('Failed message → retry_count incremented → RETRYING')
test('max retries reached → marked FAILED')
test('cleanup → SENT older than retention → deleted')
test('concurrent workers → no duplicate processing')
```

---

## Completion Checklist

- [ ] Zod validation on all API routes (Phase 2)
- [ ] Rate limiting on enquiry and contact (Phase 2)
- [ ] CAPTCHA integration (Phase 2)
- [ ] Email fallback when WhatsApp fails (Phase 2)
- [ ] `/api/tiles` endpoint with filters (Phase 3)
- [ ] `/api/analytics/event` endpoint (Phase 3)
- [ ] `/api/ai/segment` endpoint (Phase 4)
- [ ] `/api/ai/depth` endpoint (Phase 4)
- [ ] All unit tests written and passing
- [ ] All integration tests written and passing
- [ ] Zero TypeScript errors
- [ ] Zero ESLint warnings
- [ ] All brain docs updated after each change

---

## Future Improvements

- Webhook for delivery receipts from OpenWA
- Admin API for queue management (authenticated)
- Request deduplication (idempotency keys)
- Response caching for `/api/tiles` with `Cache-Control`
- GraphQL endpoint for catalog queries (Phase 4+)
- Server-Sent Events for realtime queue status
