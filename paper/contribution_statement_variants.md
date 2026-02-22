# Contribution Statement Variants (Entertainment Computing)

## Variant A (algorithmic + benchmark originality; no human study yet)
This work contributes an open, reproducible grid-based arcade-game benchmark for enemy pursuit AI with (i) instrumented comparisons of classic pursuit strategies (Random/Greedy/BFS/A*), (ii) a distance-aware **hybrid pursuit controller**, (iii) a **budget-aware adaptive hybrid** variant that reacts to decision-time constraints, and (iv) entertainment-oriented evaluation metrics (e.g., Chase Pressure Index and Playability–Threat Balance) that complement raw capture/survival metrics.

## Variant B (if pilot user study is added)
In addition to the reproducible benchmark and adaptive pursuit strategies, the study contributes a pilot human-evaluation protocol linking algorithmic chase metrics to perceived tension, fairness, and enjoyment in a Pac-Man-like setting.

## Bullet Contributions (manuscript-ready)
- A reproducible Pac-Man-like benchmark environment with headless logging for ghost pursuit AI evaluation.
- An extended pursuit baseline set including **hybrid** and **adaptive-hybrid** controllers.
- A multi-factor evaluation design combining computational cost, chase effectiveness, and entertainment/playability proxies.
- Cross-map and cross-policy sensitivity analyses (including procedural maps and multiple Pac-Man policies).
- Open scripts for map generation, benchmarking, statistical analysis, and plotting.

## Novelty Framing Tips (for Introduction)
- Emphasize *evaluation methodology novelty* (not only algorithm novelty).
- Frame CPI/PTB as **operationalized gameplay pressure proxies** for comparative studies.
- Position hybrid/adaptive-hybrid as lightweight, deployable controllers for compute-constrained real-time game AI.
