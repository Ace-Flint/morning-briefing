#!/usr/bin/env python3
"""
Flint Morning Briefing System
Sends daily 6am email to Ace with:
1. Business numbers from Gorilla Desk + manual input
2. Top 3 priorities
3. Personal reset (static core + dynamic)
"""

import json
import os
import requests
from datetime import datetime, date, timedelta
from agentmail import AgentMail

# --- Config ---
GD_API_KEY = "d01ad4f6f3eb8d05bfb855cbbd7e7ad5bc3fb3798934fb44c13cb5aa6b545a3bcd2a2b932b30c453"
GD_BASE = "https://api.gorilladesk.com/v1"
GD_HEADERS = {"Authorization": f"Bearer {GD_API_KEY}"}

AGENTMAIL_KEY = "am_us_e964cb9c01e691722de554350d50e985c40a930381f5dc0ca58c812dfcd35fe4"
FLINT_INBOX = "flintace@agentmail.to"
ACE_EMAIL = "Ace@shieldpesttn.com"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_CORE_FILE = os.path.join(SCRIPT_DIR, "static_core.json")
DAILY_NUMBERS_FILE = os.path.join(SCRIPT_DIR, "daily_numbers.json")
DYNAMIC_RESET_FILE = os.path.join(SCRIPT_DIR, "dynamic_reset.json")


def get_gd_customer_stats():
    """Pull customer data from Gorilla Desk API."""
    try:
        all_customers = []
        url = f"{GD_BASE}/customers"
        while url:
            resp = requests.get(url, headers=GD_HEADERS, params={"limit": 100})
            data = resp.json()
            all_customers.extend(data.get("data", []))
            url = data.get("next_page_url")

        active = [c for c in all_customers if c.get("state") == "active"]
        inactive = [c for c in all_customers if c.get("state") != "active"]

        # New this week
        week_ago = (datetime.utcnow() - timedelta(days=7)).isoformat()
        new_this_week = [
            c for c in active
            if c.get("created", "") >= week_ago
        ]

        return {
            "total_active": len(active),
            "total_inactive": len(inactive),
            "new_this_week": len(new_this_week),
            "total_customers": len(all_customers),
        }
    except Exception as e:
        return {"error": str(e)}


def load_daily_numbers():
    """Load manually-entered business numbers for today."""
    if not os.path.exists(DAILY_NUMBERS_FILE):
        return {
            "jobs_scheduled_today": "N/A",
            "expected_revenue_today": "N/A",
            "collections_unpaid_yesterday": "N/A",
            "wdi_count_week": "N/A",
            "route_gaps": "N/A",
            "tech_production_target": "N/A",
            "ar_collected_yesterday": "N/A",
            "note": "Update daily_numbers.json each evening"
        }
    with open(DAILY_NUMBERS_FILE) as f:
        return json.load(f)


def load_static_core():
    """Load the permanent personal reset core."""
    if not os.path.exists(STATIC_CORE_FILE):
        return [
            "Be calm under pressure",
            "Build, don't react",
            "Lead Shield — don't drown in it",
            "Protect your peace and energy",
            "Your kids are watching how you handle hard days",
            "2Ace1Life is real — keep building toward it"
        ]
    with open(STATIC_CORE_FILE) as f:
        return json.load(f).get("reminders", [])


def load_dynamic_reset():
    """Load today's dynamic personal reset (set nightly)."""
    if not os.path.exists(DYNAMIC_RESET_FILE):
        return {
            "emotional_focus": "Stay steady — you've handled harder days than this",
            "avoid": "Reacting emotionally to things you can't control today",
            "attack": "One collections call before noon",
            "workout": "30 minutes — your call",
            "personal": "Check in with someone who matters tonight"
        }
    with open(DYNAMIC_RESET_FILE) as f:
        return json.load(f)


