# DATABASE_CONTRACTS.md — Frozen Database Schema
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## Overview
This document defines the exact PostgreSQL schema to be deployed in Supabase. No schema changes may occur during implementation without an approved ADR.

---

## 1. Table: `tiles`
Stores the dynamic tile catalog.

- **Primary Key**: `id` (UUID, auto-generated)
- **RLS**: Enable read for Anon, write for Authenticated Admin only.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique identifier |
| `design_id` | TEXT | UNIQUE, NOT NULL | Catalog reference code (e.g., 'MAR-001') |
| `name` | TEXT | NOT NULL | Display name |
| `category` | TEXT | NOT NULL | e.g., 'Floor', 'Wall' |
| `finish` | TEXT | NOT NULL | e.g., 'Glossy', 'Matte' |
| `size_width` | INTEGER | NOT NULL | Millimeters (e.g., 600) |
| `size_height` | INTEGER | NOT NULL | Millimeters (e.g., 1200) |
| `texture_url` | TEXT | NOT NULL | Path to image in Storage |
| `is_active` | BOOLEAN | DEFAULT TRUE | Soft delete / hide flag |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

**Indexes**:
- `idx_tiles_category` ON `tiles(category)`
- `idx_tiles_finish` ON `tiles(finish)`

---

## 2. Table: `enquiries`
Tracks customer product enquiries.

- **Primary Key**: `id` (UUID)
- **RLS**: Enable insert for Anon, read for Authenticated Admin only.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique identifier |
| `customer_name`| TEXT | NOT NULL | Customer name |
| `customer_phone`| TEXT | NOT NULL | WhatsApp number |
| `tile_id` | UUID | REFERENCES tiles(id) | Subject of enquiry |
| `status` | TEXT | DEFAULT 'new' | 'new', 'contacted', 'closed' |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

---

## 3. Table: `message_queue`
Handles asynchronous WhatsApp delivery.

- **Primary Key**: `id` (UUID)
- **RLS**: Service Role only (No Anon access).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid_generate_v4() | Unique identifier |
| `type` | TEXT | NOT NULL | 'enquiry' or 'contact' |
| `payload` | JSONB | NOT NULL | Message data |
| `status` | TEXT | DEFAULT 'PENDING' | 'PENDING', 'PROCESSING', 'FAILED', 'DONE' |
| `retry_count` | INTEGER | DEFAULT 0 | Number of failed attempts |
| `next_retry` | TIMESTAMPTZ | DEFAULT NOW() | Scheduled time |
| `error_log` | TEXT | NULL | Last error message |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

**Indexes**:
- `idx_mq_status_retry` ON `message_queue(status, next_retry)`

---

## 4. Table: `visualization_sessions`
Caches AI pipeline outputs to prevent re-processing.

- **Primary Key**: `image_hash` (TEXT)
- **RLS**: Read/Write for Anon.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `image_hash` | TEXT | PRIMARY KEY | SHA-256 of uploaded image |
| `ai_metadata` | JSONB | NOT NULL | H_matrix, confidence, lighting |
| `expires_at` | TIMESTAMPTZ | NOT NULL | Auto-delete threshold (7 days) |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Timestamp |

**Cleanup Strategy**:
Supabase `pg_cron` job runs daily to `DELETE FROM visualization_sessions WHERE expires_at < NOW()`.

---

## Migration Sequence

1. Execute `001_initial_schema.sql` (Creates tiles, enquiries, message_queue)
2. Execute `002_rls_policies.sql` (Applies security rules)
3. Execute `003_ai_cache.sql` (Creates visualization_sessions and cron job)
4. Execute `004_seed_catalog.sql` (Imports data from `catalog.json`)
