# 08_TESTING.md — Testing Playbook & Test Templates
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: All Testing — Unit, Integration, Component, E2E, AI, Regression  
> Last Updated: 2026-07-03

---

## Objective

Define the executable testing playbook, test file templates, test execution commands, coverage requirements, and CI configuration for this project. This is the operational counterpart to `brain/TESTING.md` (which defines the strategy). This file tells you **how to actually write and run the tests**.

---

## Testing Infrastructure Setup (Phase 2)

```bash
# Install all testing dependencies
npm install --save-dev \
  vitest \
  @vitest/coverage-v8 \
  @testing-library/react \
  @testing-library/user-event \
  @testing-library/jest-dom \
  jsdom \
  playwright \
  @playwright/test \
  msw \
  zod  # Also needed in main code

# Initialize Playwright browsers
npx playwright install chromium firefox
```

### vitest.config.ts
```typescript
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'lcov', 'html'],
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 75,
      },
      include: ['src/**/*.ts', 'src/**/*.tsx'],
      exclude: ['src/test/**', 'src/**/*.d.ts', 'src/app/layout.tsx'],
    },
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
});
```

### src/test/setup.ts
```typescript
import '@testing-library/jest-dom';
import { vi } from 'vitest';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => '/',
  useSearchParams: () => new URLSearchParams(),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: React.ImgHTMLAttributes<HTMLImageElement>) => 
    React.createElement('img', props),
}));

// Reset mocks between tests
afterEach(() => {
  vi.clearAllMocks();
});
```

### playwright.config.ts
```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 30000,
  retries: process.env.CI ? 2 : 0,
  use: {
    baseURL: 'http://localhost:3000',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'mobile-chrome', use: { ...devices['Pixel 5'] } },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: true,
  },
});
```

### package.json scripts
```json
{
  "scripts": {
    "test": "vitest",
    "test:run": "vitest run",
    "test:coverage": "vitest run --coverage",
    "test:ui": "vitest --ui",
    "test:e2e": "playwright test",
    "test:e2e:ui": "playwright test --ui",
    "test:integration": "vitest run --reporter=verbose src/**/*.integration.test.ts",
    "test:all": "npm run test:run && npm run test:e2e"
  }
}
```

---

## Test File Templates

### Unit Test Template
```typescript
// src/lib/utils/__tests__/tileUtils.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { mapCatalogTile, getAllTiles, getTileBySlug } from '../tileUtils';

const mockRawTile = {
  design_id: 'TEST-001',
  name: 'Test White Marble',
  texture: 'test-white-marble.jpg',
  finish: 'Polished',
  size: '600x600mm',
  catalog: 'Test Catalog',
  confidence: 0.95,
};

describe('tileUtils', () => {
  describe('mapCatalogTile()', () => {
    it('maps a valid raw tile to Tile interface', () => {
      const tile = mapCatalogTile(mockRawTile);
      
      expect(tile.id).toBe('TEST-001');
      expect(tile.name).toBe('Test White Marble');
      expect(tile.finish).toBe('Polished');
      expect(tile.size).toBe('600x600mm');
      expect(tile.catalog).toBe('Test Catalog');
      expect(tile.texturePath).toContain('test-white-marble.jpg');
      expect(tile.slug).toBe('test-white-marble');
    });

    it('generates slug from name (lowercase, hyphens)', () => {
      const tile = mapCatalogTile({ ...mockRawTile, name: 'Beige Floor 600 Large' });
      expect(tile.slug).toBe('beige-floor-600-large');
    });

    it('falls back to design_id when name is "Unknown"', () => {
      const tile = mapCatalogTile({ ...mockRawTile, name: 'Unknown' });
      expect(tile.name).not.toBe('Unknown');
      expect(tile.name.length).toBeGreaterThan(0);
    });

    it('falls back to design_id when name is missing', () => {
      const { name, ...noName } = mockRawTile;
      const tile = mapCatalogTile(noName);
      expect(tile.name.length).toBeGreaterThan(0);
    });

    it('handles missing optional fields gracefully', () => {
      const tile = mapCatalogTile({ design_id: 'X-001', texture: 'x.jpg', size: '600x600mm', catalog: 'Test' });
      expect(tile.finish).toBe('Unknown');
      expect(tile.name.length).toBeGreaterThan(0);
    });
  });

  describe('getTileBySlug()', () => {
    it('finds tile by exact slug', () => {
      // ... requires mocking getAllTiles
    });
    
    it('returns undefined for non-existent slug', () => {
      // ...
    });
  });
});
```

