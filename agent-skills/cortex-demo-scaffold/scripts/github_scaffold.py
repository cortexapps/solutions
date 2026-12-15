#!/usr/bin/env python3
"""
github_scaffold.py

Creates 18 microservice repos in a GitHub org, scaffolds them with
CI/deploy workflows, CODEOWNERS, and project skeletons, then creates
4 GitHub teams with repo assignments.

Usage:
    GH_TOKEN=ghp_xxx GH_ORG=your-org python3 github_scaffold.py
"""

import os
import sys
import time
import json
import subprocess
import tempfile
import shutil
import requests

GH_TOKEN = os.environ.get("GH_TOKEN", "")
GH_ORG   = os.environ.get("GH_ORG", "")

if not GH_TOKEN or not GH_ORG:
    print("Error: GH_TOKEN and GH_ORG environment variables are required.")
    sys.exit(1)

HEADERS = {
    "Authorization": f"token {GH_TOKEN}",
    "Accept": "application/vnd.github.v3+json",
    "Content-Type": "application/json",
}

REPOS = [
    ("api-gateway",        "Platform",  "Go",     "Ingress routing and load balancing gateway"),
    ("auth-service",       "Platform",  "Node",   "JWT and OAuth2 authentication service"),
    ("infra-platform",     "Platform",  "HCL",    "Terraform infrastructure-as-code for all envs"),
    ("notification-svc",   "Platform",  "Python", "Email and SMS notification delivery service"),
    ("config-service",     "Platform",  "Go",     "Feature flags and runtime configuration service"),
    ("order-service",      "Commerce",  "Java",   "Order lifecycle management service"),
    ("inventory-svc",      "Commerce",  "Java",   "Stock and inventory management service"),
    ("payment-service",    "Commerce",  "Node",   "Payment processing via Stripe and Adyen"),
    ("product-catalog",    "Commerce",  "Python", "Product listings and catalog management"),
    ("cart-service",       "Commerce",  "Go",     "Shopping cart and session state service"),
    ("analytics-pipeline", "Data",      "Python", "Spark/dbt-based analytics pipeline"),
    ("data-warehouse",     "Data",      "SQL",    "Snowflake data warehouse models and migrations"),
    ("ml-feature-store",   "Data",      "Python", "Feature engineering and ML feature store"),
    ("event-streaming",    "Data",      "Java",   "Kafka-based event streaming and bus service"),
    ("ios-app",            "Mobile",    "Swift",  "iOS customer-facing mobile application"),
    ("android-app",        "Mobile",    "Kotlin", "Android customer-facing mobile application"),
    ("mobile-bff",         "Mobile",    "Node",   "Backend-for-frontend layer for mobile clients"),
    ("push-service",       "Mobile",    "Go",     "Push notification delivery via APNs and FCM"),
]

TEAMS = [
    ("platform-team",  "platform",  ["api-gateway","auth-service","infra-platform","notification-svc","config-service"]),
    ("commerce-team",  "commerce",  ["order-service","inventory-svc","payment-service","product-catalog","cart-service"]),
    ("data-team",      "data",      ["analytics-pipeline","data-warehouse","ml-feature-store","event-streaming"]),
    ("mobile-team",    "mobile",    ["ios-app","android-app","mobile-bff","push-service"]),
]

GH_USER = requests.get("https://api.github.com/user", headers=HEADERS).json()["login"]


def create_repo(name, desc):
    r = requests.post(f"https://api.github.com/orgs/{GH_ORG}/repos", headers=HEADERS,
                     json={"name": name, "description": desc, "private": False,
                           "auto_init": True, "has_issues": True, "has_projects": False, "has_wiki": False})
    return r.status_code in (201, 422)


