# 02_DATABASE.md — Database Development Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Supabase PostgreSQL, Schema, Migrations, RLS  
> Last Updated: 2026-07-03

---

## Objective

Define the authoritative database schema, migration strategy, Row Level Security policies, optimization rules, and acceptance criteria for all database development. This file governs every schema change from Phase 1 through Phase 5.

---

## Database Platform

| Field | Value |
|-------|-------|
| Provider | Supabase (hosted PostgreSQL) |
| Version | PostgreSQL 15+ |
| Client | `@supabase/supabase-js` v2 |
| Connection | URL + key pairs from `Config.supabase` |
| Schema Version | 1.0 (Phase 1) |

---

## Migration Strategy

### Rules
1. Every schema change MUST be implemented as an explicit SQL migration
2. Migration files are named: `YYYYMMDD_HHMMSS_description.sql`
3. All migrations stored in `supabase/migrations/` directory
4. Never modify the database schema manually through the Supabase UI (for tracked changes)
5. Every migration must be reversible — include a `-- ROLLBACK:` comment
6. Migration must be tested on a development Supabase project before production
7. Update `brain/DATABASE.md` after every migration

### Migration Template
```sql
-- Migration: 20260703_120000_create_message_queue.sql
-- Description: Creates the WhatsApp message queue table
-- Phase: 1
-- Author: AI Architect
-- Date: 2026-07-03

-- FORWARD MIGRATION
CREATE TABLE IF NOT EXISTS message_queue (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  -- ... columns
);

-- ROLLBACK:
-- DROP TABLE IF EXISTS message_queue;
```

---

## Current Schema (Phase 1)

### Table: `message_queue`

```sql
CREATE TABLE message_queue (
  id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  recipient     TEXT        NOT NULL,
  message       TEXT        NOT NULL,
  session_id    TEXT        NOT NULL DEFAULT 'default',
  status        TEXT        NOT NULL DEFAULT 'PENDING',
  retry_count   INTEGER     NOT NULL DEFAULT 0,
  error_message TEXT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at  TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_message_queue_status ON message_queue (status);
CREATE INDEX idx_message_queue_created_at ON message_queue (created_at ASC);

-- Status constraint
ALTER TABLE message_queue 
ADD CONSTRAINT chk_status 
CHECK (status IN ('PENDING', 'PROCESSING', 'SENT', 'RETRYING', 'FAILED'));
```

**RLS**: Disabled (accessed via service role key server-side only)

---

## Phase 3 Schema Additions

### Table: `tiles`

```sql
CREATE TABLE tiles (
  id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  design_id       TEXT        NOT NULL UNIQUE,
  name            TEXT        NOT NULL,
  slug            TEXT        NOT NULL UNIQUE,
  catalog         TEXT        NOT NULL,
  finish          TEXT        NOT NULL DEFAULT 'Unknown',
  size            TEXT        NOT NULL DEFAULT 'Unknown',
  color           TEXT        NOT NULL DEFAULT 'Unknown',
  application     TEXT        NOT NULL DEFAULT 'Both',
  texture_path    TEXT        NOT NULL,
  thumbnail_path  TEXT,
  is_active       BOOLEAN     NOT NULL DEFAULT true,
  sort_order      INTEGER     NOT NULL DEFAULT 0,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for catalog browsing
CREATE INDEX idx_tiles_catalog ON tiles (catalog);
CREATE INDEX idx_tiles_finish ON tiles (finish);
CREATE INDEX idx_tiles_application ON tiles (application);
CREATE INDEX idx_tiles_is_active ON tiles (is_active);
CREATE INDEX idx_tiles_slug ON tiles (slug);

-- Full-text search
CREATE INDEX idx_tiles_name_fts ON tiles USING gin(to_tsvector('english', name));

-- Constraints
ALTER TABLE tiles ADD CONSTRAINT chk_application 
CHECK (application IN ('Wall', 'Ground', 'Both'));

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_tiles_updated_at
BEFORE UPDATE ON tiles
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- RLS
ALTER TABLE tiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public read active tiles"
ON tiles FOR SELECT
USING (is_active = true);

-- ROLLBACK:
-- DROP TRIGGER IF EXISTS update_tiles_updated_at ON tiles;
-- DROP FUNCTION IF EXISTS update_updated_at_column();
-- DROP TABLE IF EXISTS tiles;
```

### Table: `enquiries`

