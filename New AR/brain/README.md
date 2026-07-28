# 🧠 Project Brain — Chief Architect Knowledge System

> **AI Tile Visualization Platform** for S.R. Marbles & Tiles  
> Version: 1.0.0 | Initialized: 2026-07-03 | Status: ACTIVE

---

## What Is This?

The `/brain` directory is the **permanent architectural intelligence** of this project. It is not documentation — it is the living memory of the system. Every AI agent, every developer, and every future phase must **consult and update** this directory before and after making any change.

It serves as:
- 🏛️ **Chief Architect** — defines what is built and why
- 📚 **Knowledge Base** — records every decision, API, module, and file
- 🔍 **Source of Truth** — validates consistency across the codebase
- 🛡️ **Guard Rail** — prevents duplicate work, conflicting implementations, and drift

---

## Directory Index

| File | Purpose | Update Frequency |
|------|---------|-----------------|
| [PROJECT.md](./PROJECT.md) | Vision, mission, personas, success criteria | Major milestones |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | System architecture with diagrams | Per architecture change |
| [PIPELINE.md](./PIPELINE.md) | Rendering pipeline — full visual flow | Per pipeline change |
| [DATABASE.md](./DATABASE.md) | Tables, columns, relationships, indexes | Per schema migration |
| [API.md](./API.md) | Every API endpoint, schema, status | Per API change |
| [AI_MODELS.md](./AI_MODELS.md) | AI models used, versions, purposes | Per model change |
| [RENDER_ENGINE.md](./RENDER_ENGINE.md) | Canvas renderer, polygon, tile clipping | Per renderer change |
| [SECURITY.md](./SECURITY.md) | Auth, secrets, API keys, threat model | Per security change |
| [DEPENDENCIES.md](./DEPENDENCIES.md) | All npm + Python packages and versions | Per dependency change |
| [CODING_STANDARDS.md](./CODING_STANDARDS.md) | Mandatory coding conventions | Stable (rarely changes) |
| [DECISIONS.md](./DECISIONS.md) | Immutable architecture decision log | Per decision made |
| [CHANGELOG.md](./CHANGELOG.md) | Full chronological history of changes | Every change |
| [BACKLOG.md](./BACKLOG.md) | Future features, tech debt, ideas | Per planning session |
| [RISKS.md](./RISKS.md) | Risks, mitigations, concerns | Per risk identified |
| [TESTING.md](./TESTING.md) | Test plans, coverage, results | Per test cycle |
| [ROADMAP.md](./ROADMAP.md) | Phases, milestones, completion status | Per phase completion |
| [CONTEXT.md](./CONTEXT.md) | 5-minute project onboarding guide | Per major change |
| [PROGRESS.md](./PROGRESS.md) | Current sprint tasks and status | Daily |
| [FILE_INDEX.md](./FILE_INDEX.md) | Every source file catalogued | Per file change |
| [MODULES.md](./MODULES.md) | Every module with status and APIs | Per module change |
| [STATE.json](./STATE.json) | Machine-readable project state | Automatic |

---

## How to Use This Brain

### Before Starting Work
1. Read [CONTEXT.md](./CONTEXT.md) for a 5-minute project overview
2. Check [STATE.json](./STATE.json) for current phase and status
3. Review [ROADMAP.md](./ROADMAP.md) to know what's next
4. Check [BACKLOG.md](./BACKLOG.md) for known technical debt

### Before Implementing a Feature
1. Validate against [ARCHITECTURE.md](./ARCHITECTURE.md)
2. Check [MODULES.md](./MODULES.md) for existing implementations
3. Check [FILE_INDEX.md](./FILE_INDEX.md) to avoid duplicating files
4. Check [API.md](./API.md) to avoid duplicate endpoints
5. Check [DECISIONS.md](./DECISIONS.md) for relevant prior decisions

### After Completing Work
1. Update [CHANGELOG.md](./CHANGELOG.md) with what changed
2. Update [FILE_INDEX.md](./FILE_INDEX.md) with new/modified files
3. Update [API.md](./API.md) if endpoints changed
4. Update [DATABASE.md](./DATABASE.md) if schema changed
5. Update [PROGRESS.md](./PROGRESS.md) to mark tasks complete
6. Update [STATE.json](./STATE.json) with new counts and versions

---

## Validation Rules

Before any implementation begins, the Project Brain must verify:

- [ ] Architecture is consistent with existing design
- [ ] No duplicate modules or endpoints exist
- [ ] Coding standards will be followed
- [ ] Module dependencies remain valid
- [ ] Documentation is in sync with code
- [ ] No breaking changes to existing APIs

> ⛔ **If conflicts exist, STOP. Document the conflict in DECISIONS.md and resolve it before writing code.**

---

*This brain was initialized on 2026-07-03. All future development phases must maintain it.*
