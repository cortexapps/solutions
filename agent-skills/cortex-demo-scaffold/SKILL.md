---
name: cortex-demo-scaffold
description: >
  Sets up a complete Cortex demo environment from scratch — creates a GitHub org with 18
  microservice repos, PagerDuty services, Jira issues, Slack channels, and GitHub teams,
  all wired together to showcase Cortex's catalog, scorecards, and on-call features.
  Use this skill whenever someone asks to set up a Cortex demo, sandbox, or POV environment,
  wants to scaffold repos for a Cortex trial, or needs to create demo data across GitHub,
  PagerDuty, Jira, and Slack. Also trigger for phrases like "set up my demo env",
  "create the sandbox", "build the Cortex demo", or "scaffold the demo repos".
---

# Cortex Demo Scaffold Skill

This skill walks the user through a complete end-to-end Cortex demo environment setup.
Your job is to do as much work as possible — the user should only need to provide credentials
and confirm a few things. Everything else runs automatically.

Read `references/demo-structure.md` for the full repo/team/mismatch structure.
Read `references/credentials-guide.md` when the user needs help finding or generating any credential.

---

## How this skill runs

This skill is designed to run in **Claude Code in the browser** (app.claude.ai).

| Phase | Where it runs | How |
|---|---|---|
| GitHub | Claude Code (this session) | Claude runs the script directly via bash |
| PagerDuty | User's local Terminal | Claude generates the exact command to paste |
| Jira | User's local Terminal | Claude generates the exact command to paste |
| Slack | User's local Terminal (or manual) | Claude generates the exact command to paste |

**Why the split:** PagerDuty, Jira, and Slack block requests from Anthropic's server IPs.
GitHub does not. So Claude handles GitHub entirely, then hands off clean single-line commands
for the user to run locally for the other three.

---

## What gets created

- **18 GitHub repos** across 4 teams (Platform, Commerce, Data, Mobile)
- **4 GitHub teams** with repo assignments
- **18 PagerDuty services** + 4 escalation policies
- **32 Jira issues** (bugs + stories across all services)
- **22 Slack channels** (18 repo + 4 team)
- **4 intentional naming mismatches** across PD/Jira/Slack vs GitHub (for Cortex reconciliation demo)

---

## Setup flow

Work through phases in order. Complete each fully before moving on.
Collect only the credentials needed for the current phase — don't ask for everything upfront.

---

### Phase 0 — Prerequisites check

Before anything else, verify the environment has what's needed to run the GitHub phase:

```bash
python3 --version
git --version
pip install requests 2>/dev/null || pip3 install requests 2>/dev/null || python3 -m pip install requests
```

If git is missing, stop and tell the user: this environment needs git to scaffold repos.
Python and pip are pre-installed in Claude Code — they should be fine.

---

### Phase 1 — GitHub (runs here in Claude Code)

**Collect:**
- GitHub org name — ask if they have one, otherwise direct them to https://github.com/organizations/new
- GitHub PAT — needs scopes: `repo`, `admin:org`, `workflow`
  → https://github.com/settings/tokens → Generate new token (classic)
  → If unsure, walk them through it using `references/credentials-guide.md`

**Run the script directly:**

```bash
GH_TOKEN=<token> GH_ORG=<org-name> python3 scripts/github_scaffold.py
```

**What it does:** Creates all 18 repos, scaffolds each with CI/deploy workflows + CODEOWNERS,
creates 4 GitHub teams, assigns repos, adds the token owner as maintainer.

**Expected:** `18/18 repos scaffolded` + team confirmations.

**Common issues:**
- Missing `workflow` scope → script warns and exits; tell user to edit token at github.com/settings/tokens, check `workflow`, save, and paste the same token again
- SSO-protected org → user needs to click "Authorize" next to the org at github.com/settings/tokens

Do not move to Phase 2 until GitHub shows 18/18.

---

### Phase 2 — PagerDuty (runs in user's local Terminal)

**Collect:**
- PagerDuty API key (read/write) → Profile → User Settings → API Access Keys
- PagerDuty account email

**Tell the user:** "Open a Terminal on your Mac/PC and run this:"

Generate and display the exact command with their credentials filled in:

```bash
cd ~/Downloads && python3 -m venv demo-env && source demo-env/bin/activate && pip install requests -q && curl -s -o pagerduty_scaffold.py https://raw.githubusercontent.com/cortexapps/solutions/master/agent-skills/cortex-demo-scaffold/scripts/pagerduty_scaffold.py && PD_TOKEN=<their-token> PD_EMAIL=<their-email> GH_ORG=<org-name> python3 pagerduty_scaffold.py
```

