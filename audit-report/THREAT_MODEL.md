# Threat Model

## System overview

**Asset type:** Curated open-source list (reputation, correctness, availability of information)  
**Attack surface:** GitHub repo, GitHub Actions, third-party actions, outbound links

## Assets

| Asset | Sensitivity | Location |
|-------|-------------|----------|
| Repository content (README) | Medium — reputational | README.md |
| Maintainer reputation | Medium | GitHub org |
| GITHUB_TOKEN (CI) | High | Actions runtime |
| Contributor trust | Medium | Community |
| User machines (link followers) | Low-Medium | External |

## Actors

| Actor | Capability | Motivation |
|-------|------------|------------|
| Anonymous reader | Read public content | Information |
| Contributor | Submit PRs | Add tools / spam |
| Malicious contributor | Submit crafted PR | Deface, phishing links |
| Third-party action author | Code in CI | Supply chain |
| External site operator | Control linked URLs | Phishing, malware |

## Entry points

1. README rendered on GitHub / Pages (unauthenticated read)
2. Pull requests (authenticated contributors)
3. GitHub Actions workflow (scheduled + manual)
4. Outbound hyperlinks (589+ URLs)
5. shields.io badge requests

## STRIDE analysis

| Flow / Component | S | T | R | I | D | E |
|------------------|---|---|---|---|---|---|
| README content | — | ✓ PR tampering | — | — | — | — |
| CI workflow | — | ✓ malicious action | ✓ limited logs | — | ✓ failed PDF | ✓ @latest |
| GITHUB_TOKEN | ✓ if action bad | ✓ | — | ✓ | — | ✓ over-perms |
| External links | ✓ phishing | — | — | ✓ user info | — | — |
| PDF release | — | ✓ artifact swap | — | — | — | — |

✓ = applicable risk; — = not applicable or mitigated elsewhere

## Key threats & mitigations

### T1: Supply chain via `@latest` action (SEC-001)
- **Threat:** Compromised `EthicalML/action-automatic-releases@latest` runs with repo token
- **Existing:** GitHub-hosted runner isolation
- **Recommended:** SHA pin, permissions block, code review for action updates

### T2: Malicious link in PR (content tampering)
- **Threat:** Contributor adds phishing URL disguised as ML tool
- **Existing:** Manual maintainer review
- **Recommended:** PR CI link allowlist/denylist, domain reputation check

### T3: Link rot / hijacked domains
- **Threat:** External repo deleted; domain squatter serves malware
- **Existing:** None automated
- **Recommended:** Periodic link checker, archive.org fallback notes

### T4: No authentication threats
- Repository has no login/session system — AuthN threats N/A at repo level

## Trust boundaries

See `diagrams/trust-boundaries.mmd`

1. **Public Internet** — untrusted input (PRs, issues)
2. **GitHub Platform** — trusted host
3. **Third-party Actions** — partially trusted (pin required)
4. **External repos** — untrusted at click time

## Residual risk

After recommended Phase 0-2 fixes, residual risk is **low-medium**, dominated by external link trust (inherent to awesome lists) and social engineering via PRs.
