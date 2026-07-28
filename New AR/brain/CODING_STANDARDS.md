# CODING_STANDARDS.md — Mandatory Development Standards
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03  
> **⚠️ All future development MUST follow these standards.**

---

## 1. Language & Framework

- **TypeScript**: All `.ts` and `.tsx` files. No plain `.js` files in `src/`.
- **React 18**: Functional components only. No class components.
- **Next.js 14 App Router**: Follow App Router conventions strictly.
- **"use client"**: Required for any component using React hooks, events, or browser APIs.
- **No `any` type**: Avoid TypeScript `any`. Use `unknown` + type narrowing when type is uncertain.

---

## 2. File & Folder Naming

| Convention | Rule | Example |
|-----------|------|---------|
| Components | PascalCase `.tsx` | `ManualEditor.tsx` |
| Hooks | camelCase, `use` prefix | `useVisualizerStore.ts` |
| Utilities | camelCase | `tileUtils.ts` |
| API routes | `route.ts` in folder | `app/api/enquiry/route.ts` |
| Config | camelCase | `config.ts` |
| Brain docs | UPPERCASE | `ARCHITECTURE.md` |
| Data files | camelCase | `tiles.json` |

---

## 3. Folder Structure Conventions

```
src/
├── app/                    ← Next.js pages and API routes ONLY
│   ├── api/[route]/       ← Each API in its own subfolder
│   └── [page]/            ← Each page in its own subfolder
├── components/
│   ├── layout/            ← Header, Footer, page wrappers
│   ├── shared/            ← Reusable components used across pages
│   ├── catalog/           ← Catalog-specific components
│   └── visualizer/
│       ├── 2d/            ← 2D canvas components
│       └── shared/        ← Shared visualizer components
├── lib/
│   ├── data/              ← Static JSON data files
│   ├── hooks/             ← Custom React hooks
│   ├── store/             ← Zustand stores
│   ├── types/             ← Shared TypeScript interfaces
│   └── utils/             ← Pure utility functions
├── services/              ← External service clients (Supabase, OpenWA)
├── workers/               ← Background worker scripts
└── config.ts              ← Centralized configuration object
```

**Rule**: Do NOT create new top-level folders without documenting in this file and in [MODULES.md](./MODULES.md).

---

## 4. Component Standards

### Component Template
```typescript
"use client"; // Only if needed

import React from 'react';
// Named imports only (no default imports from shared components)

interface ComponentNameProps {
  propOne: string;
  propTwo?: number; // Optional props use ?
}

export const ComponentName = ({ propOne, propTwo = 0 }: ComponentNameProps) => {
  // State declarations first
  // Effect hooks after state
  // Derived values / memos after effects
  // Event handlers before return
  
  return (
    <div>
      {/* JSX */}
    </div>
  );
};
```

### Rules
- Export components as **named exports** (not default exports) from component files
- Page files (`page.tsx`) use **default exports** (Next.js requirement)
- Props interfaces must be defined — no inline type objects in function signatures
- One component per file (exceptions: very closely related small sub-components)

---

## 5. State Management (Zustand)

### Store Template
```typescript
import { create } from 'zustand';

interface MyStoreState {
  // All state fields typed
  value: string;
  // All actions typed
  setValue: (v: string) => void;
}

export const useMyStore = create<MyStoreState>((set) => ({
  value: '',
  setValue: (v) => set({ value: v }),
}));
```

### Rules
- One store per domain (visualizer, product, analytics, project)
- Store names use `use` prefix and `Store` suffix: `useVisualizerStore`
- State read via hook inside components: `const { value } = useMyStore()`
- State write from event handlers: `useMyStore.getState().setValue(x)` (outside React)
- Persisted stores use `zustand/middleware persist`
- Never put API calls directly in stores — use services or API routes

---

## 6. API Route Standards

