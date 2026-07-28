# RISKS.md — Risk Register & Mitigation Plans
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## Risk Matrix

| ID | Risk | Likelihood | Impact | Severity | Status |
|----|------|-----------|--------|----------|--------|
| RISK-001 | OpenWA blocked by Meta | HIGH | HIGH | 🔴 CRITICAL | ACTIVE |
| RISK-002 | No rate limiting → WhatsApp spam | MEDIUM | HIGH | 🔴 CRITICAL | ACTIVE |
| RISK-003 | AI model latency too high | MEDIUM | HIGH | 🟠 HIGH | PLANNED |
| RISK-004 | Catalog.json data quality | MEDIUM | MEDIUM | 🟡 MEDIUM | ACTIVE |
| RISK-005 | Netlify function timeout | LOW | MEDIUM | 🟡 MEDIUM | MONITORED |
| RISK-006 | Tile texture images missing | MEDIUM | HIGH | 🟠 HIGH | ACTIVE |
| RISK-007 | Mobile canvas performance | LOW | MEDIUM | 🟡 MEDIUM | MONITORED |
| RISK-008 | Browser compatibility | LOW | LOW | 🟢 LOW | MONITORED |
| RISK-009 | Supabase service downtime | LOW | LOW | 🟢 LOW | MITIGATED |
| RISK-010 | SEO penalty from duplicate content | LOW | MEDIUM | 🟡 MEDIUM | MONITORED |
| RISK-011 | AI Pipeline GPU Costs | HIGH | HIGH | 🟠 HIGH | PLANNED |
| RISK-012 | Glass tables (Tile clipping) | HIGH | MEDIUM | 🟡 MEDIUM | PLANNED |
| RISK-013 | Mobile Safari Memory Crashes | MEDIUM | HIGH | 🟠 HIGH | PLANNED |

---

## Detailed Risk Analysis

---

### RISK-001: OpenWA Blocked by Meta

**Status**: 🔴 CRITICAL — ACTIVE  
**Likelihood**: HIGH (Meta periodically bans unofficial API users)  
**Impact**: Business loses WhatsApp enquiry functionality entirely

**Description**: OpenWA is an unofficial WhatsApp automation tool. Meta's terms of service prohibit automated messaging via unofficial APIs. Accounts using OpenWA risk being temporarily or permanently banned.

**Mitigation Plan**:
1. **Immediate**: Keep OpenWA session active with legitimate human usage alongside automated messages
2. **Short-term**: Implement email fallback (Resend or Nodemailer) as alternative notification channel
3. **Medium-term**: Evaluate migration to official **WhatsApp Business Cloud API** (Meta) which requires business verification
4. **Emergency**: Contact form data displayed in admin UI if both channels fail

**Contingency**: If OpenWA goes down, enquiries should still be logged to Supabase `enquiries` table and operator can call back customers.

---

### RISK-002: No Rate Limiting → Spam Attack

**Status**: 🔴 CRITICAL — ACTIVE  
**Likelihood**: MEDIUM (public API endpoints with no protection)  
**Impact**: Business owner receives hundreds of spam WhatsApp messages; potential number ban

**Description**: `/api/enquiry` and `/api/contact` have no rate limiting, CAPTCHA, or validation. A script could send thousands of fake enquiries.

**Mitigation Plan**:
1. **Phase 2 Task**: Add IP-based rate limiting (5 requests per IP per hour)
2. **Phase 2 Task**: Add hCaptcha or Cloudflare Turnstile to both forms
3. **Phase 2 Task**: Add Zod input validation to reject malformed requests
4. **Monitor**: Set up Supabase alerts if `message_queue` rows exceed 50/hour

---

### RISK-003: AI Model Latency (Phase 4)

**Status**: 🟠 HIGH — PLANNED  
**Likelihood**: MEDIUM (GPU cold starts are common on serverless)  
**Impact**: Slow auto-segmentation causes poor user experience

**Description**: AI models like SAM and Depth Anything require GPU inference. On serverless platforms (Replicate, Modal), cold starts can take 10–30 seconds.

**Mitigation Plan**:
1. **Design**: Fallback to manual polygon drawing if AI fails or times out
2. **Infrastructure**: Evaluate serverless GPU providers with keep-warm (Modal.com)
3. **UX**: Show progressive loading with clear status messages ("Analyzing your room...")
4. **Optimization**: Use smallest viable model variant (SAM 2 ViT-B, Depth Anything Small)
5. **Caching**: Cache depth maps and masks per image hash using Supabase

---

### RISK-004: Catalog.json Data Quality

**Status**: 🟡 MEDIUM — ACTIVE  
**Likelihood**: MEDIUM (OCR errors common in PDF extraction)  
**Impact**: Wrong tile names, sizes, or finish types displayed to customers

**Description**: The tile catalog is generated via OCR from PDF catalogs. OCR errors can produce garbled names, wrong sizes, or missing fields.

**Mitigation Plan**:
1. **Current**: `manual_audit_ui.py` (Tkinter) provides human review step before publishing
2. **Standard**: All tiles must pass `auto_audit.py` quality check before manual review
3. **Monitoring**: Any tile with `name = "Unknown"` or `size = "Unknown"` flagged for review
4. **Fallback**: `mapCatalogTile()` uses `design_id` as fallback name if `name` is missing/Unknown

---

### RISK-005: Netlify Function Timeout (10s limit)

**Status**: 🟡 MEDIUM — MONITORED  
**Likelihood**: LOW (current API routes are fast)  
**Impact**: Enquiry or contact API times out; customer gets error