**Better approach — write the script to a file they can download:**
Save `scripts/pagerduty_scaffold.py` content to the outputs directory and present it,
then give them the clean run command:

```bash
PD_TOKEN=<token> PD_EMAIL=<email> GH_ORG=<org-name> python3 pagerduty_scaffold.py
```

**What it does:** Creates 4 escalation policies + 18 services (with 4 intentional name mismatches).

**Expected:** `18/18 services created`

**Common issues:**
- `Host not in allowlist` → this is expected; confirm they are running it locally not from a server
- Auth fails → wrong key type; needs User API key not OAuth token

---

### Phase 3 — Jira (runs in user's local Terminal)

**Collect:**
- Jira site URL (`https://your-org.atlassian.net`)
- Jira login email
- Jira API token → https://id.atlassian.com/manage-profile/security/api-tokens
- Project key → ask them to create a project in Jira first; key is in the URL

**Present `scripts/jira_scaffold.py` as a download, then give the exact run command:**

```bash
JIRA_URL=<url> JIRA_EMAIL=<email> JIRA_TOKEN=<token> JIRA_PROJECT=<key> python3 jira_scaffold.py
```

**What it does:** Creates 32 bugs + stories across all 18 services.

**Expected:** `32/32 issues created`

**Common issues:**
- `Host not in allowlist` → run locally, this is expected
- Project not found → double-check key in Jira URL: `.../projects/XXXX/...`
- Issue type errors → script auto-detects and falls back; should handle this gracefully

---

### Phase 4 — Slack (runs in user's local Terminal, or manual)

**Option A — Scripted (preferred):**

User needs a Slack app with bot scopes: `channels:write`, `groups:write`, `channels:read`
→ https://api.slack.com/apps → Create New App → OAuth & Permissions → add scopes → Install → copy `xoxb-` token

**Present `scripts/slack_scaffold.py` as a download, then give the exact run command:**

```bash
SLACK_TOKEN=<token> GH_ORG=<org-name> python3 slack_scaffold.py
```

**Expected:** `22/22 channels created`

**Option B — Manual fallback** (free Slack or no app access):

Tell the user to create these channels manually in Slack (+ → Create channel):

Team channels: `platform`, `commerce`, `data`, `mobile`

Repo channels: `api-gateway`, `auth-svc`, `infra-platform`, `notification-svc`,
`config-service`, `orders`, `inventory-svc`, `payment-service`, `product-catalog`,
`cart-service`, `analytics`, `data-warehouse`, `ml-feature-store`, `event-streaming`,
`ios-mobile`, `android-app`, `mobile-bff`, `push-service`

Note: `auth-svc`, `orders`, `analytics`, `ios-mobile` are the intentional mismatches.

---

### Phase 5 — Summary and next steps

Once all phases are done, show a completion summary with links:

```
✅ GitHub     — https://github.com/orgs/{org}/repositories  (18 repos, 4 teams)
✅ PagerDuty  — https://app.pagerduty.com/services           (18 services)
✅ Jira       — https://{site}.atlassian.net/jira/...        (32 issues)
✅ Slack      — 22 channels created
```

Then tell them the next steps in Cortex:
1. **Connect integrations** — Settings → Integrations → GitHub, PagerDuty, Jira, Slack
2. **Let auto-discovery run** — Cortex maps services by name matching; the 4 mismatches will show as unmapped (great for the reconciliation demo story)
3. **Push cortex.yaml files** — adds explicit ownership, on-call, and tool links to each service (come back to this after integrations are connected)

---

## Handing off local scripts

For phases 2–4, the cleanest handoff is:
1. Give the user a downloadable copy of each script (`present_files` in Claude.ai), or the `curl` command for it from `https://raw.githubusercontent.com/cortexapps/solutions/master/agent-skills/cortex-demo-scaffold/scripts/`
2. Tell them exactly which folder to save it to (e.g. `~/Downloads`)
3. Give them the single-line command with their credentials filled in
4. Ask them to paste the output back so you can confirm success before moving on

---

## Error handling

- Scripts are safe to re-run — they skip already-created resources
- If a credential is wrong, show the relevant section from `references/credentials-guide.md`
- If a phase is partially complete, re-running with the same credentials will fill in the gaps
- No teardown script exists — to start over the user must manually delete resources in each tool

---

## Tone and pacing

- Do the work, don't describe it — run commands, present files, show results
- Give the user exactly one thing to do at a time
- Confirm success before moving to the next phase
- Diagnose failures before asking the user to retry
- Full setup should take under 20 minutes