### API Integration Test Template
```typescript
// src/app/api/enquiry/__tests__/route.integration.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { POST } from '../route';
import { NextRequest } from 'next/server';

// Mock external services
vi.mock('@/services/QueueService', () => ({
  QueueService: {
    enqueue: vi.fn().mockResolvedValue(true),
  },
}));

vi.mock('@/config', () => ({
  Config: {
    openwa: {
      apiUrl: 'http://mock-openwa:2785',
      apiKey: 'test-key',
      sessionId: 'default',
    },
    whatsappNumbers: ['919999999999@c.us'],
    features: { queue: true },
  },
}));

const validEnquiryBody = {
  tile: {
    id: 'TEST-001',
    name: 'Test Marble',
    size: '600x600mm',
    finish: 'Polished',
    catalog: 'Test',
  },
  contact: {
    name: 'Test User',
    mobile: '9999999999',
    address: '123 Test Street, Bhusawal',
    details: 'Test enquiry',
  },
  productLink: 'https://www.srmarbles.in/catalog/test-marble',
};

function makeRequest(body: unknown): NextRequest {
  return new NextRequest('http://localhost/api/enquiry', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
}

describe('POST /api/enquiry', () => {
  it('returns 200 for valid enquiry', async () => {
    const res = await POST(makeRequest(validEnquiryBody));
    expect(res.status).toBe(200);
    const json = await res.json();
    expect(json.success).toBe(true);
  });

  it('returns 400 for missing contact.name', async () => {
    const body = { ...validEnquiryBody, contact: { ...validEnquiryBody.contact, name: '' } };
    const res = await POST(makeRequest(body));
    expect(res.status).toBe(400);
    const json = await res.json();
    expect(json.error).toBeDefined();
  });

  it('returns 400 for invalid mobile number', async () => {
    const body = { ...validEnquiryBody, contact: { ...validEnquiryBody.contact, mobile: '12345' } };
    const res = await POST(makeRequest(body));
    expect(res.status).toBe(400);
  });

  it('falls back to direct when queue fails', async () => {
    const { QueueService } = await import('@/services/QueueService');
    vi.mocked(QueueService.enqueue).mockResolvedValueOnce(false);
    
    // Mock fetch for OpenWA fallback
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ result: { status: 'SENT' } }),
    } as Response);
    
    const res = await POST(makeRequest(validEnquiryBody));
    expect(res.status).toBe(200);
    const json = await res.json();
    expect(json.method).toBe('direct');
  });

  it('returns 500 when all channels fail', async () => {
    const { QueueService } = await import('@/services/QueueService');
    vi.mocked(QueueService.enqueue).mockResolvedValueOnce(false);
    global.fetch = vi.fn().mockRejectedValue(new Error('Network error'));
    
    const res = await POST(makeRequest(validEnquiryBody));
    expect(res.status).toBe(500);
  });
});
```

