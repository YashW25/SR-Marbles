# TESTING.md — Testing Strategy & Coverage
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## Current Testing Status

| Test Type | Coverage | Status |
|-----------|----------|--------|
| Unit Tests | 0% | ❌ None exists |
| Integration Tests | 0% | ❌ None exists |
| Component Tests | 0% | ❌ None exists |
| API Tests | 0% | ❌ None exists |
| E2E Tests | 0% | ❌ None exists |
| Manual Testing | Partial | ✅ Done during development |

> **Priority**: Add automated tests in Phase 2 before Phase 4 AI work begins. AI changes will be too risky without a safety net.

---

## 1. Recommended Testing Stack

| Tool | Purpose |
|------|---------|
| **Vitest** | Unit tests and utility function tests (fast, TypeScript-native) |
| **React Testing Library** | Component tests (user interaction simulation) |
| **Playwright** or **Cypress** | End-to-end browser tests |
| **Supertest** or **MSW** | API route testing |
| **pytest** | Python pipeline unit tests |

---

## 2. Unit Test Plan

### Priority 1: Utility Functions (Easy, High Value)

#### `src/lib/utils/tileUtils.ts`
```
Test: mapCatalogTile() with valid raw tile → returns correct Tile interface
Test: mapCatalogTile() with unknown name → falls back to humanized design_id
Test: mapCatalogTile() with missing fields → returns defaults ("Unknown")
Test: getAllTiles() → returns array of Tile objects
Test: getTileBySlug() with valid slug → returns correct tile
Test: getTileBySlug() with invalid slug → returns undefined
Test: slug generation → lowercase, hyphens for spaces, no special chars
```

#### `src/config.ts`
```
Test: parseBool('true') → true
Test: parseBool('false') → false
Test: parseBool(undefined) → defaultValue
Test: parseNumber('10') → 10
Test: parseNumber(undefined) → defaultValue
Test: Config object populated from env vars
Test: Queue disabled when Supabase config missing
```

#### `src/lib/seoKeywords.ts`
```
Test: getSeoKeywordsString() → returns non-empty string
Test: seoKeywords → array of strings, no duplicates
```

---

## 3. Integration Test Plan

### API Routes

#### `/api/enquiry` (POST)
```
Test: Valid request → success response (mocked OpenWA)
Test: Missing WHATSAPP_NUMBER env → 500 error "Server misconfiguration"
Test: Queue success → { success: true, method: 'queue' }
Test: Queue failure + direct success → { success: true, method: 'direct' }
Test: All methods fail → 500 error
Test: Missing required fields → appropriate error
```

#### `/api/contact` (POST)
```
Test: Valid request → success response
Test: Missing name → 400 error
Test: Missing mobile → 400 error
Test: Missing message → 400 error
```

### Queue System

```
Test: QueueService.enqueue() with valid items → inserts to Supabase
Test: QueueService.enqueue() without Supabase config → returns false
Test: processQueueBatch() with PENDING messages → processes and marks SENT
Test: processQueueBatch() on OpenWA failure → increments retry_count, sets RETRYING
Test: processQueueBatch() after maxRetries → marks FAILED
Test: cleanupQueue() → deletes SENT/FAILED older than retention minutes
```

---

## 4. Component Test Plan

### `ManualEditor.tsx`
```
Test: Renders upload prompt when no image
Test: Renders canvas when image provided
Test: File upload → sets backgroundImage in store
Test: Click on canvas → adds point to polygonPoints
Test: First point click (close polygon) → sets isDrawing=false
Test: "Resume Drawing" button → sets isDrawing=true
```

### `Controls.tsx`
```
Test: Renders tile list from catalog
Test: Search filter → filters visible tiles
Test: Category filter → filters by catalog
Test: Pagination → shows correct page of tiles
Test: Scale slider → updates tileScale in store
Test: Rotation slider → updates tileRotation in store
Test: Reset button → calls resetState()
```

### `ContactForm.tsx`
```
Test: Submit with valid data → calls POST /api/contact
Test: Submit with missing name → shows validation error
Test: Submit with missing mobile → shows validation error
Test: Successful submission → shows success message
Test: API failure → shows error message
```

