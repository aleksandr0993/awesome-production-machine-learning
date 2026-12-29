# Full Audit Report

## 1. Executive summary

Аудит репозитория **Awesome Production Machine Learning** — curated markdown-список из 589 open-source инструментов для production ML. Репозиторий не содержит исполняемого кода, БД или API; архитектура сводится к контенту (README), статическим assets, GitHub Pages и CI для PDF-релизов.

**Ключевой вывод:** контент в целом здоров (99.2% GitHub-ссылок рабочие), но процессы качества отстают от заявленных правил в CONTRIBUTING.md.

## 2. Inventory

### 2.1 Module map

| Модуль | Назначение | Технологии | Точки входа | Зависимости | Риск |
|--------|-----------|------------|-------------|-------------|------|
| README.md | Основной curated list | Markdown | GitHub, Pages, PDF | 589 external repos | Medium |
| images/ | Promo assets | PNG/SVG/JPG | README embed | — | Low |
| .github/workflows/release.yml | PDF + Release | GitHub Actions | cron, dispatch | EthicalML actions | **High** |
| _config.yml | Pages theme | Jekyll | GitHub Pages | GitHub infra | Low |
| CONTRIBUTING.md | Governance | Markdown | PR review | — | Low |

### 2.2 Statistics

- **589** list entries across **30** sections
- **733** lines, **~158 KB** README
- **3** duplicate display names/URLs (CleverHans, Concrete-ML, OpenVINO)
- **26** alphabetical order violations
- **148** awesome-lint errors
- **4** broken GitHub links (confirmed via HEAD)

### 2.3 Not applicable

- Frontend/backend application code
- Database, migrations, ORM
- Authentication/authorization runtime
- AI/ML inference pipelines (list references external tools only)
- Unit/integration/E2E test suites

## 3. Architecture (confirmed by code)

See `diagrams/*.mmd` and interactive dashboard.

**System context:** Readers and contributors interact with GitHub; content served via GitHub Pages (Jekyll) and raw README; monthly Actions workflow builds PDF release.

**Trust boundaries:** Public internet → GitHub (trusted) → Third-party actions (partially trusted) → External repos (untrusted content at click-time).

## 4. Runtime validation log

```
Command: npx awesome-lint README.md
Exit code: 1
Duration: ~3.5s
Result: 148 errors, 41 warnings

Command: python3 GitHub HEAD link check (508 URLs)
Exit code: 0
Duration: ~309s
Result: 4 broken (Skater, LLMonitor, AdaptNLP, StableLMy typo)

Command: trufflehog filesystem .
Exit code: 2
Result: CLI v2 requires git_url argument
```

## 5. Confirmed findings (selected)

### BUG-001 — Fedlearner mislabeled as Concrete-ML
- **File:** README.md:112
- **Evidence:** Name `Concrete-ML` links to `bytedance/fedlearner`
- **Fix:** Rename to Fedlearner

### SEC-001 — @latest action pin
- **File:** .github/workflows/release.yml:32
- **Evidence:** `EthicalML/action-automatic-releases@latest`
- **Impact:** Supply chain compromise on scheduled runs
- **Fix:** Pin to immutable SHA

### OPS-001 — No PR CI
- **File:** .github/workflows/release.yml:5-10
- **Evidence:** Only `workflow_dispatch` and `schedule` triggers
- **Impact:** Broken links and lint errors merge undetected

Full machine-readable list: `data/findings.json` (25 items).

## 6. Security audit

| Area | Status | Notes |
|------|--------|-------|
| Hardcoded secrets | ✅ None found | grep + manual review |
| AuthN/AuthZ | N/A | Public read-only repo |
| Injection | N/A | No code execution |
| CI supply chain | ⚠️ Risk | @latest action, deprecated v3 actions |
| Dependency management | ⚠️ Gap | No Dependabot |
| XSS in repo | Low | Markdown rendered by GitHub (their sanitizer) |

## 7. Areas not covered

- Full non-GitHub URL crawl (publisher 403s)
- Git history deep secret scan
- Staleness of 589 external projects (stars, last commit)
- Live GitHub Pages / PDF workflow execution

## 8. Architecture recommendations

### Mandatory
- Add PR CI (awesome-lint + link checker)
- Pin third-party actions to SHA

### Desirable
- Modular README (`docs/sections/`)
- Dependabot for actions
- Monthly link rot scanner

### Long-term
- JSON export API for programmatic consumption
- Automated staleness detection for entries

See `ROADMAP.md` for phased plan.