### Component Test Template
```typescript
// src/components/visualizer/shared/__tests__/Controls.test.tsx
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Controls } from '../Controls';
import { useVisualizerStore } from '@/lib/store/useVisualizerStore';

// Mock the store
vi.mock('@/lib/store/useVisualizerStore', () => ({
  useVisualizerStore: vi.fn(),
}));

// Mock tile data
vi.mock('@/lib/utils/tileUtils', () => ({
  getAllTiles: () => [
    { id: '001', name: 'White Marble', slug: 'white-marble', size: '600x600mm', finish: 'Polished', catalog: 'Test', application: 'Both', texturePath: '/test.jpg' },
    { id: '002', name: 'Black Granite', slug: 'black-granite', size: '600x600mm', finish: 'Matte', catalog: 'Test', application: 'Ground', texturePath: '/test2.jpg' },
  ],
}));

describe('Controls', () => {
  const mockStore = {
    selectedTile: null,
    tileScale: 1.0,
    tileRotation: 0,
    groutSize: 4,
    groutColor: '#dddddd',
    setSelectedTile: vi.fn(),
    setTileScale: vi.fn(),
    setTileRotation: vi.fn(),
    setGroutSize: vi.fn(),
    setGroutColor: vi.fn(),
    resetState: vi.fn(),
  };

  beforeEach(() => {
    vi.mocked(useVisualizerStore).mockReturnValue(mockStore as any);
  });

  it('renders tile list', () => {
    render(<Controls />);
    expect(screen.getByText('White Marble')).toBeTruthy();
    expect(screen.getByText('Black Granite')).toBeTruthy();
  });

  it('filters tiles by search query', async () => {
    const user = userEvent.setup();
    render(<Controls />);
    
    await user.type(screen.getByRole('searchbox'), 'marble');
    
    expect(screen.getByText('White Marble')).toBeTruthy();
    expect(screen.queryByText('Black Granite')).toBeNull();
  });

  it('selects a tile on click', async () => {
    const user = userEvent.setup();
    render(<Controls />);
    
    await user.click(screen.getByText('White Marble'));
    
    expect(mockStore.setSelectedTile).toHaveBeenCalledWith(
      expect.objectContaining({ id: '001' })
    );
  });

  it('calls resetState on reset button click', async () => {
    const user = userEvent.setup();
    render(<Controls />);
    
    await user.click(screen.getByRole('button', { name: /reset/i }));
    
    expect(mockStore.resetState).toHaveBeenCalledOnce();
  });
});
```

### E2E Test Template
```typescript
// e2e/visualizer.spec.ts
import { test, expect } from '@playwright/test';
import path from 'path';

const TEST_IMAGE = path.resolve(__dirname, '../dummy images/living_room_01.jpg');

test.describe('Tile Visualizer', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/visualizer');
  });

  test('shows upload prompt initially', async ({ page }) => {
    await expect(page.getByText(/upload|choose.*room|drag.*drop/i)).toBeVisible();
  });

  test('uploads a room image and shows canvas', async ({ page }) => {
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(TEST_IMAGE);
    
    // Canvas should appear
    await expect(page.locator('canvas')).toBeVisible({ timeout: 5000 });
  });

  test('draws a polygon by clicking', async ({ page }) => {
    // Upload image first
    await page.locator('input[type="file"]').setInputFiles(TEST_IMAGE);
    await expect(page.locator('canvas')).toBeVisible();
    
    // Enable drawing mode
    await page.getByRole('button', { name: /draw|start drawing/i }).click();
    
    // Click 4 points to form a quadrilateral
    const canvas = page.locator('canvas');
    const box = await canvas.boundingBox();
    if (!box) throw new Error('Canvas not found');
    
    await canvas.click({ position: { x: box.width * 0.2, y: box.height * 0.6 } });
    await canvas.click({ position: { x: box.width * 0.8, y: box.height * 0.6 } });
    await canvas.click({ position: { x: box.width * 0.8, y: box.height * 0.9 } });
    await canvas.click({ position: { x: box.width * 0.2, y: box.height * 0.9 } });
    
    // Close polygon (click first point area)
    await canvas.click({ position: { x: box.width * 0.2, y: box.height * 0.6 } });
    
    // Polygon should be visible
    // (verify via pixel color or accessibility data)
  });

  test('selects a tile from the catalog', async ({ page }) => {
    await page.locator('input[type="file"]').setInputFiles(TEST_IMAGE);
    await expect(page.locator('canvas')).toBeVisible();
    
    // Click first tile in selector
    const tiles = page.locator('[data-testid="tile-card"]');
    await expect(tiles.first()).toBeVisible();
    await tiles.first().click();
    
    // Selected state should be indicated
    await expect(tiles.first()).toHaveClass(/selected|active/);
  });

  test('scale slider changes tile size', async ({ page }) => {
    // ... 
  });

  test('has no accessibility violations', async ({ page }) => {
    const { injectAxe, checkA11y } = await import('axe-playwright');
    await injectAxe(page);
    await checkA11y(page);
  });
});
```

