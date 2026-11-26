# Architecture

The architecture is **not final**. It is a map of how the system works *now*, and it is discussed
and may be updated in every phase.

| | |
|---|---|
| **Current version** | **v3.1** (working draft) → [current.md](current.md) |
| History | [changelog.md](changelog.md) |
| Old versions | [versions/](versions/) |
| Original documents | [source/](source/) |

## Version history

| Version | Date | Phase | Summary |
|---|---|---|---|
| v3.1 | 2026-11-26 | 0 | v3 + SUMO/OMNeT++/Simu5G simulated world, Kubernetes (L3), Docker (L2) |
| v3 | before 2026-11-25 | — | Original Solution Architecture v3 (PDF) |

## How to change the architecture

1. **Discuss** the change in a team or supervisor meeting (note it in `docs/meetings/`).
2. **Write a decision record** in `docs/decisions/`: what changes, options considered, why.
3. **Freeze the old version:** copy `current.md` to `versions/vX.Y.md` (do not edit frozen copies afterwards).
4. **Update `current.md`:** new version number, date, and the "What changed" table.
5. **Add an entry** to `changelog.md` and a row to the table above.
6. **Update** `README.md` (root) if the summary or diagram changed, and `docs/STATUS.md`.
7. Do it all in **one pull request** so the other member reviews it.

### Version numbers
- **Minor (v3.1 → v3.2):** a layer's tool or method changes, or parameters change.
- **Major (v3.x → v4):** layers are added or removed, or the core idea of L4/L5 changes.
