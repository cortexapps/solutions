#!/usr/bin/env python3
"""
jira_scaffold.py

Creates realistic demo Jira issues (bugs + features/tasks) across 18 services
in the demo org structure created by github_scaffold.py.

Usage:
    pip install requests
    python3 jira_scaffold.py
"""

import os
import sys
import requests
from requests.auth import HTTPBasicAuth
import json

# ── Config ────────────────────────────────────────────────────────────────────

JIRA_URL   = os.environ.get("JIRA_URL",    "https://your-org.atlassian.net")
EMAIL      = os.environ.get("JIRA_EMAIL",  "your-email@example.com")
API_TOKEN  = os.environ.get("JIRA_TOKEN",  "YOUR_API_TOKEN_HERE")
PROJECT    = os.environ.get("JIRA_PROJECT","DEMO")

AUTH    = HTTPBasicAuth(EMAIL, API_TOKEN)
HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}

# ── Issue definitions ─────────────────────────────────────────────────────────
# Mix of Bugs and Stories/Tasks spread across services and teams

ISSUES = [
    # ── Platform ──────────────────────────────────────────────────────────────
    {
        "summary": "api-gateway: intermittent 502s under high load",
        "type": "Bug", "priority": "High", "service": "api-gateway", "team": "Platform",
        "description": "Under sustained load above 5k RPS, the gateway returns 502 errors for ~2% of requests. Likely upstream timeout tuning issue. Observed in production during peak hours.",
        "labels": ["reliability", "api-gateway", "platform"],
    },
    {
        "summary": "api-gateway: add rate limiting per client ID",
        "type": "Story", "priority": "Medium", "service": "api-gateway", "team": "Platform",
        "description": "Implement per-client rate limiting at the gateway layer to prevent noisy neighbours from degrading service for other clients. Should support configurable limits via config-service.",
        "labels": ["feature", "api-gateway", "platform"],
    },
    {
        "summary": "auth-service: JWT refresh tokens not invalidated on logout",
        "type": "Bug", "priority": "High", "service": "auth-svc", "team": "Platform",
        "description": "When a user logs out, their refresh token remains valid until natural expiry. This is a security gap — refresh tokens should be added to a denylist on logout.",
        "labels": ["security", "auth-svc", "platform"],
    },
    {
        "summary": "auth-service: add OAuth2 PKCE support for mobile clients",
        "type": "Story", "priority": "Medium", "service": "auth-svc", "team": "Platform",
        "description": "Mobile clients (ios-app, android-app) need PKCE support to securely authenticate without a client secret. Implement the PKCE flow in the auth-service OAuth2 provider.",
        "labels": ["feature", "auth-svc", "mobile", "platform"],
    },
    {
        "summary": "infra-platform: S3 bucket versioning not enabled in prod",
        "type": "Bug", "priority": "Medium", "service": "infra-platform", "team": "Platform",
        "description": "Terraform state shows S3 buckets in production do not have versioning enabled. This is a compliance gap and increases risk of accidental data loss.",
        "labels": ["infrastructure", "compliance", "platform"],
    },
    {
        "summary": "infra-platform: migrate RDS instances to gp3 storage",
        "type": "Task", "priority": "Low", "service": "infra-platform", "team": "Platform",
        "description": "All RDS instances are still on gp2 storage. Migrating to gp3 will reduce storage costs by ~20% and improve IOPS baseline. Low-risk change.",
        "labels": ["cost-optimisation", "infrastructure", "platform"],
    },
    {
        "summary": "notification-svc: emails silently dropped when SES quota exceeded",
        "type": "Bug", "priority": "High", "service": "notification-svc", "team": "Platform",
        "description": "When the SES sending quota is exceeded, emails are silently dropped with no retry or dead-letter queue. Add proper error handling, retry with backoff, and DLQ for failed sends.",
        "labels": ["reliability", "notification-svc", "platform"],
    },
    {
        "summary": "notification-svc: add SMS delivery via Twilio",
        "type": "Story", "priority": "Medium", "service": "notification-svc", "team": "Platform",
        "description": "Customers have requested SMS notifications for order updates. Integrate Twilio as an SMS provider alongside the existing SES email channel. Should support per-user preference for channel.",
        "labels": ["feature", "notification-svc", "platform"],
    },
    {
        "summary": "config-service: feature flag changes not propagating within SLA",
        "type": "Bug", "priority": "Medium", "service": "config-service", "team": "Platform",
        "description": "Feature flag updates are taking up to 90 seconds to propagate to all service instances. The SLA is 30 seconds. Investigate cache TTL settings and push vs poll mechanism.",
        "labels": ["reliability", "config-service", "platform"],
    },

    # ── Commerce ───────────────────────────────────────────────────────────────
    {
        "summary": "order-service: duplicate orders created on payment retry",
        "type": "Bug", "priority": "Critical", "service": "orders", "team": "Commerce",
        "description": "When a payment times out and the client retries, a duplicate order is sometimes created. Idempotency key is not being checked correctly on the order creation endpoint. Customer-facing impact.",
        "labels": ["reliability", "orders", "commerce", "customer-impact"],
    },
    {
        "summary": "order-service: add order cancellation within 15-minute window",
        "type": "Story", "priority": "Medium", "service": "orders", "team": "Commerce",
        "description": "Allow customers to cancel an order within 15 minutes of placing it, before it enters the fulfilment pipeline. Requires new order state machine transition and notification trigger.",
        "labels": ["feature", "orders", "commerce"],
    },
    {
        "summary": "inventory-svc: stock levels go negative during flash sales",
        "type": "Bug", "priority": "High", "service": "inventory-svc", "team": "Commerce",
        "description": "During high-concurrency events (flash sales), the optimistic locking strategy fails and stock levels go negative. Need to investigate pessimistic locking or Redis-based atomic decrements.",
        "labels": ["reliability", "inventory-svc", "commerce", "customer-impact"],
    },
    {
        "summary": "inventory-svc: add low-stock webhook notifications",
        "type": "Story", "priority": "Low", "service": "inventory-svc", "team": "Commerce",
        "description": "Warehouse teams need webhook notifications when SKU stock drops below a configurable threshold. Implement a webhook publisher in inventory-svc with per-SKU threshold config.",
        "labels": ["feature", "inventory-svc", "commerce"],
    },
    {
        "summary": "payment-service: Stripe webhook signature validation failing intermittently",
        "type": "Bug", "priority": "High", "service": "payment-service", "team": "Commerce",
        "description": "Stripe webhook signature validation is failing for ~0.5% of events, causing them to be rejected. Suspected clock skew issue between our servers and Stripe's timestamp. Investigate NTP sync.",
        "labels": ["reliability", "payment-service", "commerce"],
    },
    {
        "summary": "payment-service: add Adyen as fallback payment processor",
        "type": "Story", "priority": "Medium", "service": "payment-service", "team": "Commerce",
        "description": "To reduce dependency on Stripe, implement Adyen as a fallback processor. When Stripe returns a 5xx or times out, automatically retry via Adyen. Requires new Adyen SDK integration.",
        "labels": ["feature", "payment-service", "commerce", "reliability"],
    },
    {
        "summary": "cart-service: abandoned cart sessions not expiring correctly",
        "type": "Bug", "priority": "Low", "service": "cart-service", "team": "Commerce",
        "description": "Cart sessions should expire after 24 hours of inactivity but Redis TTL is not being refreshed correctly on cart updates. Some sessions persist indefinitely, growing Redis memory usage.",
        "labels": ["reliability", "cart-service", "commerce"],
    },
    {
        "summary": "product-catalog: search returns stale results after price update",
        "type": "Bug", "priority": "Medium", "service": "product-catalog", "team": "Commerce",
        "description": "After a product price is updated, the search index takes up to 10 minutes to reflect the change. The Elasticsearch index refresh interval is set too high. Reduce to 1s for price fields.",
        "labels": ["reliability", "product-catalog", "commerce"],
    },

    # ── Data ───────────────────────────────────────────────────────────────────
    {
        "summary": "analytics-pipeline: daily job failing silently on schema drift",
        "type": "Bug", "priority": "High", "service": "analytics", "team": "Data",
        "description": "When upstream schema changes are deployed, the analytics pipeline fails silently — no alerts are fired and downstream dashboards show stale data. Add schema validation step at pipeline start.",
        "labels": ["reliability", "analytics", "data"],
    },
    {
        "summary": "analytics-pipeline: add real-time streaming mode for DORA metrics",
        "type": "Story", "priority": "Medium", "service": "analytics", "team": "Data",
        "description": "Engineering leadership wants DORA metrics (deployment frequency, lead time, MTTR, change failure rate) updated in near-real-time rather than daily. Add a streaming mode using Kafka events.",
        "labels": ["feature", "analytics", "data", "dora"],
    },
    {
        "summary": "data-warehouse: dbt model run time exceeding 4-hour SLA",
        "type": "Bug", "priority": "Medium", "service": "data-warehouse", "team": "Data",
        "description": "The nightly dbt full refresh is now taking 5.5 hours, breaching the 4-hour window before business hours. Need to identify and optimise the slowest models — likely the orders fact table.",
        "labels": ["performance", "data-warehouse", "data"],
    },
    {
        "summary": "ml-feature-store: feature values not versioned correctly on backfill",
        "type": "Bug", "priority": "High", "service": "ml-feature-store", "team": "Data",
        "description": "When running historical backfills, feature values are being written without correct point-in-time timestamps, causing training/serving skew in downstream ML models.",
        "labels": ["reliability", "ml-feature-store", "data"],
    },
    {
        "summary": "ml-feature-store: add feature sharing across teams",
        "type": "Story", "priority": "Medium", "service": "ml-feature-store", "team": "Data",
        "description": "Currently each team manages its own features in isolation. Build a feature discovery and sharing mechanism so the Commerce and Mobile teams can reuse features computed by the Data team.",
        "labels": ["feature", "ml-feature-store", "data"],
    },
    {
        "summary": "event-streaming: consumer lag alert threshold too low — false positives",
        "type": "Bug", "priority": "Low", "service": "event-streaming", "team": "Data",
        "description": "The Kafka consumer lag alert is firing on normal batch processing windows, generating false positive pages. Adjust alert threshold and add lag velocity metric to reduce noise.",
        "labels": ["reliability", "event-streaming", "data", "on-call"],
    },

    # ── Mobile ─────────────────────────────────────────────────────────────────
    {
        "summary": "ios-app: app crashes on launch for iOS 17.4 users",
        "type": "Bug", "priority": "Critical", "service": "ios-mobile", "team": "Mobile",
        "description": "After the iOS 17.4 update, approximately 8% of users are experiencing a crash on launch. Crash report points to a UIKit framework incompatibility in the navigation stack initialisation.",
        "labels": ["reliability", "ios-mobile", "mobile", "customer-impact"],
    },
    {
        "summary": "ios-app: implement biometric authentication",
        "type": "Story", "priority": "Medium", "service": "ios-mobile", "team": "Mobile",
        "description": "Add Face ID / Touch ID support as an alternative to PIN entry for returning users. Should use LocalAuthentication framework and fall back gracefully to PIN if biometrics unavailable.",
        "labels": ["feature", "ios-mobile", "mobile"],
    },
    {
        "summary": "android-app: ANR on checkout screen for low-end devices",
        "type": "Bug", "priority": "High", "service": "android-app", "team": "Mobile",
        "description": "Application Not Responding (ANR) errors are being reported on devices with less than 3GB RAM during checkout. Payment form validation is running on the main thread. Move to background coroutine.",
        "labels": ["performance", "android-app", "mobile", "customer-impact"],
    },
    {
        "summary": "android-app: add offline mode for product browsing",
        "type": "Story", "priority": "Low", "service": "android-app", "team": "Mobile",
        "description": "Allow users to browse recently viewed products and their cart while offline. Use Room database for local caching and sync changes when connectivity is restored.",
        "labels": ["feature", "android-app", "mobile"],
    },
    {
        "summary": "mobile-bff: p99 latency spiking to 4s on /cart endpoint",
        "type": "Bug", "priority": "High", "service": "mobile-bff", "team": "Mobile",
        "description": "The /cart endpoint in the mobile BFF is showing p99 latency of 4 seconds, well above the 500ms SLO. Likely caused by a sequential calls pattern to cart-service and product-catalog. Switch to parallel calls.",
        "labels": ["performance", "mobile-bff", "mobile"],
    },
    {
        "summary": "mobile-bff: add response field filtering to reduce payload size",
        "type": "Story", "priority": "Medium", "service": "mobile-bff", "team": "Mobile",
        "description": "Mobile clients are downloading full product objects when they only need a subset of fields. Implement GraphQL-style field selection or sparse fieldsets to reduce payload size by an estimated 60%.",
        "labels": ["feature", "mobile-bff", "mobile", "performance"],
    },
    {
        "summary": "push-service: APNs tokens not rotated after app reinstall",
        "type": "Bug", "priority": "Medium", "service": "push-service", "team": "Mobile",
        "description": "When a user reinstalls the app, the old APNs device token is not invalidated server-side. This causes push notification failures and inflates the invalid token count, risking APNs rate limiting.",
        "labels": ["reliability", "push-service", "mobile"],
    },
    {
        "summary": "push-service: add notification preference centre",
        "type": "Story", "priority": "Medium", "service": "push-service", "team": "Mobile",
        "description": "Users want granular control over which push notifications they receive (order updates, promotions, back-in-stock alerts). Build a preference centre API in push-service backed by the config-service.",
        "labels": ["feature", "push-service", "mobile"],
    },
]

