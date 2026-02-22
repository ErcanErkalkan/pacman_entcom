# Manuscript Outline (Entertainment Computing, Extended Version)

## Proposed Title (Option 1)
A Reproducible Benchmark for Adaptive Ghost Pursuit AI in a Pac-Man-Like Game: Performance, Computation Cost, and Playability Pressure Trade-offs

## Proposed Title (Option 2)
Hybrid and Budget-Aware Ghost Pursuit in a Pac-Man-Like Grid Game: A Reproducible Entertainment Computing Benchmark

## Abstract (target <=250 words)
- Background: real-time enemy pursuit in arcade/grid games must balance chase quality, responsiveness, and computational budget.
- Gap: educational game implementations rarely support reproducible, quantitative comparison and usually omit entertainment-oriented metrics.
- Method: Pac-Man-like Python/Pygame environment + headless benchmark runner; compare classical and proposed hybrid/adaptive-hybrid ghost pursuit strategies across maps, replanning settings, decision budgets, and Pac-Man policy variants.
- Metrics: survival/capture/score + decision latency/expansions + Chase Pressure Index (CPI) and Playability–Threat Balance (PTB).
- Results: summarize trends and statistical significance (fill after experiments).
- Conclusion: practical guidance for compute-constrained pursuit AI with reproducible scripts and optional user-study protocol extension.

## 1. Introduction
- Motivation: enemy AI affects both challenge and perceived fairness in arcade games
- Problem statement: compare pursuit strategies under compute constraints
- Gap in prior work: reproducible benchmarking + entertainment-aware metrics
- Contributions (bullet list; use `contribution_statement_variants.md`)

## 2. Related Work
- Game AI in arcade/grid games
- Pursuit/pathfinding algorithms in games (Greedy, BFS, A*)
- Hybrid/adaptive controllers under real-time constraints
- Entertainment metrics / player-experience proxies in game systems research
- Reproducibility in game AI experiments

## 3. System and Benchmark Design
- Interactive Pygame game architecture
- Grid representation and map format (0/1 text)
- Ghost strategy abstraction and instrumentation
- Proposed controllers: hybrid and budget-aware adaptive-hybrid
- Headless benchmark pipeline and logging schema

## 4. Experimental Methodology
- Research questions (RQ1-RQ6)
- Scenario set S1-S6
- Pac-Man policy variants (random/pellet/evasive/hybrid)
- Metrics (classical + CPI/PTB + fairness proxy)
- Seeds, runtime settings, and reproducibility details
- Statistical analysis plan (Kruskal-Wallis + post-hoc; effect sizes optional)

## 5. Results
- S1 algorithm comparison (extended baselines + proposed methods)
- S2 map generalization (including procedural maps)
- S3 replanning trade-off and adaptive replanning
- S4 ghost-count sensitivity
- S5 Pac-Man policy sensitivity
- S6 decision-budget sensitivity (adaptive-hybrid)
- Cost-vs-pressure-vs-playability synthesis

## 6. Discussion
- Design implications for game developers (responsiveness vs challenge vs fairness)
- When greedy is enough vs when hybrid/adaptive methods pay off
- Interpreting CPI/PTB and limitations as proxy metrics

## 7. Threats to Validity
- Simplified physics and discrete grid movement
- Proxy metrics vs actual player perception (mitigated by optional user study template)
- Map generation assumptions and gameplay realism
- Implementation-specific tuning choices (thresholds, budgets)

## 8. Conclusion and Future Work
- Multi-agent coordination and mode-switching (scatter/chase/frightened)
- Learning-based adaptation and player modeling
- Human-subject validation of metric–experience alignment

## Optional Appendix
- Full metric definitions (CPI/PTB)
- Procedural map generator parameters
- Additional plots / statistical tables

## Declarations
- Conflict of interest
- Data/code availability (prefer Zenodo + GitHub)
- Author contributions / CRediT
- (If used) Human subjects / ethics statement
