# Test Matrix

## Context

Репозиторий не содержит application code. Матрица отражает **validation coverage** для критичных content/CI flows.

## Critical flows

| Flow | Unit | Integration | E2E | Security | Negative | Status |
|------|------|-------------|-----|----------|----------|--------|
| README list integrity | ❌ | ❌ | ❌ | ❌ | ❌ | **GAP** |
| Link validity (GitHub) | ❌ | ❌ | ⚠️ manual | ❌ | ❌ | **PARTIAL** (audit only) |
| awesome-lint compliance | ❌ | ❌ | ❌ | — | ❌ | **FAIL** (148 errors) |
| Duplicate entry detection | ❌ | ❌ | ❌ | — | ⚠️ manual | **GAP** |
| Alphabetical order | ❌ | ❌ | ❌ | — | ❌ | **FAIL** (26 violations) |
| PDF release workflow | ❌ | ❌ | ❌ | ⚠️ | ❌ | **UNTESTED** |
| PR quality gate | ❌ | ❌ | ❌ | ❌ | ❌ | **MISSING** |
| Secret leak prevention | ❌ | ❌ | ❌ | ⚠️ grep | ❌ | **PARTIAL** |
| GitHub Pages render | ❌ | ❌ | ❌ | — | — | **IMPLICIT** (GitHub) |
| CONTRIBUTING policy enforcement | ❌ | ❌ | ❌ | — | ❌ | **MANUAL ONLY** |

Legend: ✅ covered · ⚠️ partial · ❌ missing · — N/A

## Recommended test infrastructure

```yaml
# Proposed: .github/workflows/validate.yml
on:
  pull_request:
    paths: ['README.md', 'CONTRIBUTING.md']
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npx awesome-lint README.md
  links:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 scripts/check_links.py
  duplicates:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 scripts/check_duplicates.py
```

## Coverage assessment

| Dimension | Maturity (1-5) | Notes |
|-----------|----------------|-------|
| Unit tests | 0 | No code to test |
| Integration | 0 | No services |
| Content validation | 1 | Manual review only |
| CI automation | 2 | PDF release only |
| Security testing | 1 | No SAST/secret scan in CI |
| Regression prevention | 1 | No PR gates |

**Overall test maturity score: 28/100**

## Negative scenarios not tested

- PR introducing 404 link → merges successfully (**confirmed** — 4 dead links present)
- PR breaking alphabetical order → no automated block
- PR with duplicate entry → no automated block
- Compromised third-party action → no SHA pin protection
- Intentionally malformed awesome-list item → no lint gate

## Audit-performed validations

| Validation | Result |
|------------|--------|
| awesome-lint | 148 errors |
| GitHub HEAD (508 URLs) | 4 failures |
| Duplicate name scan | 3 duplicates |
| Alphabetical scan | 26 violations |
| Secret grep | Clean |
