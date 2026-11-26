# Architecture changelog

Newest first. Every entry links to the decision record(s) and the phase where it was agreed.

## v3.1 — 2026-11-26 (Phase 0)
Working draft based on v3 plus changes shown in the proposal presentation.
- **Simulated world:** SUMO (ambulance movement) + OMNeT++ / Simu5G (5G towers, handovers), connected via TraCI. Replaces the Python-only road/signal simulation of v3.
- **L3:** Kubernetes in the cloud for container orchestration.
- **L2:** Docker containers on the edge servers.
- Everything else unchanged from v3.

## v3 — before 2026-11-25
Original *Solution Architecture v3* document (`source/Solution_Architecture_v3.pdf`).
Summary: [versions/v3.md](versions/v3.md).