def generate_priorities(numbers, customer_stats):
    """Generate top 3 priorities based on current data."""
    priorities = []

    # Collections pressure
    unpaid = numbers.get("collections_unpaid_yesterday", "N/A")
    if unpaid != "N/A":
        priorities.append(f"Chase collections — ${unpaid} unpaid from yesterday")

    # Route gaps
    gaps = numbers.get("route_gaps", "N/A")
    if gaps != "N/A" and gaps not in ("0", "None", "N/A"):
        priorities.append(f"Fill {gaps} open route spots before day starts")

    # WDI
    wdi = numbers.get("wdi_count_week", "N/A")
    if wdi != "N/A":
        priorities.append(f"WDI pipeline: {wdi} this week — call 2 real estate offices")

    # Fallback priorities
    if len(priorities) < 3:
        defaults = [
            "Review unpaid balances over 30 days",
            "Check technician job close-out from yesterday",
            "One team improvement action — training, feedback, or accountability"
        ]
        for d in defaults:
            if len(priorities) >= 3:
                break
            priorities.append(d)

    return priorities[:3]


def build_email(today, customer_stats, numbers, priorities, static_core, dynamic):
    """Build the full email body."""
    day_str = today.strftime("%A, %B %d")

    lines = []
    lines.append(f"FLINT MORNING BRIEFING — {day_str}")
    lines.append("=" * 50)
    lines.append("")

    # Section 1: Critical Numbers
    lines.append("SECTION 1: TODAY'S CRITICAL NUMBERS")
    lines.append("-" * 35)
    lines.append(f"Jobs scheduled today:        {numbers.get('jobs_scheduled_today', 'N/A')}")
    lines.append(f"Expected revenue today:      ${numbers.get('expected_revenue_today', 'N/A')}")
    lines.append(f"Collections unpaid (ytd):    ${numbers.get('collections_unpaid_yesterday', 'N/A')}")
    lines.append(f"WDI count this week:         {numbers.get('wdi_count_week', 'N/A')}")
    lines.append(f"Route gaps / open spots:     {numbers.get('route_gaps', 'N/A')}")
    lines.append(f"Tech production target:      ${numbers.get('tech_production_target', 'N/A')}")
    lines.append(f"AR collected yesterday:      ${numbers.get('ar_collected_yesterday', 'N/A')}")
    lines.append("")
    lines.append(f"Active customers:            {customer_stats.get('total_active', 'N/A')}")
    lines.append(f"New customers this week:     {customer_stats.get('new_this_week', 'N/A')}")
    lines.append("")

    # Section 2: Top 3 Priorities
    lines.append("SECTION 2: TOP 3 PRIORITIES TODAY")
    lines.append("-" * 35)
    for i, p in enumerate(priorities, 1):
        lines.append(f"{i}. {p}")
    lines.append("")

    # Section 3: Personal Reset
    lines.append("SECTION 3: PERSONAL RESET")
    lines.append("-" * 35)
    lines.append("")
    lines.append("YOUR FOUNDATION:")
    for reminder in static_core:
        lines.append(f"  - {reminder}")
    lines.append("")
    lines.append("TODAY:")
    lines.append(f"  Emotional focus:  {dynamic.get('emotional_focus', '')}")
    lines.append(f"  Avoid:            {dynamic.get('avoid', '')}")
    lines.append(f"  Attack:           {dynamic.get('attack', '')}")
    lines.append(f"  Workout:          {dynamic.get('workout', '')}")
    lines.append(f"  Personal:         {dynamic.get('personal', '')}")
    lines.append("")
    lines.append("=" * 50)
    lines.append("Built by Flint — flintace@agentmail.to")

    return "\n".join(lines)


def send_briefing():
    today = date.today()

    print(f"[Flint] Building morning briefing for {today}...")

    customer_stats = get_gd_customer_stats()
    print(f"[Flint] Customer stats: {customer_stats}")

    numbers = load_daily_numbers()
    static_core = load_static_core()
    dynamic = load_dynamic_reset()
    priorities = generate_priorities(numbers, customer_stats)

    body = build_email(today, customer_stats, numbers, priorities, static_core, dynamic)

    subject = f"Flint Briefing — {today.strftime('%A %b %d')}"

    client = AgentMail(api_key=AGENTMAIL_KEY)
    client.inboxes.messages.send(
        FLINT_INBOX,
        to=[ACE_EMAIL],
        subject=subject,
        text=body
    )

    print(f"[Flint] Briefing sent to {ACE_EMAIL}")
    print(f"\n--- PREVIEW ---\n{body}")


if __name__ == "__main__":
    send_briefing()