def scaffold_repo(name, team, lang, desc):
    workdir = tempfile.mkdtemp()
    try:
        subprocess.run(["git", "clone", "--quiet",
                       f"https://oauth2:{GH_TOKEN}@github.com/{GH_ORG}/{name}.git",
                       workdir], check=True, capture_output=True)

        os.makedirs(f"{workdir}/.github/workflows", exist_ok=True)
        os.makedirs(f"{workdir}/docs", exist_ok=True)

        # README
        with open(f"{workdir}/README.md", "w") as f:
            f.write(f"# {name}\n\n> {desc}\n\n**Team:** {team} | **Language:** {lang}\n")

        # CI workflow
        with open(f"{workdir}/.github/workflows/ci.yml", "w") as f:
            f.write(f"name: CI\n\non:\n  push:\n    branches: [main, staging]\n  pull_request:\n    branches: [main]\n\njobs:\n  ci:\n    name: Lint · Test · Build\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - name: Build and test\n        run: echo \"CI for {name} ({lang})\"\n")

        # Deploy workflow
        with open(f"{workdir}/.github/workflows/deploy.yml", "w") as f:
            f.write(f"""name: Deploy

on:
  push:
    branches: [main, staging]
  workflow_dispatch:
    inputs:
      environment:
        description: Target environment
        required: true
        default: staging
        type: choice
        options: [staging, production]

env:
  DEPLOY_ENV: ${{{{ github.ref_name == 'main' && 'production' || 'staging' }}}}

jobs:
  deploy:
    name: Deploy to ${{{{ env.DEPLOY_ENV }}}}
    runs-on: ubuntu-latest
    environment: ${{{{ env.DEPLOY_ENV }}}}
    steps:
      - uses: actions/checkout@v4
      - name: Deploy {name}
        run: echo "Deploying {name} to ${{{{ env.DEPLOY_ENV }}}}"
      - name: Notify Cortex
        run: |
          curl -s -X POST https://api.getcortexapp.com/api/v1/catalog/{name}/deploys \\
            -H "Authorization: Bearer ${{{{ secrets.CORTEX_API_KEY }}}}" \\
            -H "Content-Type: application/json" \\
            -d '{{"environment":"${{{{ env.DEPLOY_ENV }}}}","sha":"${{{{ github.sha }}}}","deployer":"${{{{ github.actor }}}}"}}'
      - name: Slack on failure
        if: failure()
        uses: slackapi/slack-github-action@v1
        with:
          payload: |
            {{"text":":red_circle: *{name}* deploy to *${{{{ env.DEPLOY_ENV }}}}* failed"}}
        env:
          SLACK_WEBHOOK_URL: ${{{{ secrets.SLACK_DEPLOY_WEBHOOK }}}}
""")

        # CODEOWNERS
        with open(f"{workdir}/CODEOWNERS", "w") as f:
            f.write(f"* @{GH_ORG}/{team.lower()}-team\n")

        # .env.example
        with open(f"{workdir}/.env.example", "w") as f:
            f.write("APP_ENV=development\nLOG_LEVEL=debug\nPORT=8080\nDATABASE_URL=postgresql://localhost:5432/dev\n")

        # docs/architecture.md
        with open(f"{workdir}/docs/architecture.md", "w") as f:
            f.write(f"# {name} — Architecture\n\n**Team:** {team} | **Language:** {lang}\n\nDiagrams coming soon.\n")

        subprocess.run(["git", "add", "-A"], cwd=workdir, check=True, capture_output=True)
        subprocess.run(["git", "commit", "--quiet", "-m",
                       f"chore: scaffold {name}\n\nAdd CI/deploy workflows, CODEOWNERS, and project structure."],
                      cwd=workdir, check=True, capture_output=True)
        result = subprocess.run(["git", "push", "--quiet",
                                f"https://oauth2:{GH_TOKEN}@github.com/{GH_ORG}/{name}.git", "main"],
                               cwd=workdir, capture_output=True)
        if result.returncode != 0:
            print(f"    push error: {result.stderr.decode(errors='replace').replace(GH_TOKEN, '***').strip()}")
        return result.returncode == 0
    except Exception as e:
        print(f"    error: {str(e).replace(GH_TOKEN, '***')}")
        return False
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def create_teams():
    for slug, _, repos in TEAMS:
        r = requests.post(f"https://api.github.com/orgs/{GH_ORG}/teams", headers=HEADERS,
                         json={"name": slug, "privacy": "closed"})
        if r.status_code not in (201, 422):
            print(f"  ✗ {slug}: {r.status_code}")
            continue
        print(f"  ✓ {slug}")

        requests.put(f"https://api.github.com/orgs/{GH_ORG}/teams/{slug}/memberships/{GH_USER}",
                    headers=HEADERS, json={"role": "maintainer"})

        for repo in repos:
            requests.put(f"https://api.github.com/orgs/{GH_ORG}/teams/{slug}/repos/{GH_ORG}/{repo}",
                        headers=HEADERS, json={"permission": "push"})
        time.sleep(0.3)


def main():
    print("🔑  Verifying GitHub token...")
    r = requests.get("https://api.github.com/user", headers=HEADERS)
    if r.status_code != 200:
        print(f"    Auth failed: {r.status_code}")
        sys.exit(1)
    print(f"    Authenticated as: {r.json()['login']}\n")

    # Check scopes
    scopes = requests.get("https://api.github.com/user", headers=HEADERS).headers.get("x-oauth-scopes", "")
    if "workflow" not in scopes:
        print("    ⚠️  Warning: 'workflow' scope missing — needed to push .github/workflows files")
        print("    Add it at https://github.com/settings/tokens then rerun.\n")
        sys.exit(1)

    print(f"📦  Creating {len(REPOS)} repos in {GH_ORG}...\n")
    for name, team, lang, desc in REPOS:
        print(f"  {name:26s} ({lang:7s}) ...", end=" ", flush=True)
        if create_repo(name, desc):
            time.sleep(1)
            if scaffold_repo(name, team, lang, desc):
                print("✓")
            else:
                print("✗ scaffold failed")
        else:
            print("✗ create failed")
        time.sleep(0.5)

    print(f"\n👥  Creating GitHub teams...\n")
    create_teams()

    print(f"\n✅  GitHub setup complete")
    print(f"🔗  https://github.com/orgs/{GH_ORG}/repositories\n")


if __name__ == "__main__":
    main()
