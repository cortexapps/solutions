# Demo Environment Structure

## Org: `cortex-sandbox-{initials}` (or any name the user chooses)

---

## Teams and Repos

| Team | Repos | Languages |
|---|---|---|
| Platform | api-gateway, auth-service, infra-platform, notification-svc, config-service | Go, Node, HCL, Python, Go |
| Commerce | order-service, inventory-svc, payment-service, product-catalog, cart-service | Java, Java, Node, Python, Go |
| Data | analytics-pipeline, data-warehouse, ml-feature-store, event-streaming | Python, SQL, Python, Java |
| Mobile | ios-app, android-app, mobile-bff, push-service | Swift, Kotlin, Node, Go |

---

## Intentional naming mismatches (for Cortex reconciliation demo)

These 4 services are named differently in PagerDuty, Jira, and Slack vs GitHub — to demonstrate Cortex's entity mapping capabilities:

| GitHub repo | PD / Jira / Slack name |
|---|---|
| `auth-service` | `auth-svc` |
| `order-service` | `orders` |
| `analytics-pipeline` | `analytics` |
| `ios-app` | `ios-mobile` |

---

## GitHub teams created

- `platform-team` → owns Platform repos
- `commerce-team` → owns Commerce repos
- `data-team` → owns Data repos
- `mobile-team` → owns Mobile repos

---

## PagerDuty

- 4 escalation policies (one per team): Platform On-call, Commerce On-call, Data On-call, Mobile On-call
- 18 services (one per repo, using mismatched names above where applicable)

---

## Jira

- 32 issues in the DEMO project
- Mix of Bugs (Critical/High/Medium/Low) and Stories
- Spread across all 18 services with realistic descriptions

---

## Slack

- 4 team channels: #platform, #commerce, #data, #mobile
- 18 repo channels (using mismatched names above where applicable)

---

## What each GitHub repo contains

- `README.md` — service description, setup/run/test instructions
- `.github/workflows/ci.yml` — CI on push/PR
- `.github/workflows/deploy.yml` — deploy on merge to main/staging + Cortex notification
- `CODEOWNERS` — `@{org}/{team}-team`
- `.env.example`
- `docs/architecture.md`
