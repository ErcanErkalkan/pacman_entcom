# Pac-Man Python Port (Entertainment Computing Research Build, Extended Originality Package)

This repository started as a simple Python/Pygame Pac-Man-style port and has been upgraded into a **research-ready benchmark and experiment package** for evaluating enemy pursuit AI strategies under real-time constraints.

This extended build adds the originality-oriented upgrades discussed for journal framing:
- **Hybrid and adaptive ghost pursuit policies** (distance-aware + budget-aware fallback)
- **Entertainment-oriented metrics** (Chase Pressure Index, Playability–Threat Balance, escape-option fairness proxy)
- **Pac-Man behavior variants** (random / pellet-seeking / evasive / hybrid) for benchmark validity checks
- **Procedural map generation** for generalization experiments
- **User study protocol/survey templates** (for optional human evaluation extension)
- Plotting and stats utilities for manuscript-ready figures/tables

---

## 1) Interactive game (Pygame)

### Install
```bash
pip install -r requirements.txt
```

### Run (default BFS ghosts)
```bash
python main.py
```

### Run with another ghost strategy
```bash
# Windows (PowerShell)
$env:PACMAN_GHOST_ALGO = "hybrid"      # random | greedy | bfs | astar | hybrid | adaptive
$env:PACMAN_GHOST_REPLAN_S = "0.20"
python main.py

# Linux/macOS
PACMAN_GHOST_ALGO=adaptive PACMAN_GHOST_REPLAN_S=0.20 python main.py
```

Supported gameplay ghost algorithms:
- `random`
- `greedy`
- `bfs`
- `astar`
- `hybrid` (greedy near, A* mid-range, BFS far)
- `adaptive` (hybrid + distance-aware dynamic recompute interval)

---

## 2) Headless benchmark runner (paper experiments)

### Single batch (extended)
```bash
python -m benchmark.runner \
  --map assets/map.txt \
  --algorithms random,greedy,bfs,astar,hybrid,adaptive_hybrid \
  --seeds 0-29 \
  --ghost-count 4 \
  --max-steps 2000 \
  --replan-interval 2 \
  --adaptive-replan \
  --decision-budget-ms 0.05 \
  --pacman-policy hybrid \
  --out-csv results/benchmark_runs_v2.csv \
  --out-json results/benchmark_summary_v2.json
```

### Generate paper scenarios (S1-S6)
```bash
python -m benchmark.batch_benchmarks
```

Outputs (new):
- `results/paper_benchmarks_runs_v2.csv`
- `results/paper_benchmarks_summary_v2.csv`
- `results/paper_benchmarks_summary_v2.json`

---

## 3) New benchmark features supporting originality claims

### 3.1 Hybrid / adaptive ghost policies
- `hybrid`: distance-aware switching among Greedy, A*, and BFS
- `adaptive_hybrid`: `hybrid` + budget-aware fallback to Greedy if decision-time budget is exceeded
- optional `--adaptive-replan`: distance-aware dynamic replanning interval

### 3.2 Entertainment-oriented metrics (logged per run)
- `chase_pressure_index` (CPI)
- `playability_threat_balance` (PTB)
- `pressure_ratio`
- `near_miss_events`
- `mean_min_ghost_dist`
- `mean_escape_options`
- `no_escape_pressure_ratio`

### 3.3 Pac-Man policy sensitivity (benchmark validity)
Headless benchmark can simulate:
- `random`
- `pellet` (pellet-seeking)
- `evasive`
- `hybrid` (danger-aware switch between pellet and evasive)

### 3.4 Procedural maps (generalization)
Generate additional connected maps for sensitivity analysis:
```bash
python -m benchmark.mapgen --count 5 --density 0.22 --seed 100 --out-dir assets/maps/procedural
```

---

## 4) Paper scenario set (recommended)
- **S1:** Extended algorithm comparison (Random / Greedy / BFS / A* / Hybrid / Adaptive-Hybrid)
- **S2:** Map generalization (original + open/dense + procedural maps)
- **S3:** Replanning trade-off (fixed interval vs adaptive replanning)
- **S4:** Ghost-count sensitivity (1/2/4/6 ghosts)
- **S5:** Pac-Man policy sensitivity (random/pellet/evasive/hybrid)
- **S6:** Decision-budget sensitivity for adaptive hybrid

---

## 5) Statistics and plotting

### Statistical tests (Kruskal-Wallis + pairwise Mann-Whitney)
```bash
python -m benchmark.stat_tests results/paper_benchmarks_runs_v2.csv \
  --metric playability_threat_balance \
  --group algorithm \
  --scenario S1_algo_compare_extended
```

### Plot generation
```bash
python -m benchmark.plot_results results/paper_benchmarks_runs_v2.csv --out-dir results/figures
```

---

## 6) Journal submission support (Entertainment Computing)
See `paper/` for:
- manuscript outline and Elsevier skeleton
- highlights / graphical abstract brief
- **contribution statement variants (new)**
- **user study protocol and survey templates (new)**
- cover letter and submission checklist templates

---

## 7) Honest scope / limitations (still recommended to declare)
- Simplified Pac-Man and ghost behavior vs full commercial Pac-Man FSM/state machine design
- Grid-only movement and synthetic procedural maps
- Human study templates are included, but **no human-subject results are bundled yet**

---

## 8) Suggested next step before submission
1. Run S1-S6 with larger seeds (e.g., 30–100) and archive CSV/JSON results
2. Generate plots and statistical test outputs
3. (Optional but strong) Execute pilot user study using templates in `paper/user_study_*`
4. Update manuscript with quantitative results and novelty framing from `paper/contribution_statement_variants.md`
