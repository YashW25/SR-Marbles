# SECURITY_CONTRACTS.md — Security & Authentication Rules
> **Brain / Contracts** | AI Tile Visualization Platform  
> Phase: 0.9 | Last Updated: 2026-07-03

---

## 1. Authentication (Supabase GoTrue)

- **End Users**: Anonymous. No account required to use visualizer or submit enquiries.
- **Admin Users**: Require email/password login.
- **AI Microservice**: Authenticates to Supabase using `SERVICE_ROLE_KEY`.

---

## 2. Row Level Security (RLS) Policies

All Supabase tables MUST have RLS enabled.

| Table | Anon Policy | Authenticated (Admin) Policy | Service Role |
|-------|-------------|------------------------------|--------------|
| `tiles` | `SELECT` only | `ALL` | `ALL` |
| `enquiries` | `INSERT` only | `SELECT`, `UPDATE` | `ALL` |
| `message_queue` | *None* (Deny All) | `SELECT` | `ALL` |
| `visualization_sessions` | `SELECT`, `INSERT` | `ALL` | `ALL` |

---

## 3. Upload Validation & Protection

To prevent malicious uploads to `user_uploads`:
- **File Extension**: Must be `.jpg`, `.jpeg`, `.png`, or `.webp`.
- **MIME Type Check**: Must strictly match image types (no spoofed PDFs/EXEs).
- **Size Limit**: Enforced by Supabase Storage bucket policy (Max 5MB).
- **Client-side Resize**: Next.js client must resize images to max 1024x1024 using Canvas API *before* uploading.

---

## 4. API Rate Limiting

Implemented via Next.js middleware using IP tracking (in-memory or Redis).

- `/api/enquiry`: 5 requests / hour / IP
- `/api/contact`: 5 requests / hour / IP
- `/api/v1/analyze` (AI Endpoint): 10 requests / minute / IP
- Storage Uploads: 10 uploads / minute / IP

---

## 5. Secrets Management

- **`.env.local`**: Contains all secrets. Never committed to git.
- `NEXT_PUBLIC_SUPABASE_URL`: Safe for client.
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`: Safe for client (RLS protects it).
- `SUPABASE_SERVICE_ROLE_KEY`: **SECRET**. Server-only.
- `OPENWA_API_KEY`: **SECRET**. Server-only.
- `AI_API_BEARER_TOKEN`: **SECRET**. Server-only (used to call FastAPI).