---

## 5. E2E Test Plan (Playwright)

### Critical User Flows

```
Flow 1: Tile Visualizer (Happy Path)
- Navigate to /visualizer
- Upload a room photo
- Draw a polygon on the floor area
- Select a tile from the catalog
- Adjust scale to 1.5x
- Verify tile renders in polygon
- Download visualization

Flow 2: Product Enquiry
- Navigate to /catalog
- Click on a tile product
- Click "Enquire Now"
- Fill in name, mobile, address
- Submit form
- Verify success message shown

Flow 3: Home Contact Form
- Navigate to /
- Scroll to contact form
- Fill all fields
- Submit
- Verify success message

Flow 4: Catalog Browse & Filter
- Navigate to /catalog
- Search for "marble"
- Verify results filtered correctly
- Click on a result
- Verify product page opens
```

---

## 6. AI Validation Tests (Phase 4)

### Segmentation Quality Tests
```
Test: SAM on bathroom floor photo → mask covers floor area (IoU > 0.85)
Test: SAM on kitchen floor photo → mask excludes furniture (false positive rate < 10%)
Test: SAM timeout → fallback to manual mode triggered correctly
Test: SAM on blurry image → graceful failure, no crash
```

### Depth Estimation Tests
```
Test: Depth map on hallway photo → depth values monotonically increase to horizon
Test: Perspective tile rendering → tiles smaller at depth > 5m from camera
Test: Flat floor tile mapping → no distortion on truly flat floor photo
```

---

## 7. Python Pipeline Tests (pytest)

### `extractor/`
```
Test: pdf_reader extracts correct number of pages
Test: page_classifier identifies tile pages vs. decorative pages
Test: ocr_engine extracts design_id from sample image
Test: mapCatalogTile normalizes size format (600 x 600 → 600x600mm)
Test: json_builder outputs valid JSON schema
Test: auto_audit flags tiles with missing fields
```

---

## 8. Performance Tests

```
Benchmark: getAllTiles() load time < 10ms
Benchmark: Tile texture load (first) < 100ms
Benchmark: Tile texture switch < 50ms (cached)
Benchmark: Polygon with 10 points → canvas render < 16ms (60fps)
Benchmark: Full page load (Lighthouse) > 85 score
Benchmark: API /api/enquiry response time < 500ms (excluding OpenWA)
```

---

## 9. Test Environment Setup (Planned)

```bash
# Install test dependencies
npm install --save-dev vitest @testing-library/react @testing-library/user-event jsdom playwright

# Add to package.json scripts
"test": "vitest",
"test:ui": "vitest --ui",
"test:e2e": "playwright test",
"test:coverage": "vitest --coverage"
```

### Test Configuration (vitest.config.ts)
```typescript
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
  },
});
```

---

## 10. Coverage Targets (Phase 2)

| Module | Target Coverage |
|--------|---------------|
| `src/lib/utils/` | 95% |
| `src/config.ts` | 90% |
| `src/services/` | 85% |
| `src/lib/store/` | 80% |
| `src/app/api/` (integration) | 85% |
| `src/components/` | 70% |
| Python `extractor/` | 75% |

---

## 11. Test Data

### Mock Tile (for tests)
```typescript
export const mockTile = {
  id: 'TEST-001',
  name: 'Test White Marble',
  slug: 'test-white-marble',
  texturePath: '/test/marble.jpg',
  finish: 'Polished',
  size: '600x600mm',
  catalog: 'Test Catalog',
  color: 'White',
  application: 'Both' as const,
};
```

### Mock Enquiry Request
```json
{
  "tile": {
    "id": "TEST-001",
    "name": "Test White Marble",
    "size": "600x600mm",
    "finish": "Polished",
    "catalog": "Test Catalog"
  },
  "contact": {
    "name": "Test User",
    "mobile": "9999999999",
    "address": "Test Address, Bhusawal",
    "details": "Testing enquiry"
  },
  "productLink": "https://www.srmarbles.in/catalog/test-white-marble"
}
```
