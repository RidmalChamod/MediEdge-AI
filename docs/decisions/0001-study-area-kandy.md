# 0001 — Study area: Kandy city instead of Aveiro

- **Status:** Proposed (confirm with supervisor)
- **Date:** 2026-11-25
- **Decided by:** _team_

## Context
Solution Architecture v3 lists the study area as **Aveiro, Portugal**. The Phase 0 plan collects
Kandy data (OSM, OpenCelliD, RSRP). We need one study area for all experiments.

The Phase 0 plan says "Kandy district". The district is about 1,940 km². 25 gNBs with a 500 m radius
cover at most ~20 km², so a district-wide map would leave almost every road without coverage.

## Options considered
1. **Aveiro** — matches v3 and some related work that uses it. But we cannot collect our own signal data there, and there is no local relevance.
2. **Kandy district** — local, but far too large for 25 gNBs at 500 m.
3. **Kandy city area (bounding box)** — local, we can drive-test it ourselves, real hilly terrain (a harder, more interesting case for handover prediction), and the size matches 25 gNBs. National Hospital Kandy is inside the area.

## Decision
Option 3: Kandy city bounding box N 7.3200, S 7.2550, E 80.6700, W 80.5900 (~63 km²), defined in `config/params.yaml`.

## Consequences
- Update the "Study area" row of the architecture document to Kandy.
- 25 gNBs × π·0.5² ≈ 20 km² will not cover the full box; coverage focuses on the main roads (gNBs are placed on road nodes). Check coverage of the ambulance routes in Phase 1; if gaps are large, shrink the box or revisit the radius.
- Signal model parameters can be calibrated with our own drive-test data.