---

## Test Execution Commands

```bash
# Run all unit tests (watch mode)
npm test

# Run all tests once (for CI)
npm run test:run

# Run with coverage report
npm run test:coverage

# Run specific test file
npx vitest run src/lib/utils/__tests__/tileUtils.test.ts

# Run API integration tests
npm run test:integration

# Run E2E tests
npm run test:e2e

# Run E2E in interactive mode
npm run test:e2e:ui

# Run Python extractor tests
cd extractor && python -m pytest test.py -v

# Run all tests (unit + E2E)
npm run test:all
```

---

## AI Model Validation Tests

```bash
# Run image regression test suite
cd ai/tests
python validate_all_images.py --input "../../dummy images/" --output "../../dummy images/outputs/"

# Compare with previous build
python compare_regressions.py \
  --current "../../dummy images/outputs/[current-timestamp]/" \
  --previous "../../dummy images/outputs/[previous-timestamp]/" \
  --threshold-iou 0.05 \
  --threshold-ssim 0.03
```

---

## CI Pipeline Configuration (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      
      - name: Install dependencies
        run: npm ci
      
      - name: Type check
        run: npx tsc --noEmit
      
      - name: Lint
        run: npm run lint
      
      - name: Unit tests with coverage
        run: npm run test:coverage
      
      - name: Build
        run: npm run build
        env:
          NEXT_PUBLIC_SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
          NEXT_PUBLIC_SUPABASE_ANON_KEY: ${{ secrets.SUPABASE_ANON_KEY }}
      
      - name: E2E tests
        run: npm run test:e2e
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Coverage Requirements by Phase

| Phase | Unit | Integration | E2E |
|-------|------|-------------|-----|
| Phase 1 (current) | 0% (no tests yet) | 0% | 0% |
| Phase 2 (target) | 80% avg | 85% on API routes | 4 critical flows |
| Phase 3 | 85% avg | 90% | 6 flows |
| Phase 4 | 85% avg | 90% + AI tests | 8 flows |

---

## Success Criteria

- [ ] Test infrastructure installed and configured
- [ ] vitest.config.ts correctly set up with jsdom
- [ ] playwright.config.ts configured for 3 browsers
- [ ] All `src/lib/utils/` functions have unit tests (95% coverage)
- [ ] All `src/app/api/` routes have integration tests (85% coverage)
- [ ] All `src/lib/store/` stores have unit tests (80% coverage)
- [ ] 4 critical E2E user flows covered
- [ ] CI pipeline runs all tests on every PR
- [ ] Coverage report generated and stored
- [ ] AI regression tests run automatically on model changes
- [ ] No test uses `test.skip()` without a logged reason

---

## Failure Conditions

- ❌ Tests pass because mocks hide real bugs
- ❌ Tests deleted to make coverage pass
- ❌ `test.skip()` without comment explaining why
- ❌ E2E tests that never actually verify the result (just navigate)
- ❌ Integration tests that mock the function under test
- ❌ Coverage below thresholds without documented justification
- ❌ AI regression test failures not blocking merge

---

## Performance Targets

| Test Suite | Max Run Time |
|-----------|-------------|
| Unit tests | < 30 seconds |
| Integration tests | < 60 seconds |
| E2E tests (3 browsers) | < 5 minutes |
| AI regression suite | < 10 minutes |
| Total CI pipeline | < 15 minutes |
