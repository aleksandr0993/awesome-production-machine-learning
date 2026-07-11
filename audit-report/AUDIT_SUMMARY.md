# Audit Summary

**Repository:** [EthicalML/awesome-production-machine-learning](https://github.com/EthicalML/awesome-production-machine-learning)  
**Type:** Curated Awesome List (documentation)  
**Branch:** `master`  
**Date:** 2026-07-11

## Verdict

Проект **пригоден для эксплуатации** в текущем виде как публичный curated list. Это не приложение с runtime — основные риски связаны с **качеством контента** (4 мёртвые ссылки, дубликаты, mislabel), **отсутствием CI на PR** и **supply chain риском** в release workflow (`@latest` action).

Общее состояние: **удовлетворительное с заметным техническим долгом** в governance и автоматизации.

## Scores

| Metric | Score | Notes |
|--------|-------|-------|
| Health | **64/100** | 0.25×link + 0.25×content + 0.20×CI + 0.15×lint + 0.15×security |
| Security | **72/100** | Нет runtime; CI supply chain — главный риск |
| Reliability | **58/100** | 99.2% GitHub links OK; нет автопроверки |
| Maintainability | **55/100** | Monolithic README, 148 lint errors, duplicates |
| Test maturity | **28/100** | Нет validation pipeline |

## Finding counts

| Severity | Count |
|----------|-------|
| Critical | 0 |
| High | 5 |
| Medium | 10 |
| Low | 7 |
| Info | 1 |
| **Total** | **25** |

| Status | Count |
|--------|-------|
| Confirmed | 22 |
| Probable | 1 |
| Risk | 1 |
| Improvement | 1 |

## Top 5 risks

1. **SEC-001** — `action-automatic-releases@latest` (supply chain)
2. **OPS-001** — No CI on pull requests
3. **BUG-001** — Fedlearner mislabeled as Concrete-ML
4. **BUG-004..006** — Four confirmed 404 GitHub links
5. **TEST-001** — No automated validation suite

## Quick wins

1. Fix StableLM typo (`BUG-007`) — 5 min
2. Pin GitHub Action SHA (`SEC-001`) — 15 min
3. Fix Arthur/Ultralytics/ART typos (`BUG-010..012`)
4. Upgrade actions/checkout to v4 (`SEC-002`)
5. Fix workflow header comment (`OPS-002`)

## Validation results

| Check | Status |
|-------|--------|
| Build | N/A (no app) |
| Tests | N/A |
| Lint | **FAIL** — 148 awesome-lint errors |
| Type-check | N/A |
| Dependency scan | Manual — no lockfiles |
| Secret scan | Partial — grep clean; trufflehog v2 incompatible |
| Link check | **4/508** GitHub links broken (0.8%) |

## Assumptions

- Deployment via GitHub Pages + monthly PDF release (confirmed by config)
- No production backend/database
- External link maintenance is out-of-repo scope but affects product quality

## Reports

- Interactive: `audit-report/index.html`
- Full: `audit-report/FULL_REPORT.md`
- Roadmap: `audit-report/ROADMAP.md`
- Threat model: `audit-report/THREAT_MODEL.md`
- Test matrix: `audit-report/TEST_MATRIX.md`