```sql
CREATE TABLE enquiries (
  id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  tile_id           TEXT        NOT NULL,
  tile_name         TEXT        NOT NULL,
  tile_size         TEXT,
  tile_finish       TEXT,
  tile_catalog      TEXT,
  customer_name     TEXT        NOT NULL,
  customer_mobile   TEXT        NOT NULL,
  customer_address  TEXT        NOT NULL,
  additional_details TEXT,
  product_link      TEXT,
  whatsapp_status   TEXT        NOT NULL DEFAULT 'PENDING',
  ip_address        TEXT,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for CRM queries
CREATE INDEX idx_enquiries_tile_id ON enquiries (tile_id);
CREATE INDEX idx_enquiries_created_at ON enquiries (created_at DESC);
CREATE INDEX idx_enquiries_whatsapp_status ON enquiries (whatsapp_status);

-- RLS: server-side only (service role)
-- No public access allowed

-- ROLLBACK:
-- DROP TABLE IF EXISTS enquiries;
```

### Table: `analytics_events`

```sql
CREATE TABLE analytics_events (
  id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type  TEXT        NOT NULL,
  tile_id     TEXT,
  session_id  TEXT        NOT NULL,
  metadata    JSONB,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for analytics queries
CREATE INDEX idx_analytics_event_type ON analytics_events (event_type);
CREATE INDEX idx_analytics_tile_id ON analytics_events (tile_id);
CREATE INDEX idx_analytics_created_at ON analytics_events (created_at DESC);
CREATE INDEX idx_analytics_session_id ON analytics_events (session_id);

-- Constraint
ALTER TABLE analytics_events ADD CONSTRAINT chk_event_type
CHECK (event_type IN ('VIEW', 'VISUALIZE', 'SHARE', 'ENQUIRY'));

-- RLS: insert from anon (client events), read from service role
ALTER TABLE analytics_events ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Anon can insert events"
ON analytics_events FOR INSERT
TO anon
WITH CHECK (true);

-- ROLLBACK:
-- DROP TABLE IF EXISTS analytics_events;
```

---

## Phase 4 Schema Additions

### Table: `visualization_sessions`

```sql
CREATE TABLE visualization_sessions (
  id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id      TEXT        NOT NULL,
  image_hash      TEXT        NOT NULL,
  depth_map_path  TEXT,
  masks_json      JSONB,
  tile_id         TEXT,
  polygon_points  JSONB,
  tile_scale      FLOAT       NOT NULL DEFAULT 1.0,
  tile_rotation   FLOAT       NOT NULL DEFAULT 0.0,
  grout_size      INTEGER     NOT NULL DEFAULT 4,
  grout_color     TEXT        NOT NULL DEFAULT '#dddddd',
  output_path     TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at      TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '7 days')
);

-- Index for cleanup job
CREATE INDEX idx_viz_expires_at ON visualization_sessions (expires_at);
-- Index for session lookup
CREATE INDEX idx_viz_session_id ON visualization_sessions (session_id);
-- Index for deduplication (avoid re-running AI on same image)
CREATE INDEX idx_viz_image_hash ON visualization_sessions (image_hash);

-- Auto-cleanup (Supabase pg_cron or edge function)
-- DELETE FROM visualization_sessions WHERE expires_at < now();
```

---

## Data Seeding Strategy

### Seed: `tiles` table from `catalog.json`

```typescript
// scripts/seed-tiles.ts
import { createClient } from '@supabase/supabase-js';
import catalogData from '../public/extracted/catalog.json';
import { mapCatalogTile } from '../src/lib/utils/tileUtils';

const supabase = createClient(
  process.env.SUPABASE_URL!,
  process.env.SUPABASE_SERVICE_ROLE_KEY!
);

async function seedTiles() {
  const tiles = catalogData.tiles.map(raw => {
    const tile = mapCatalogTile(raw);
    return {
      design_id: tile.id,
      name: tile.name,
      slug: tile.slug,
      catalog: tile.catalog,
      finish: tile.finish,
      size: tile.size,
      color: tile.color || 'Unknown',
      application: tile.application || 'Both',
      texture_path: tile.texturePath,
      is_active: true,
    };
  });

  const { error } = await supabase
    .from('tiles')
    .upsert(tiles, { onConflict: 'design_id' });

  if (error) throw error;
  console.log(`Seeded ${tiles.length} tiles`);
}

seedTiles().catch(console.error);
```

---

## Optimization Notes

### Query Patterns and Indexes

| Query | Index Used | Notes |
|-------|-----------|-------|
| Browse by catalog | `idx_tiles_catalog` | Most common filter |
| Search by name | `idx_tiles_name_fts` | Full-text search |
| Browse by application | `idx_tiles_application` | Floor vs wall filter |
| Recent enquiries | `idx_enquiries_created_at` | CRM dashboard |
| Queue polling | `idx_message_queue_status` | Worker query |
| AI cache lookup | `idx_viz_image_hash` | Avoid redundant processing |

