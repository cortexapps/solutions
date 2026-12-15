#!/usr/bin/env python3
"""
pagerduty_scaffold.py

Creates a PagerDuty escalation policy per team + one service per repo,
mapped to the GitHub org structure created by github_scaffold.py.

Usage:
    pip install requests
    python3 pagerduty_scaffold.py

Set your API key in the PD_TOKEN variable below (or pass as env var).
"""

import os
import sys
import requests
import json

# ── Config ───────────────────────────────────────────────────────────────────

PD_TOKEN = os.environ.get("PD_TOKEN", "YOUR_API_KEY_HERE")
FROM_EMAIL = os.environ.get("PD_EMAIL", "your-email@example.com")  # required by PD API
GH_ORG = os.environ.get("GH_ORG", "")  # optional: your demo GitHub org, used in links

BASE_URL = "https://api.pagerduty.com"
HEADERS = {
    "Authorization": f"Token token={PD_TOKEN}",
    "Accept": "application/vnd.pagerduty+json;version=2",
    "Content-Type": "application/json",
    "From": FROM_EMAIL,
}

# ── Repo → team mapping ───────────────────────────────────────────────────────

REPOS = [
    ("api-gateway",        "Platform",  "Go"),
    ("auth-svc",       "Platform",  "Node"),
    ("infra-platform",     "Platform",  "HCL"),
    ("notification-svc",   "Platform",  "Python"),
    ("config-service",     "Platform",  "Go"),
    ("orders",      "Commerce",  "Java"),
    ("inventory-svc",      "Commerce",  "Java"),
    ("payment-service",    "Commerce",  "Node"),
    ("product-catalog",    "Commerce",  "Python"),
    ("cart-service",       "Commerce",  "Go"),
    ("analytics", "Data",      "Python"),
    ("data-warehouse",     "Data",      "SQL"),
    ("ml-feature-store",   "Data",      "Python"),
    ("event-streaming",    "Data",      "Java"),
    ("ios-mobile",            "Mobile",    "Swift"),
    ("android-app",        "Mobile",    "Kotlin"),
    ("mobile-bff",         "Mobile",    "Node"),
    ("push-service",       "Mobile",    "Go"),
]

TEAMS = ["Platform", "Commerce", "Data", "Mobile"]

# ── Helpers ───────────────────────────────────────────────────────────────────

def pd_get(path):
    r = requests.get(f"{BASE_URL}{path}", headers=HEADERS)
    r.raise_for_status()
    return r.json()

def pd_post(path, payload):
    r = requests.post(f"{BASE_URL}{path}", headers=HEADERS, json=payload)
    if r.status_code not in (200, 201):
        print(f"  ERROR {r.status_code}: {r.text[:200]}")
        return None
    return r.json()

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Verify auth
    print("🔑  Verifying API key...")
    try:
        me = pd_get("/users/me")
        print(f"    Authenticated as: {me['user']['email']}\n")
    except Exception as e:
        print(f"    Auth failed: {e}")
        sys.exit(1)

    # Get existing default escalation policy (every PD account has one)
    print("📋  Fetching escalation policies...")
    eps = pd_get("/escalation_policies?limit=100")
    existing_eps = {ep["name"]: ep["id"] for ep in eps["escalation_policies"]}
    print(f"    Found {len(existing_eps)} existing policies\n")

    # Create one escalation policy per team (skip if already exists)
    team_ep_ids = {}
    print("🔧  Creating escalation policies (one per team)...")
    for team in TEAMS:
        ep_name = f"{team} On-call"
        if ep_name in existing_eps:
            team_ep_ids[team] = existing_eps[ep_name]
            print(f"    {ep_name:25s} already exists ✓")
            continue

        payload = {
            "escalation_policy": {
                "type": "escalation_policy",
                "name": ep_name,
                "description": f"On-call escalation policy for the {team} team",
                "num_loops": 2,
                "escalation_rules": [
                    {
                        "escalation_delay_in_minutes": 30,
                        "targets": [
                            {
                                # Assign to the authenticated user as a placeholder
                                "id": me["user"]["id"],
                                "type": "user_reference",
                            }
                        ],
                    }
                ],
            }
        }
        result = pd_post("/escalation_policies", payload)
        if result:
            ep_id = result["escalation_policy"]["id"]
            team_ep_ids[team] = ep_id
            print(f"    {ep_name:25s} created ✓  (id: {ep_id})")

    print()

    # Get existing services to avoid duplicates
    print("🔍  Fetching existing services...")
    all_services = []
    offset = 0
    while True:
        resp = pd_get(f"/services?limit=100&offset={offset}")
        all_services.extend(resp["services"])
        if not resp.get("more"):
            break
        offset += 100
    existing_services = {s["name"] for s in all_services}
    print(f"    Found {len(existing_services)} existing services\n")

    # Create one service per repo
    print("🚀  Creating services (one per repo)...")
    ok = 0
    failed = []

    for name, team, lang in REPOS:
        svc_name = name  # service name matches repo name
        if svc_name in existing_services:
            print(f"    {name:26s} already exists ✓")
            ok += 1
            continue

        ep_id = team_ep_ids.get(team)
        if not ep_id:
            print(f"    {name:26s} ✗ no escalation policy for {team}")
            failed.append(name)
            continue

        payload = {
            "service": {
                "type": "service",
                "name": svc_name,
                "description": f"{lang} service · {team} team" + (f" · github.com/{GH_ORG}/{name}" if GH_ORG else ""),
                "escalation_policy": {
                    "id": ep_id,
                    "type": "escalation_policy_reference",
                },
                "alert_creation": "create_alerts_and_incidents",
                "incident_urgency_rule": {
                    "type": "constant",
                    "urgency": "high",
                },
            }
        }
        result = pd_post("/services", payload)
        if result:
            svc_id = result["service"]["id"]
            print(f"    {name:26s} ✓  (id: {svc_id}, team: {team})")
            ok += 1
        else:
            failed.append(name)

    # Summary
    print(f"\n{'✅' if not failed else '⚠️ '}  {ok}/{len(REPOS)} services created")
    if failed:
        print(f"   Failed: {', '.join(failed)}")

    print(f"\n🔗  https://app.pagerduty.com/services\n")

    # Print mapping for Cortex integration
    print("📋  Service name → team mapping (for Cortex catalog YAML):")
    print("-" * 50)
    for name, team, lang in REPOS:
        print(f"  {name:26s} → {team}")


if __name__ == "__main__":
    main()
