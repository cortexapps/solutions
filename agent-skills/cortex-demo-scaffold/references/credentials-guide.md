# Credentials Guide

This reference covers exactly what credentials are needed, where to get them, and what scopes/permissions are required.

---

## GitHub PAT

**Where:** https://github.com/settings/tokens → Generate new token (classic)

**Required scopes:**
- `repo` — create repos, push files
- `admin:org` — create teams, manage org
- `workflow` — push `.github/workflows/` files (critical — without this, pushes fail silently)

**Token format:** starts with `ghp_`

**Common issues:**
- Missing `workflow` scope → push fails with "refusing to allow a PAT to create or update workflow"
- SSO org → go to token page → click "Authorize" next to your org
- Token expires → regenerate and update `GH_TOKEN`

---

## PagerDuty API Key

**Where:** PagerDuty → avatar (top right) → My Profile → User Settings → API Access Keys → Create New API Key

**Required:** Read/write (do not check "Read-only")

**Token format:** starts with `u+`

**Common issues:**
- `Host not in allowlist` 403 → the script must be run locally (not from a remote server)
- Developer accounts may not have IP allowlist controls — this is expected, just run locally

---

## Jira API Token

**Where:** https://id.atlassian.com/manage-profile/security/api-tokens → Create API token

**Also needed:**
- Your Jira site URL: `https://your-org.atlassian.net`
- Your Jira login email
- Project key (e.g. `DEMO`) — create the project in Jira first

**Token format:** starts with `ATATT`

**Common issues:**
- `Host not in allowlist` 403 → run locally
- Wrong project key → check URL when in the project: `.../projects/XXXX/...`

---

## Slack Token

**Where:** https://api.slack.com/apps → Create New App → From scratch → OAuth & Permissions

**Required Bot Token Scopes:**
- `channels:write`
- `groups:write`
- `channels:read`

**Steps:**
1. Create app, add scopes above
2. Install to Workspace → Allow
3. Copy **Bot User OAuth Token** (starts with `xoxb-`)

**Token format:** starts with `xoxb-`

**Common issues:**
- `missing_scope` error → scopes weren't added before installing; add them and reinstall
- Free tier Slack → custom apps may not be available; create channels manually instead
- `Host not in allowlist` → run locally