### Connection Management
- Use `@supabase/supabase-js` singleton pattern (avoid creating new client per request)
- For server-side: use service role key client (read+write)
- For client-side: use anon key client (RLS-protected)
- Auth session: `persistSession: false` for server-side clients

```typescript
// Singleton server-side client
let supabaseServer: ReturnType<typeof createClient> | null = null;

function getServerClient() {
  if (!supabaseServer) {
    supabaseServer = createClient(
      Config.supabase.url,
      Config.supabase.serviceRoleKey,
      { auth: { persistSession: false } }
    );
  }
  return supabaseServer;
}
```

---

## Expected Behaviour

### Tile Catalog Query
1. Client sends `GET /api/tiles?catalog=ABC&application=Ground&page=1`
2. API validates query params with Zod
3. Supabase query with `.eq()` filters and `.range()` pagination
4. Response includes tiles array, total count, page, totalPages
5. Response cached with `Cache-Control: public, max-age=300`

### Enquiry Logging
1. Enquiry form submitted
2. `/api/enquiry` processes WhatsApp delivery
3. **After** WhatsApp attempt: insert to `enquiries` table
4. Record WhatsApp delivery status (SENT/QUEUED/FAILED)
5. Record never blocks WhatsApp delivery (non-blocking insert)

---

## Success Criteria

- [ ] `message_queue` table operational with correct schema
- [ ] Queue status constraint enforced by database
- [ ] `tiles` table seeded from `catalog.json` (Phase 3)
- [ ] `tiles` RLS allows public SELECT on active tiles
- [ ] `tiles` RLS blocks INSERT/UPDATE/DELETE from anon
- [ ] `enquiries` table logs all form submissions (Phase 3)
- [ ] `analytics_events` accepts anon inserts (Phase 3)
- [ ] Full-text search on tile names returns correct results
- [ ] Pagination returns correct page of results
- [ ] Seed script is idempotent (can re-run without duplicates)
- [ ] All migrations are reversible
- [ ] Connection pooling not exhausted under normal load

---

## Failure Conditions

- ❌ Schema change made directly in Supabase UI without migration file
- ❌ Service role key used in client-side code
- ❌ Anon key has access to `enquiries` table
- ❌ `tiles` table has RLS disabled
- ❌ Migration breaks existing data
- ❌ Duplicate design_id records in `tiles` table
- ❌ Queue message processed more than once

---

## Performance Targets

| Query | Target Time |
|-------|------------|
| Tile catalog page (24 tiles) | < 100ms |
| Full-text tile search | < 200ms |
| Enquiry INSERT | < 50ms |
| Queue batch SELECT (10 rows) | < 30ms |
| Queue UPDATE (status change) | < 20ms |

---

## Known Risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Supabase free tier row limits | Data loss | Monitor row counts; upgrade plan |
| Service role key exposure | Full DB access | Never in client code; only server |
| Migration failure in production | Data corruption | Test on dev project first; have rollback ready |
| N+1 queries in catalog | Slow catalog | Use `.select('*')` with proper limits |

---

## Test Cases

```sql
-- Test: Tile INSERT and SELECT
INSERT INTO tiles (design_id, name, slug, catalog, texture_path)
VALUES ('TEST-001', 'Test Tile', 'test-tile', 'Test', '/test/tile.jpg');

SELECT * FROM tiles WHERE design_id = 'TEST-001';
-- Expected: 1 row returned

-- Test: Status constraint
INSERT INTO message_queue (recipient, message, status)
VALUES ('91999@c.us', 'Test', 'INVALID_STATUS');
-- Expected: ERROR (constraint violation)

-- Test: Slug uniqueness
INSERT INTO tiles (design_id, name, slug, catalog, texture_path)
VALUES ('TEST-002', 'Same Slug', 'test-tile', 'Test', '/test/tile.jpg');
-- Expected: ERROR (unique constraint violation)
```

---

## Completion Checklist

- [ ] `message_queue` migration written and applied
- [ ] `tiles` migration written (Phase 3)
- [ ] `enquiries` migration written (Phase 3)
- [ ] `analytics_events` migration written (Phase 3)
- [ ] `visualization_sessions` migration written (Phase 4)
- [ ] All tables have appropriate RLS policies
- [ ] Seed script written and tested
- [ ] Singleton client pattern implemented in all services
- [ ] brain/DATABASE.md updated after each schema change
- [ ] STATE.json schema version incremented after each migration

---

## Future Improvements

- Database backups automated via Supabase
- Point-in-time recovery enabled
- Read replicas for analytics queries
- Separate analytics database (to not impact catalog performance)
- Materialized views for dashboard aggregate queries
- pg_cron for automated cleanup jobs
