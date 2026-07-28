# ERROR_HANDLING_CONTRACTS.md — Error Handling & Recovery
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. Frontend Error Boundaries

Any uncaught React exception MUST be caught by a Next.js `error.tsx` boundary.
- **UI**: Show branded "Something went wrong" message.
- **Action**: Provide a "Reload Application" button.
- **Logging**: Send error stack to Sentry (or console in dev).

---

## 2. AI Pipeline Error Handling

| Scenario | Severity | Fallback / Recovery Strategy | User Message |
|----------|----------|------------------------------|--------------|
| GPU Out of Memory | Fatal | Fail request, restart container | "Our AI is currently overloaded. Please use manual selection." |
| No floor detected | Recoverable | Return empty masks | "Could not detect a clear floor. Please outline it manually." |
| Image too dark/blurry | Recoverable | Skip Guided Filter | (Silent fallback) |
| Timeout (>10s) | Fatal | Return 504 Timeout | "Analysis took too long. Please use manual selection." |

---

## 3. WebGL Render Error Handling

| Scenario | Severity | Fallback / Recovery Strategy | User Message |
|----------|----------|------------------------------|--------------|
| WebGL Not Supported | Fatal | Render using Canvas 2D without perspective | (Silent fallback to 2D mode) |
| Context Lost | Recoverable | Call `gl.getExtension('WEBGL_lose_context')`, re-init | (Transparent to user, short freeze) |
| Out of Memory (iOS) | Fatal | Clear all caches, prompt reload | "Browser memory limit reached. Page will reload." |

---

## 4. API & Database Error Handling

- **Database Unreachable**: Enquiries fail to insert. 
  - *Recovery*: Store in `localStorage` and retry on next page load. Show user: "Enquiry saved offline. Will send when connected."
- **OpenWA Unreachable**: 
  - *Recovery*: Supabase `message_queue` handles exponential backoff. No error shown to user if Supabase insert succeeds.

---

## 5. Standardized Error Response (API)

All API routes MUST return errors in this JSON format:
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. Please try again in 5 minutes.",
    "details": null
  }
}
```
No unhandled exceptions (stack traces) should ever leak to the HTTP response.
