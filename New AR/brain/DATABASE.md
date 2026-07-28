# DATABASE.md — Database Schema & Architecture
> **AI Tile Visualization Platform** | Last Updated: 2026-07-03

---

## 1. Database Platform

**Provider**: Supabase (PostgreSQL 15+)  
**Connection**: `@supabase/supabase-js` v2  
**Auth Keys**:
- `NEXT_PUBLIC_SUPABASE_URL` — Public URL (safe for browser)
- `NEXT_PUBLIC_SUPABASE_ANON_KEY` — Anon key (safe for browser, row-level security protected)
- `SUPABASE_SERVICE_ROLE_KEY` — Service role key (server-side ONLY, never expose to client)

---

> **Implementation Contracts**: The final, immutable PostgreSQL schema and migration sequence is stored in [`brain/contracts/DATABASE_CONTRACTS.md`](./contracts/DATABASE_CONTRACTS.md).

## 1. Core Architecture Tables

### Table: `message_queue`

**Purpose**: Persistent queue for WhatsApp messages to ensure delivery even if OpenWA is temporarily unavailable.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `uuid` | PRIMARY KEY, DEFAULT gen_random_uuid() | Unique message identifier |
| `recipient` | `text` | NOT NULL | WhatsApp chat ID (`91xxxxxxxxxx@c.us`) |
| `message` | `text` | NOT NULL | Full message text (formatted WhatsApp message) |
| `session_id` | `text` | NOT NULL, DEFAULT 'default' | OpenWA session identifier |
| `status` | `text` | NOT NULL, DEFAULT 'PENDING' | Current message status |
| `retry_count` | `integer` | NOT NULL, DEFAULT 0 | Number of delivery attempts |
| `error_message` | `text` | NULLABLE | Last error message if failed |
| `created_at` | `timestamptz` | DEFAULT now() | When enquiry was received |
| `completed_at` | `timestamptz` | NULLABLE | When message was sent or permanently failed |

**Status Flow**:
```
PENDING → PROCESSING → SENT
                     ↘ RETRYING → PROCESSING → SENT
                                             ↘ FAILED (after max retries)
```

**Indexes**:
- `idx_message_queue_status` on `(status)` — speeds up batch polling
- `idx_message_queue_created_at` on `(created_at)` — speeds up ordered retrieval

**Relationships**: None (standalone queue table)

**Cleanup Policy**: Rows with status `SENT` or `FAILED` are deleted after `QUEUE_RETENTION_MINUTES` (default: 1440 = 24 hours) by the `cleanupQueue()` function.

---

## 3. Planned Tables (Phase 3+)

### Planned: `tiles`
**Purpose**: Replace static `catalog.json` with a queryable database

| Column | Type | Description |
|--------|------|-------------|
| `id` | `uuid` | Primary key |
| `design_id` | `text` | Original catalog design ID (e.g., `SRM-001`) |
| `name` | `text` | Tile display name |
| `slug` | `text` | URL-safe slug |
| `catalog` | `text` | Catalog/brand name |
| `finish` | `text` | Polished / Matte / Glossy / Textured |
| `size` | `text` | Dimensions string (e.g., `600x600mm`) |
| `color` | `text` | Primary color |
| `application` | `text` | Wall / Ground / Both |
| `texture_path` | `text` | Storage path to texture image |
| `thumbnail_path` | `text` | Storage path to thumbnail |
| `is_active` | `boolean` | Whether to show in catalog |
| `created_at` | `timestamptz` | When added |
| `updated_at` | `timestamptz` | Last update |

### Planned: `enquiries`
**Purpose**: Log all product enquiries for CRM and analytics

| Column | Type | Description |
|--------|------|-------------|
| `id` | `uuid` | Primary key |
| `tile_id` | `text` | Design ID of enquired tile |
| `tile_name` | `text` | Tile name at time of enquiry |
| `customer_name` | `text` | Customer name |
| `customer_mobile` | `text` | Customer phone number |
| `customer_address` | `text` | Customer address |
| `additional_details` | `text` | Any extra message |
| `product_link` | `text` | Link to product page |
| `whatsapp_status` | `text` | SENT / FAILED / QUEUED |
| `created_at` | `timestamptz` | When submitted |

### Planned: `analytics_events`
**Purpose**: Track tile views and visualizations server-side

| Column | Type | Description |
|--------|------|-------------|
| `id` | `uuid` | Primary key |
| `event_type` | `text` | VIEW / VISUALIZE / SHARE / ENQUIRY |
| `tile_id` | `text` | Related tile ID |
| `session_id` | `text` | Browser session identifier |
| `metadata` | `jsonb` | Additional event data |
| `created_at` | `timestamptz` | Event timestamp |

---

## 4. Row Level Security (RLS)

### Current (Phase 1)
- `message_queue` — RLS disabled (service role key used server-side)
- No client-side database access

### Planned (Phase 3+)
```sql
-- tiles table: public read, admin write
CREATE POLICY "Public can read tiles"
ON tiles FOR SELECT USING (is_active = true);

-- enquiries: insert only from authenticated API
CREATE POLICY "Service role can insert enquiries"
ON enquiries FOR INSERT WITH CHECK (true); -- Protected by service role key
```

---

## 5. Migrations Log

| Date | Migration | Description |
|------|-----------|-------------|
| Phase 1 Init | `create_message_queue` | Initial message queue table |

---

## 6. Database Optimization Notes

- **Connection pooling**: Supabase handles connection pooling automatically
- **Message queue polling**: Worker polls every 1000ms (configurable via `QUEUE_INTERVAL_MS`)
- **Batch processing**: Process up to 10 messages per batch (`QUEUE_BATCH_SIZE`)
- **Atomic status updates**: Use optimistic locking pattern (`WHERE status = currentStatus`) to prevent duplicate processing by multiple workers
- **Cleanup job**: Auto-deletes sent/failed messages after 24h to prevent table bloat

---

## 7. Local Development Note

Supabase is **optional** in development. If `SUPABASE_URL` or `SUPABASE_SERVICE_ROLE_KEY` is missing:
- Queue is automatically disabled
- Enquiries fall back to direct OpenWA API calls
- Application continues to function without database
