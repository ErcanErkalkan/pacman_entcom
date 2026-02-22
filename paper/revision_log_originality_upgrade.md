# Originality Upgrade Revision Log (Applied Changes)

This package version implements the previously suggested upgrades to strengthen journal readiness and originality framing.

## Implemented in code
- [x] Hybrid ghost pursuit (`hybrid`) in benchmark and gameplay
- [x] Budget-aware adaptive hybrid (`adaptive_hybrid`) in benchmark (fallback to Greedy under decision-time budget)
- [x] Distance-aware adaptive replanning option (`--adaptive-replan`)
- [x] Multiple Pac-Man policies (`random`, `pellet`, `evasive`, `hybrid`) for sensitivity tests
- [x] Procedural connected map generator (`benchmark/mapgen.py`) + sample procedural maps
- [x] Entertainment-oriented metrics: CPI/PTB + pressure/escape proxies
- [x] Extended batch scenarios S1-S6
- [x] Plotting utility and repaired statistical test script

## Implemented in paper-support materials
- [x] Updated manuscript outline and highlights
- [x] Contribution statement variants (novelty framing)
- [x] User-study protocol template (optional extension)
- [x] User-study survey CSV template
- [x] Minimal ethics checklist template

## Not fully executable without new data collection
- [ ] Human-subject results (templates included, but no participants/data are bundled)
- [ ] Final manuscript quantitative tables/figures (requires running benchmark campaigns and inserting outcomes)

## Recommended final submission step
Run S1-S6 experiments with larger seed counts, generate figures/statistics, and then populate `paper/manuscript_skeleton_elsarticle.tex`.
