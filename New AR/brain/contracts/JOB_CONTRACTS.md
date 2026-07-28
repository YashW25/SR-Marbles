# JOB_CONTRACTS.md — Background Job Specifications
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. WhatsApp Delivery Queue Worker

**Purpose**: Reliable delivery of customer enquiries to the business owner.

- **Trigger**: Continuous polling loop (`setInterval` every 5000ms).
- **Input**: Rows from `message_queue` where `status` in ('PENDING', 'RETRYING') and `next_retry` <= NOW().
- **Output**: HTTP POST to OpenWA API.
- **Priority**: High.
- **Retry Strategy**: Exponential backoff. Retry at 1min, 5min, 15min, 30min, 1hr. Max 5 retries.
- **Timeout**: 10 seconds per HTTP call.
- **Failure Handling**: If max retries exceeded, set status to `FAILED`. Trigger email fallback (future).

---

## 2. Supabase Cache Cleanup Job

**Purpose**: Prune expired visualization sessions and temporary image uploads to manage storage costs.

- **Trigger**: `pg_cron` scheduled daily at 03:00 AM UTC.
- **Input**: Database clock.
- **Output**: Deletes rows from `visualization_sessions` and triggers cascading deletes to Storage buckets.
- **Priority**: Low.
- **Dependencies**: Supabase pg_cron extension.
- **Failure Handling**: Silent failure, runs again next day.

---

## 3. Storage Bucket Auto-Empty

**Purpose**: Supabase built-in storage lifecycle rule.

- **Trigger**: Storage object age threshold.
- **Rule 1**: `user_uploads` bucket objects older than 7 days are hard deleted.
- **Rule 2**: `ai_cache` bucket objects older than 7 days are hard deleted.
- **Rule 3**: `shared_visualizations` bucket objects older than 30 days are hard deleted.
