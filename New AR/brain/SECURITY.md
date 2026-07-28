# SECURITY.md — Security Architecture & Threat Model
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. Security Posture Overview

| Area | Current State | Risk Level |
|------|--------------|-----------|
| Authentication | None (public site) | Low (no user data) |
| API Keys | Environment variables | Medium |
| Database | Service role key server-side | Medium |
| File Storage | Static local files | Low |
| WhatsApp Numbers | Env var (comma-separated) | Medium |
| Input Validation | Minimal (Phase 1) | Medium |
| Rate Limiting | None | High |

---

## 2. Secret & API Key Management

### Environment Variables

All secrets stored in `.env.local` (never committed to version control).

| Variable | Access | Purpose | Security Note |
|----------|--------|---------|---------------|
| `NEXT_PUBLIC_SUPABASE_URL` | Public (browser) | Supabase connection URL | Safe — needed client-side |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Public (browser) | Supabase read-only access | Safe — protected by RLS |
| `SUPABASE_SERVICE_ROLE_KEY` | Server ONLY | Full DB access for queue worker | **NEVER expose to client** |
| `SUPABASE_URL` | Server only | Alternative for server-side use | Server-side only |
| `SUPABASE_ANON_KEY` | Server only | Alternative for server-side use | Server-side only |
| `OPENWA_API_URL` | Server only | OpenWA API base URL | Server-side only |
| `OPENWA_API_KEY` | Server only | OpenWA authentication | **NEVER expose to client** |
| `OPENWA_SESSION_ID` | Server only | WhatsApp session identifier | Server-side only |
| `WHATSAPP_NUMBER` | Server only | Target WhatsApp number(s) | **NEVER expose to client** |
| `ENABLE_MESSAGE_QUEUE` | Server only | Feature flag for queue | Server-side only |
| `ENABLE_WHATSAPP_QUEUE` | Server only | Feature flag | Server-side only |
| `ENABLE_REALTIME` | Server only | Feature flag | Server-side only |
| `QUEUE_ENABLED` | Server only | Master queue toggle | Server-side only |

### Rules
1. **`SUPABASE_SERVICE_ROLE_KEY`** must NEVER be used in any file with `"use client"` or imported into client components
2. **`OPENWA_API_KEY`** must NEVER be exposed in responses or logs
3. **`WHATSAPP_NUMBER`** must NEVER be included in client-side bundles
4. `.env.local` is listed in `.gitignore` — verify before every commit

---

## 3. API Security

### Current Vulnerabilities

| Vulnerability | Endpoint | Severity | Mitigation |
|---------------|----------|----------|-----------|
| No rate limiting | `/api/enquiry` | HIGH | Add `rate-limit` middleware (Phase 2) |
| No rate limiting | `/api/contact` | HIGH | Add `rate-limit` middleware (Phase 2) |
| No input validation | Both endpoints | MEDIUM | Add Zod validation (Phase 2) |
| No CAPTCHA | Both endpoints | MEDIUM | Add hCaptcha or Cloudflare Turnstile |
| Phone number injection | `/api/enquiry` | LOW | Numbers come from env, not user input |

### Planned Mitigations

```typescript
// Planned: Input validation with Zod
import { z } from 'zod';

const EnquirySchema = z.object({
  tile: z.object({
    id: z.string().min(1).max(100),
    name: z.string().min(1).max(200),
    size: z.string().max(50),
    finish: z.string().max(50),
    catalog: z.string().max(100),
  }),
  contact: z.object({
    name: z.string().min(2).max(100),
    mobile: z.string().regex(/^[6-9]\d{9}$/), // Indian mobile
    address: z.string().min(5).max(500),
    details: z.string().max(1000).optional(),
  }),
  productLink: z.string().url(),
});
```

---

## 4. Data Privacy

### Data Collected (Current)
| Data | Where Stored | Retention |
|------|-------------|-----------|
| Customer name (enquiry) | Supabase `message_queue` | 24 hours (auto-delete) |
| Customer mobile (enquiry) | Supabase `message_queue` | 24 hours (auto-delete) |
| Customer address (enquiry) | Supabase `message_queue` | 24 hours (auto-delete) |
| Room photo (visualization) | Browser memory only | Session only (never uploaded) |
| Analytics (tile views) | Browser localStorage | Persistent (no PII) |

### Data NOT Collected
- No cookies (no cookie consent needed)
- No user accounts or login credentials
- No room photos stored on server
- No payment information

### Compliance
- **PDPB (India)**: Room photos are processed client-side only — no upload means no data storage obligation
- **GDPR**: No EU users targeted; no personal data stored beyond 24h

---

## 5. WhatsApp Security

### Phone Number Format
- 10-digit Indian numbers: prepend `91`, append `@c.us`
- Multi-recipient: comma-separated in `WHATSAPP_NUMBER`
- **Never trust user-provided chat IDs** — always construct from verified env numbers

### OpenWA API
- API key in header (`X-API-Key`) — use HTTPS in production
- Self-hosted on LAN or VPN — not publicly accessible
- Session ID must not be guessable

---

## 6. Content Security

### File Upload Validation
- `accept="image/*"` — browser-level restriction
- No server-side file upload (client-only blob URL)
- No execution of uploaded content on server
- Risk: Minimal (client-only processing)

### Tile Images
- Served from `/public/extracted/` — static files
- No user-controlled file paths in image src
- `texturePath` values come from `catalog.json` (audited offline)

---

## 7. Infrastructure Security

### Netlify Deployment
- HTTPS enforced by default
- Environment variables set in Netlify dashboard (not in code)
- Git-based deployment — main branch only

### Supabase
- RLS (Row Level Security) to be enforced when moving to Phase 3
- Service role key used only in server-side API routes
- Anon key has limited permissions

---

## 8. Incident Response Plan

1. **API Key Compromised**: Rotate immediately in Supabase/Netlify dashboard → Invalidate old key → Review logs
2. **WhatsApp Spam**: Disable `ENABLE_MESSAGE_QUEUE` → Add rate limiting → Investigate source
3. **Database Breach**: Revoke service role key → Rotate anon key → Notify Supabase → Assess exposed data
4. **Deployment Issue**: Rollback via Netlify dashboard → Deploy previous commit

---

## 9. Security Roadmap

| Priority | Task | Phase |
|----------|------|-------|
| HIGH | Add rate limiting to API routes | Phase 2 |
| HIGH | Add Zod input validation to all APIs | Phase 2 |
| MEDIUM | Add CAPTCHA to contact/enquiry forms | Phase 2 |
| MEDIUM | Implement RLS on Supabase tables | Phase 3 |
| LOW | Add Content-Security-Policy header | Phase 3 |
| LOW | Add API authentication for admin routes | Phase 4 |