**Description**: Netlify serverless functions have a default 10-second execution limit. Current APIs are well within this limit, but Phase 4 AI routes could exceed it.

**Mitigation Plan**:
1. **Architecture**: AI model inference routed to dedicated microservice (not Netlify function)
2. **Monitor**: Log response times in each API route
3. **Async**: For slow operations, return 202 Accepted immediately and process asynchronously via queue

---

### RISK-006: Tile Texture Images Missing / 404

**Status**: 🟠 HIGH — ACTIVE  
**Likelihood**: MEDIUM (images from Python pipeline must be manually deployed)  
**Impact**: Visualizer shows broken images; catalog looks empty

**Description**: Tile texture images are stored in `/public/extracted/`. These are large binary files that may not be in the git repository (often gitignored). If they're missing after a fresh clone/deploy, all tile images will 404.

**Mitigation Plan**:
1. **Immediate**: Verify `/public/extracted/` is committed to git (despite large files)
2. **Alternative**: Use `.gitattributes` with Git LFS for large image files
3. **Phase 3**: Migrate images to Supabase Storage (CDN-served, version-controlled)
4. **Fallback UI**: Show placeholder image if texture fails to load

---

### RISK-007: Mobile Canvas Performance

**Status**: 🟡 MEDIUM — MONITORED  
**Likelihood**: LOW (current implementation is reasonably optimized)  
**Impact**: Laggy canvas on low-end Android devices; poor user experience

**Description**: Konva.js renders tile textures using multiple `<KonvaImage>` nodes. On large polygons with small tile scale, this can mean 50+ canvas elements rendering simultaneously, causing frame drops on low-end devices.

**Mitigation Plan**:
1. **Immediate**: Enforce minimum tile scale (0.5×) to prevent too many tiles
2. **Short-term**: Use canvas `createPattern()` instead of multiple KonvaImage nodes for better performance
3. **Testing**: Test on budget Android devices (Redmi, Realme) that are common in Bhusawal market

---

### RISK-008: Browser Compatibility

**Status**: 🟢 LOW — MONITORED  
**Likelihood**: LOW  
**Impact**: Visualizer broken on older browsers

**Description**: Konva.js uses Canvas 2D API. Very old browsers (IE 11) don't support this. `URL.createObjectURL()` requires modern browser.

**Mitigation Plan**: Target Chrome 90+, Firefox 88+, Safari 14+, Edge 90+. India mobile market is predominantly Chrome on Android — well supported.

---

### RISK-009: Supabase Service Downtime

**Status**: 🟢 LOW — MITIGATED  
**Likelihood**: LOW  
**Impact**: Queue unavailable; messages fall back to direct API

**Description**: Supabase cloud service experiences rare outages.

**Mitigation**: Already mitigated. `/api/enquiry` has direct OpenWA API fallback if queue enqueue fails. Enquiries are never lost due to Supabase downtime alone.

---

### RISK-010: SEO Duplicate Content

**Status**: 🟡 MEDIUM — MONITORED  
**Likelihood**: LOW  
**Impact**: Search ranking penalized for duplicate tile product pages

**Description**: Many tiles from same catalog may have similar descriptions if OCR produces generic text.

**Mitigation Plan**:
1. Ensure each tile page has unique title tag with product code
2. Generate unique meta descriptions using tile attributes
3. Use canonical tags where appropriate
4. Add unique content per product page in Phase 3 (extended descriptions)

---

### RISK-011: AI Pipeline GPU Costs

**Status**: 🟠 HIGH — PLANNED  
**Likelihood**: HIGH (GPUs are inherently expensive)  
**Impact**: Application becomes financially unviable

**Description**: Running SAM 2 and Depth Anything on EC2 can cost $700+/month. 

**Mitigation Plan**:
1. Use serverless GPUs (Modal.com) to pay per millisecond
2. Cache AI outputs in Supabase by hashing the image, preventing duplicate processing
3. Downsample images to 1024px on the client before upload

---

### RISK-012: Glass Tables (Tile Clipping)

**Status**: 🟡 MEDIUM — PLANNED  
**Likelihood**: HIGH (glass tables are common in living rooms)  
**Impact**: Visualizer breaks realism by painting tiles over transparent surfaces

**Description**: AI segmentation models struggle with transparent objects, either omitting them completely or including the reflection.

**Mitigation Plan**:
1. Provide the manual polygon drawing tool as an override
2. Phase 5: Investigate specific glass segmentation networks if customer demand requires it

---

### RISK-013: Mobile Safari Memory Crashes

**Status**: 🟠 HIGH — PLANNED  
**Likelihood**: MEDIUM (iOS strictly limits canvas memory)  
**Impact**: App crashes silently on iPhones

**Description**: Using WebGL and multiple canvas contexts for 1080p images can exceed iOS memory limits (~300MB per tab).

**Mitigation Plan**:
1. Explicitly call `URL.revokeObjectURL()` in React cleanup functions
2. Pool WebGL contexts (use only 1 shared canvas for rendering)
3. Downsample massive 4K tile textures to 1024x1024 before loading into GPU

---

## Risk Monitoring Schedule

| Frequency | Action |
|-----------|--------|
| Daily | Check OpenWA session is active and connected |
| Weekly | Review `message_queue` for failed/retrying messages |
| Monthly | Run `npm audit` for security vulnerabilities |
| Per Release | Verify all tile images are accessible |
| Per Phase | Re-evaluate all CRITICAL and HIGH risks |
