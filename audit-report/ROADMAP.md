# Roadmap

## Overview

Roadmap привязан к finding ID из `data/findings.json`. Проект — content repo; фазы ориентированы на quality gates и CI hardening, не на application rewrites.

## Phase 0 — Emergency (немедленно)

| ID | Задача | Finding | Effort | Priority | Done criteria |
|----|--------|---------|--------|----------|---------------|
| P0-1 | Pin `action-automatic-releases` to SHA | SEC-001 | S | 95 | Immutable action ref; release works |

**Критерий перехода:** Нет floating `@latest` в production workflow.

## Phase 1 — Stabilization (1-2 недели)

| ID | Задача | Finding | Effort | Priority | Done criteria |
|----|--------|---------|--------|----------|---------------|
| P1-1 | Fix 4 broken links + StableLM typo | BUG-004..007 | S | 90 | 508/508 GitHub HEAD 200 |
| P1-2 | Fix duplicates and mislabel | BUG-001..003 | S | 82 | No duplicate URLs |
| P1-3 | Add PR CI (lint + links) | OPS-001, TEST-001 | M | 88 | PR with bad link fails |

**Критерий перехода:** Required CI check on `master`; zero 404 GitHub links.

## Phase 2 — Hardening (2-4 недели)

| ID | Задача | Finding | Effort | Priority |
|----|--------|---------|--------|----------|
| P2-1 | Actions v4 + permissions block | SEC-002, SEC-003 | S | 70 |
| P2-2 | Dependabot for github-actions | OPS-003 | XS | 55 |
| P2-3 | Monthly scheduled link check | TEST-001 | M | 65 |

## Phase 3 — Architecture (1-2 месяца)

| ID | Задача | Finding | Effort | Priority |
|----|--------|---------|--------|----------|
| P3-1 | Fix alphabetical order (26 items) | BUG-009 | M | 50 |
| P3-2 | Modular README sections | ARCH-001 | L | 45 |

## Phase 4 — Product & DX (ongoing)

| ID | Задача | Finding | Effort | Priority |
|----|--------|---------|--------|----------|
| P4-1 | Resolve 148 awesome-lint errors | DX-001, DX-002 | L | 40 |
| P4-2 | Compress image assets | PERF-001 | S | 20 |

## Phase 5 — Future

| ID | Задача | Effort | Priority |
|----|--------|--------|----------|
| P5-1 | JSON export of entries | M | 25 |
| P5-2 | Staleness automation (stars/commits) | L | 30 |

## Risk / Effort matrix

```
High impact, low effort (DO FIRST):
  SEC-001, BUG-007, BUG-010-012, SEC-002

High impact, medium effort:
  P1-3, BUG-004-006, OPS-001

Medium impact, high effort:
  DX-001, ARCH-001, P4-1
```

## Critical path

`P0-1 → P1-1 → P1-3 → P2-1 → P3-2`

## Parallel tracks

- Track A: Content fixes (P1-1, P1-2)
- Track B: CI infra (P0-1, P1-3, P2-1, P2-2)
- Track C: Polish (P4-2, DOC-001, BUG-009)

## Quick wins (finding IDs)

BUG-007, BUG-010, BUG-011, BUG-012, OPS-002, DOC-001, SEC-002