### Route Template
```typescript
import { NextResponse } from 'next/server';

export async function POST(request: Request) {
  try {
    const body = await request.json();
    
    // 1. Validate input
    if (!body.requiredField) {
      return NextResponse.json({ error: 'requiredField is required' }, { status: 400 });
    }
    
    // 2. Business logic
    
    // 3. Return success
    return NextResponse.json({ success: true });
  } catch (error) {
    console.error('[RouteHandler] Error:', error);
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 });
  }
}
```

### Rules
- Always wrap in try/catch
- Always return typed `NextResponse.json()`
- Log errors with `[ModuleName]` prefix in console
- Validate required inputs before business logic
- Never expose internal error details to client
- Use env vars via `Config` object (never `process.env` directly in routes)

---

## 7. Error Handling

- **API errors**: Always return `{ error: string }` with appropriate HTTP status
- **Client errors**: Use console.error with `[ComponentName]` prefix
- **Config errors**: Fail gracefully — log warning, disable feature, continue
- **Network errors**: Retry where appropriate (queue system handles this)
- **Unknown errors**: Catch `unknown`, narrow with `instanceof Error`

```typescript
// Correct error narrowing
} catch (error: unknown) {
  const msg = error instanceof Error ? error.message : String(error);
  console.error('[Module] Error:', msg);
}
```

---

## 8. Logging Standards

| Level | When to Use | Format |
|-------|------------|--------|
| `console.log` | Normal operational info | `[Module] Message: detail` |
| `console.warn` | Non-fatal issues | `[Module] Warning: detail` |
| `console.error` | Errors that affect functionality | `[Module] Error: detail` |

- Always prefix with `[ModuleName]` in square brackets
- Never log API keys, phone numbers, or personal data
- Queue processor uses `[QueueProcessor]` prefix consistently

---

## 9. CSS & Styling

- **Tailwind CSS** for all styling
- Use design tokens (custom colors, shadows) from `tailwind.config.ts` — not raw hex values
- Avoid inline `style={{}}` props except for dynamic values that can't be expressed with Tailwind
- Responsive design: mobile-first using Tailwind breakpoints (`md:`, `lg:`)
- Animations: prefer Framer Motion for UI animations; Tailwind `transition-` for micro-interactions

**Correct**:
```jsx
<div className="text-brand-red bg-surface-light shadow-premium rounded-card">
```

**Wrong**:
```jsx
<div style={{ color: '#EF4444', backgroundColor: '#F3F4F6' }}>
```

---

## 10. Performance Standards

- Lazy load heavy components with `next/dynamic` and `{ ssr: false }` (especially Konva)
- Use `useEffect` for side effects, not render-time side effects
- Memoize expensive computations with `useMemo`
- Avoid re-rendering heavy components on every keystroke — debounce search inputs
- Image src changes cause `useImage()` to re-fetch — cache URLs when possible

---

## 11. Testing Standards

- No tests currently exist (Phase 1 bootstrap). Tests must be added in Phase 2.
- All utility functions must have unit tests
- API routes must have integration tests
- Components with complex logic must have component tests (React Testing Library)

See [TESTING.md](./TESTING.md) for the full testing plan.

---

## 12. Git & Version Control

- Branch naming: `feature/[description]`, `fix/[description]`, `phase-[N]/[feature]`
- Commit messages: `[Type]: Short description` (Type = feat, fix, refactor, docs, test, chore)
- Never commit `.env.local`, `node_modules/`, `.next/`, `.venv/`
- Update [CHANGELOG.md](./CHANGELOG.md) with every significant commit
- Update [PROGRESS.md](./PROGRESS.md) when completing a task

---

## 13. Documentation Standards

- Every public function must have a JSDoc comment explaining purpose, params, and return
- Every Zustand store must document its state shape and all actions
- Every API route must be documented in [API.md](./API.md)
- Every new file must be added to [FILE_INDEX.md](./FILE_INDEX.md)
- Every architectural decision must be logged in [DECISIONS.md](./DECISIONS.md)