PRIORITY_MAP = {
    "Critical": "1", "High": "2", "Medium": "3", "Low": "4"
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def jira_post(path, payload):
    r = requests.post(
        f"{JIRA_URL}/rest/api/3{path}",
        auth=AUTH, headers=HEADERS,
        json=payload
    )
    if r.status_code not in (200, 201):
        print(f"  ERROR {r.status_code}: {r.text[:200]}")
        return None
    return r.json()

def jira_get(path):
    r = requests.get(
        f"{JIRA_URL}/rest/api/3{path}",
        auth=AUTH, headers=HEADERS
    )
    r.raise_for_status()
    return r.json()

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("🔑  Verifying Jira credentials...")
    try:
        me = jira_get("/myself")
        print(f"    Authenticated as: {me['displayName']} ({me['emailAddress']})\n")
    except Exception as e:
        print(f"    Auth failed: {e}")
        sys.exit(1)

    # Verify project exists
    print(f"📋  Checking project {PROJECT}...")
    try:
        proj = jira_get(f"/project/{PROJECT}")
        print(f"    Found: {proj['name']} ({proj['key']})\n")
    except Exception as e:
        print(f"    Project {PROJECT} not found: {e}")
        sys.exit(1)

    # Get available issue types
    meta = jira_get(f"/issue/createmeta?projectKeys={PROJECT}&expand=projects.issuetypes")
    issue_types = {}
    for it in meta["projects"][0]["issuetypes"]:
        issue_types[it["name"]] = it["id"]
    print(f"    Available issue types: {list(issue_types.keys())}\n")

    # Map our type names to what's available
    def resolve_type(wanted):
        if wanted in issue_types:
            return wanted
        # fallbacks
        fallbacks = {
            "Story": ["Story", "Task", "User Story"],
            "Bug":   ["Bug", "Defect"],
            "Task":  ["Task", "Story"],
        }
        for candidate in fallbacks.get(wanted, []):
            if candidate in issue_types:
                return candidate
        return list(issue_types.keys())[0]

    # Create issues
    print(f"🚀  Creating {len(ISSUES)} issues in {PROJECT}...\n")
    ok, failed = 0, []

    for issue in ISSUES:
        itype = resolve_type(issue["type"])
        payload = {
            "fields": {
                "project":   {"key": PROJECT},
                "summary":   issue["summary"],
                "issuetype": {"name": itype},
                "priority":  {"id": PRIORITY_MAP.get(issue["priority"], "3")},
                "labels":    issue["labels"],
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": issue["description"]}]
                        },
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": f"Service: {issue['service']} | Team: {issue['team']}",
                                 "marks": [{"type": "em"}]}
                            ]
                        }
                    ]
                }
            }
        }

        result = jira_post("/issue", payload)
        if result:
            key = result["key"]
            icon = "🐛" if issue["type"] == "Bug" else "✨"
            print(f"  {icon} {key:12s} [{issue['priority']:8s}] {issue['summary'][:60]}")
            ok += 1
        else:
            print(f"  ✗ FAILED: {issue['summary'][:60]}")
            failed.append(issue["summary"])

    print(f"\n{'✅' if not failed else '⚠️'}  {ok}/{len(ISSUES)} issues created")
    if failed:
        for f in failed:
            print(f"   ✗ {f}")
    print(f"\n🔗  {JIRA_URL}/jira/software/projects/{PROJECT}/boards\n")


if __name__ == "__main__":
    main()
