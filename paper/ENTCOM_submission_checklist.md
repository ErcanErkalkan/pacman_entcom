# Entertainment Computing Submission Checklist (Project-to-Paper Build)

## A. Scientific readiness
- [ ] Research question finalized (e.g., pathfinding trade-off in ghost pursuit AI)
- [ ] Baselines included: Random, Greedy, BFS, A*
- [ ] At least 30 seeds per scenario (recommended)
- [ ] S1-S4 experiments completed and archived (`results/`)
- [ ] Statistical analysis completed (non-parametric tests + effect sizes)
- [ ] Threats to validity section written (map bias, agent policy bias, simulator simplification)

## B. Reproducibility package
- [ ] `requirements.txt` installs runtime dependencies
- [ ] Benchmark commands documented in `README.md`
- [ ] Raw per-run CSV uploaded to repository/Zenodo
- [ ] Summary CSV/JSON produced
- [ ] Random seeds listed in manuscript
- [ ] Version tag created (e.g., `v1.0-entcom-submission`)

## C. Entertainment Computing (Elsevier) submission assets
- [ ] Anonymized manuscript (no authors, no affiliations, no acknowledgments)
- [ ] Title page (authors, affiliations, corresponding author, declarations)
- [ ] Highlights file (3-5 bullets, <=85 characters each)
- [ ] Graphical abstract (recommended)
- [ ] Cover letter
- [ ] Conflict of interest statement
- [ ] Data/code availability statement

## D. Figures/tables (minimum set)
- [ ] System architecture figure
- [ ] Map examples figure (original + open + dense)
- [ ] S1 algorithm comparison plots
- [ ] S2 map complexity sensitivity plots
- [ ] S3 replanning interval plots
- [ ] S4 ghost-count sensitivity plots
- [ ] Table of metrics and definitions
- [ ] Table of runtime / decision-cost metrics

## E. Final QA before upload
- [ ] Double-anonymization checked (PDF metadata and self-citations too)
- [ ] English proofreading done
- [ ] Figure captions self-contained
- [ ] References complete and consistent
- [ ] All scripts run from clean environment
