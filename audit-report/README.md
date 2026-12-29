# Audit Report — README

Комплексный аудит репозитория **Awesome Production Machine Learning**.

## Быстрый старт

### Вариант 1: HTTP-сервер (рекомендуется)

```bash
cd audit-report
python3 -m http.server 8080
```

Откройте: **http://localhost:8080**

### Вариант 2: Прямое открытие

Файл `index.html` загружает `data/*.json` через `fetch()` — при открытии через `file://` браузер может заблокировать запросы. Используйте HTTP-сервер.

## Структура

```
audit-report/
├── index.html              # Интерактивный dashboard
├── assets/
│   ├── styles.css
│   └── app.js
├── data/
│   ├── findings.json       # 25 findings
│   ├── modules.json
│   ├── dependencies.json
│   ├── commands.json
│   └── roadmap.json
├── diagrams/               # Mermaid исходники
├── raw-scans/              # awesome-lint, link check
├── AUDIT_SUMMARY.md
├── FULL_REPORT.md
├── ROADMAP.md
├── THREAT_MODEL.md
├── TEST_MATRIX.md
└── AUDIT_LOG.md
```

## Интерактивные возможности

- Поиск и фильтры (severity, category, confidence, status)
- Сортировка по priority / severity / id
- Раскрывающиеся карточки findings с evidence и patch
- Чекбокс «исправлено» (localStorage, без telemetry)
- Светлая / тёмная тема
- Экспорт JSON / CSV
- Печатная версия

## Методология scoring

| Score | Formula |
|-------|---------|
| Health (64) | 0.25×link(99.2) + 0.25×content(70) + 0.20×CI(45) + 0.15×lint(25) + 0.15×security(72) |
| Security (72) | CI supply chain weight; no runtime |
| Reliability (58) | Link health minus absence of automation |
| Maintainability (55) | Duplicates, lint, monolithic file |
| Test maturity (28) | No PR validation pipeline |

## Ограничения

- Не проверялись все non-GitHub URLs
- Git history secret scan ограничен (trufflehog v2 CLI)
- PDF workflow не запускался
- Статус 589 внешних проектов не верифицировался

## Параметры аудита

- `ALLOW_CODE_CHANGES=false` — рабочий код не изменялся
- `ALLOWED_DYNAMIC_TESTS=false` — только безопасные локальные проверки
