#!/usr/bin/env python3
"""
slack_scaffold.py

Creates Slack channels for all 18 demo repos + 4 team channels.

Channels created:
  - One per repo:  #api-gateway, #auth-svc, etc.
  - One per team:  #platform, #commerce, #data, #mobile

Usage:
    pip install requests
    python3 slack_scaffold.py
"""

import os
import sys
import time
import requests

# ── Config ────────────────────────────────────────────────────────────────────

SLACK_TOKEN = os.environ.get("SLACK_TOKEN", "YOUR_SLACK_TOKEN_HERE")
GH_ORG = os.environ.get("GH_ORG", "")  # optional: your demo GitHub org, used in links

HEADERS = {
    "Authorization": f"Bearer {SLACK_TOKEN}",
    "Content-Type": "application/json",
}

# ── Channel definitions ───────────────────────────────────────────────────────

TEAM_CHANNELS = [
    ("platform",  "Platform team — api-gateway, auth-service, infra-platform, notification-svc, config-service"),
    ("commerce",  "Commerce team — order-service, inventory-svc, payment-service, product-catalog, cart-service"),
    ("data",      "Data team — analytics-pipeline, data-warehouse, ml-feature-store, event-streaming"),
    ("mobile",    "Mobile team — ios-app, android-app, mobile-bff, push-service"),
]

REPO_CHANNELS = [
    ("api-gateway",        "Platform",  "Ingress routing and load balancing gateway"),
    ("auth-svc",       "Platform",  "JWT and OAuth2 authentication service"),
    ("infra-platform",     "Platform",  "Terraform infrastructure-as-code for all envs"),
    ("notification-svc",   "Platform",  "Email and SMS notification delivery service"),
    ("config-service",     "Platform",  "Feature flags and runtime configuration service"),
    ("orders",      "Commerce",  "Order lifecycle management service"),
    ("inventory-svc",      "Commerce",  "Stock and inventory management service"),
    ("payment-service",    "Commerce",  "Payment processing via Stripe and Adyen"),
    ("product-catalog",    "Commerce",  "Product listings and catalog management"),
    ("cart-service",       "Commerce",  "Shopping cart and session state service"),
    ("analytics", "Data",      "Spark/dbt-based analytics pipeline"),
    ("data-warehouse",     "Data",      "Snowflake data warehouse models and migrations"),
    ("ml-feature-store",   "Data",      "Feature engineering and ML feature store"),
    ("event-streaming",    "Data",      "Kafka-based event streaming and bus service"),
    ("ios-mobile",            "Mobile",    "iOS customer-facing mobile application"),
    ("android-app",        "Mobile",    "Android customer-facing mobile application"),
    ("mobile-bff",         "Mobile",    "Backend-for-frontend layer for mobile clients"),
    ("push-service",       "Mobile",    "Push notification delivery via APNs and FCM"),
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def create_channel(name, is_private=False):
    """Create a channel. Returns (channel_id, status) where status is
    'created', 'exists', or 'failed'."""
    r = requests.post(
        "https://slack.com/api/conversations.create",
        headers=HEADERS,
        json={"name": name, "is_private": is_private},
    )
    data = r.json()
    if data.get("ok"):
        return data["channel"]["id"], "created"
    elif data.get("error") == "name_taken":
        print(f"      (name taken, looking up existing...)", end=" ")

        # Already exists — look it up
        r2 = requests.get(
            "https://slack.com/api/conversations.list",
            headers=HEADERS,
            params={"exclude_archived": True, "limit": 1000},
        )
        for ch in r2.json().get("channels", []):
            if ch["name"] == name:
                return ch["id"], "exists"
        return None, "exists"
    else:
        return None, f"failed: {data.get('error', 'unknown')}"


def set_topic(channel_id, topic):
    requests.post(
        "https://slack.com/api/conversations.setTopic",
        headers=HEADERS,
        json={"channel": channel_id, "topic": topic},
    )


def set_purpose(channel_id, purpose):
    requests.post(
        "https://slack.com/api/conversations.setPurpose",
        headers=HEADERS,
        json={"channel": channel_id, "purpose": purpose},
    )

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Verify token
    print("🔑  Verifying Slack token...")
    r = requests.post("https://slack.com/api/auth.test", headers=HEADERS)
    data = r.json()
    if not data.get("ok"):
        print(f"    Auth failed: {data.get('error')}")
        sys.exit(1)
    print(f"    Workspace: {data['team']}")
    print(f"    User:      {data['user']}\n")

    ok = 0
    failed = []

    # Team channels
    print("👥  Creating team channels...\n")
    for name, purpose in TEAM_CHANNELS:
        channel_id, status = create_channel(name)
        icon = "✓" if status in ("created", "exists") else "✗"
        suffix = " (already existed)" if status == "exists" else ""
        print(f"  {icon} #{name:20s} {suffix if status == 'exists' else ''}")
        if channel_id:
            set_purpose(channel_id, purpose)
            set_topic(channel_id, purpose)
            ok += 1
        else:
            failed.append(name)
        time.sleep(0.5)

    print()

    # Repo channels
    print("📦  Creating repo channels...\n")
    for name, team, desc in REPO_CHANNELS:
        channel_id, status = create_channel(name)
        icon = "✓" if status in ("created", "exists") else "✗"
        suffix = " (already existed)" if status == "exists" else ""
        print(f"  {icon} #{name:26s} [{team}]{suffix}")
        if channel_id:
            set_purpose(channel_id, f"{desc} | Team: {team}" + (f" | github.com/{GH_ORG}/{name}" if GH_ORG else ""))
            set_topic(channel_id, f"{desc} · {team} team")
            ok += 1
        else:
            failed.append(name)
        time.sleep(0.5)

    # Summary
    total = len(TEAM_CHANNELS) + len(REPO_CHANNELS)
    print(f"\n{'✅' if not failed else '⚠️'}  {ok}/{total} channels created")
    if failed:
        print(f"   Failed: {', '.join(failed)}")
    print()


if __name__ == "__main__":
    main()
