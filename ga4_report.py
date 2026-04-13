"""
ga4_report.py
─────────────
Pull data from Google Analytics 4 and generate a traffic analysis report.

Usage:
    GA4_PROPERTY_ID=123456789 python3 ga4_report.py
    GA4_PROPERTY_ID=123456789 GA4_CREDENTIALS=path/to/key.json python3 ga4_report.py

Environment variables:
    GA4_PROPERTY_ID   — numeric GA4 property ID (required)
    GA4_CREDENTIALS   — path to service account JSON key (default: service_account.json)
    GA4_DAYS          — number of days to look back (default: 90)
"""

import os
import sys
import json
from datetime import datetime, timedelta

try:
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import (
        RunReportRequest,
        DateRange,
        Dimension,
        Metric,
        OrderBy,
    )
    from google.oauth2 import service_account
except ImportError:
    print("\n[ERROR] Missing dependencies. Run:\n")
    print("  pip install -r requirements.txt\n")
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────
PROPERTY_ID      = os.environ.get("GA4_PROPERTY_ID", "")
CREDENTIALS_FILE = os.environ.get("GA4_CREDENTIALS", "service_account.json")
DATE_RANGE_DAYS  = int(os.environ.get("GA4_DAYS", 90))
# ─────────────────────────────────────────────────────────────


def build_client():
    if not os.path.exists(CREDENTIALS_FILE):
        print(f"\n[ERROR] Credentials file not found: {CREDENTIALS_FILE}")
        print("  See README.md for setup instructions.\n")
        sys.exit(1)
    creds = service_account.Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/analytics.readonly"],
    )
    return BetaAnalyticsDataClient(credentials=creds)


def date_range():
    end   = datetime.today()
    start = end - timedelta(days=DATE_RANGE_DAYS)
    return DateRange(
        start_date=start.strftime("%Y-%m-%d"),
        end_date=end.strftime("%Y-%m-%d"),
    )


def run_report(client, dimensions, metrics, order_by=None, limit=20):
    req = RunReportRequest(
        property=f"properties/{PROPERTY_ID}",
        date_ranges=[date_range()],
        dimensions=[Dimension(name=d) for d in dimensions],
        metrics=[Metric(name=m) for m in metrics],
        limit=limit,
    )
    if order_by:
        req.order_bys = order_by
    return client.run_report(req)


def rows_to_list(response):
    dim_headers = [h.name for h in response.dimension_headers]
    met_headers = [h.name for h in response.metric_headers]
    results = []
    for row in response.rows:
        record = {}
        for i, d in enumerate(row.dimension_values):
            record[dim_headers[i]] = d.value
        for i, m in enumerate(row.metric_values):
            record[met_headers[i]] = m.value
        results.append(record)
    return results


# ── Report queries ────────────────────────────────────────────

def traffic_by_channel(client):
    return rows_to_list(run_report(
        client,
        dimensions=["sessionDefaultChannelGrouping"],
        metrics=["sessions", "totalUsers", "newUsers", "engagementRate", "bounceRate"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="sessions"), desc=True)],
    ))


def traffic_by_source_medium(client):
    return rows_to_list(run_report(
        client,
        dimensions=["sessionSource", "sessionMedium"],
        metrics=["sessions", "totalUsers", "engagementRate", "averageSessionDuration"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="sessions"), desc=True)],
        limit=25,
    ))


def top_pages(client):
    return rows_to_list(run_report(
        client,
        dimensions=["pagePath", "pageTitle"],
        metrics=["screenPageViews", "totalUsers", "averageSessionDuration", "bounceRate"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="screenPageViews"), desc=True)],
        limit=20,
    ))


def device_breakdown(client):
    return rows_to_list(run_report(
        client,
        dimensions=["deviceCategory"],
        metrics=["sessions", "totalUsers", "engagementRate", "bounceRate"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="sessions"), desc=True)],
    ))


def geo_breakdown(client):
    return rows_to_list(run_report(
        client,
        dimensions=["country"],
        metrics=["sessions", "totalUsers", "engagementRate"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="sessions"), desc=True)],
        limit=15,
    ))


def user_retention(client):
    return rows_to_list(run_report(
        client,
        dimensions=["newVsReturning"],
        metrics=["sessions", "totalUsers", "engagementRate", "averageSessionDuration"],
    ))


def top_events(client):
    return rows_to_list(run_report(
        client,
        dimensions=["eventName"],
        metrics=["eventCount", "totalUsers"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="eventCount"), desc=True)],
        limit=20,
    ))


def weekly_trend(client):
    return rows_to_list(run_report(
        client,
        dimensions=["week", "year"],
        metrics=["sessions", "totalUsers", "newUsers"],
        order_by=[OrderBy(dimension=OrderBy.DimensionOrderBy(dimension_name="week"), desc=True)],
        limit=12,
    ))


def landing_pages(client):
    return rows_to_list(run_report(
        client,
        dimensions=["landingPage"],
        metrics=["sessions", "newUsers", "bounceRate", "engagementRate"],
        order_by=[OrderBy(metric=OrderBy.MetricOrderBy(metric_name="sessions"), desc=True)],
        limit=15,
    ))


# ── Formatting helpers ────────────────────────────────────────

SEP = "─" * 80

def header(title):
    print(f"\n{'═'*80}\n  {title}\n{'═'*80}")

def section(title):
    print(f"\n{SEP}\n  {title}\n{SEP}")

def fmt_pct(val):
    try:    return f"{float(val)*100:.1f}%"
    except: return str(val)

def fmt_sec(val):
    try:
        s = float(val)
        return f"{int(s//60)}m {int(s%60)}s"
    except: return str(val)

def fmt_num(val):
    try:    return f"{int(float(val)):,}"
    except: return str(val)


# ── Analysis ──────────────────────────────────────────────────

def analyse_and_recommend(data):
    section("ANALYSIS & RECOMMENDATIONS")

    channels = data.get("channels", [])
    if channels:
        top_ch  = channels[0]
        organic = next((c for c in channels if "organic" in c.get("sessionDefaultChannelGrouping","").lower()), None)
        direct  = next((c for c in channels if "direct"  in c.get("sessionDefaultChannelGrouping","").lower()), None)
        paid    = next((c for c in channels if "paid"    in c.get("sessionDefaultChannelGrouping","").lower()), None)

        print("\n[Traffic Channels]")
        print(f"  • Top channel: {top_ch.get('sessionDefaultChannelGrouping')} ({fmt_num(top_ch.get('sessions'))} sessions)")

        if organic:
            eng = float(organic.get("engagementRate", 0)) * 100
            marker = "✓ " if eng >= 50 else "⚠ "
            print(f"  {marker} Organic Search engagement: {eng:.1f}%")
            if eng < 50:
                print("    → Improve page load speed, content relevance, and meta descriptions.")
        else:
            print("  ⚠  No Organic Search traffic. Invest in SEO.")

        if direct and int(float(direct.get("sessions", 0))) > int(float(top_ch.get("sessions", 1))) * 0.3:
            print("  ⚠  High Direct traffic (>30%) — likely bot/spam or untagged campaigns.")
            print("    → Audit all campaign URLs for UTM parameters.")

        if not paid:
            print("  • No Paid Search detected. Consider Google Ads for high-intent keywords.")

    devices = data.get("devices", [])
    if devices:
        print("\n[Device Breakdown]")
        total = sum(int(float(d.get("sessions", 0))) for d in devices)
        for d in devices:
            s   = int(float(d.get("sessions", 0)))
            pct = s / total * 100 if total else 0
            eng = float(d.get("engagementRate", 0)) * 100
            bce = float(d.get("bounceRate", 0)) * 100
            print(f"  • {d.get('deviceCategory','?').title()}: {pct:.0f}% of sessions | engagement {eng:.1f}% | bounce {bce:.1f}%")
            if bce > 65:
                print(f"    ⚠  High bounce on {d.get('deviceCategory')}. Check page speed and layout.")

    retention = data.get("retention", [])
    if retention:
        print("\n[New vs Returning]")
        new_u = next((r for r in retention if r.get("newVsReturning") == "new"), None)
        ret_u = next((r for r in retention if r.get("newVsReturning") == "returning"), None)
        if new_u and ret_u:
            total = int(float(new_u.get("sessions", 0))) + int(float(ret_u.get("sessions", 0)))
            ret_pct = int(float(ret_u.get("sessions", 0))) / total * 100 if total else 0
            print(f"  • Returning users: {ret_pct:.0f}% | New avg duration: {fmt_sec(new_u.get('averageSessionDuration'))} | Returning: {fmt_sec(ret_u.get('averageSessionDuration'))}")
            if ret_pct < 20:
                print("  ⚠  Low returning rate. Launch email capture + retargeting campaigns.")
            else:
                print("  ✓  Healthy returning visitor rate.")

    pages = data.get("pages", [])
    if pages:
        print("\n[High Bounce Pages]")
        high = [p for p in pages if float(p.get("bounceRate", 0)) > 0.65]
        if high:
            for p in high[:5]:
                print(f"  ⚠  {p.get('pagePath')} — {fmt_pct(p.get('bounceRate'))} bounce")
            print("    → Improve above-the-fold content, add clear CTAs, improve internal linking.")
        else:
            print("  ✓  No major high-bounce pages in the top 20.")

    events = data.get("events", [])
    if events:
        print("\n[Conversions]")
        signals = ["purchase","lead","form_submit","sign_up","contact","checkout","book","phone"]
        found = [e.get("eventName") for e in events if any(s in e.get("eventName","").lower() for s in signals)]
        if found:
            print(f"  ✓  Conversion events tracked: {', '.join(found)}")
        else:
            print("  ⚠  No conversion events found. Set up form_submit, phone_call, or purchase events.")

    geo = data.get("geo", [])
    if geo:
        print("\n[Geographic Insights]")
        print(f"  • Top markets: {', '.join(g.get('country') for g in geo[:5])}")
        low = [g for g in geo[:10] if float(g.get("engagementRate", 1)) < 0.15]
        if low:
            print(f"  ⚠  Likely bot traffic from: {', '.join(g.get('country') for g in low)}")
            print("    → Filter in GA4 Admin → Data Settings → Filters.")

    print(f"\n{'═'*80}")
    print("  PRIORITY ACTION LIST")
    print(f"{'═'*80}")
    print("""
  1. UTM tags     — Tag all campaign links (social, email, ads) to reduce dark Direct traffic.
  2. Bot filter   — Filter low-engagement international traffic in GA4 Data Settings.
  3. Mobile CX    — Run PageSpeed Insights on high-bounce pages. Target <3s load time.
  4. Conversions  — Mark key events (form_submit, phone_call) as GA4 Conversions.
  5. Retention    — Add email capture + set up retargeting for returning visitors.
  6. Content      — Add CTAs to high-traffic, high-bounce pages. Fix or remove dead-end pages.
  7. Paid Search  — Align ad landing pages with ad copy. Create per-service landing pages.
""")


# ── Main ──────────────────────────────────────────────────────

def main():
    if not PROPERTY_ID:
        print("\n[ERROR] GA4_PROPERTY_ID is not set.")
        print("  Run: GA4_PROPERTY_ID=123456789 python3 ga4_report.py\n")
        sys.exit(1)

    print(f"\nConnecting to GA4 property {PROPERTY_ID} …")
    client = build_client()
    print(f"Connected. Fetching last {DATE_RANGE_DAYS} days of data…\n")

    data = {}
    fetches = [
        ("channels",     lambda: traffic_by_channel(client)),
        ("source_medium",lambda: traffic_by_source_medium(client)),
        ("pages",        lambda: top_pages(client)),
        ("devices",      lambda: device_breakdown(client)),
        ("geo",          lambda: geo_breakdown(client)),
        ("retention",    lambda: user_retention(client)),
        ("events",       lambda: top_events(client)),
        ("weekly",       lambda: weekly_trend(client)),
        ("landing",      lambda: landing_pages(client)),
    ]
    for key, fn in fetches:
        try:
            data[key] = fn()
        except Exception as e:
            print(f"  [WARN] {key}: {e}")

    # ── Print report ──
    header(f"GA4 ANALYTICS REPORT  |  Property {PROPERTY_ID}  |  Last {DATE_RANGE_DAYS} days")

    section("1. TRAFFIC BY CHANNEL")
    for row in data.get("channels", []):
        print(f"  {row.get('sessionDefaultChannelGrouping','?'):<30} "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"users={fmt_num(row.get('totalUsers')):<8} "
              f"engagement={fmt_pct(row.get('engagementRate')):<8} "
              f"bounce={fmt_pct(row.get('bounceRate'))}")

    section("2. TOP SOURCE / MEDIUM")
    for row in data.get("source_medium", [])[:15]:
        print(f"  {row.get('sessionSource','?')}/{row.get('sessionMedium','?'):<30} "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"engagement={fmt_pct(row.get('engagementRate')):<8} "
              f"avg_dur={fmt_sec(row.get('averageSessionDuration'))}")

    section("3. TOP PAGES (by views)")
    for row in data.get("pages", [])[:15]:
        print(f"  {row.get('pagePath','')[:50]:<52} "
              f"views={fmt_num(row.get('screenPageViews')):<7} "
              f"bounce={fmt_pct(row.get('bounceRate'))}")

    section("4. DEVICE BREAKDOWN")
    for row in data.get("devices", []):
        print(f"  {row.get('deviceCategory','?'):<12} "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"engagement={fmt_pct(row.get('engagementRate')):<8} "
              f"bounce={fmt_pct(row.get('bounceRate'))}")

    section("5. TOP COUNTRIES")
    for row in data.get("geo", []):
        print(f"  {row.get('country','?'):<25} "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"users={fmt_num(row.get('totalUsers')):<8} "
              f"engagement={fmt_pct(row.get('engagementRate'))}")

    section("6. NEW vs RETURNING USERS")
    for row in data.get("retention", []):
        print(f"  {row.get('newVsReturning','?'):<12} "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"engagement={fmt_pct(row.get('engagementRate')):<8} "
              f"avg_dur={fmt_sec(row.get('averageSessionDuration'))}")

    section("7. TOP EVENTS")
    for row in data.get("events", []):
        print(f"  {row.get('eventName','?'):<40} "
              f"count={fmt_num(row.get('eventCount')):<10} "
              f"users={fmt_num(row.get('totalUsers'))}")

    section("8. WEEKLY TREND (last 12 weeks)")
    for row in data.get("weekly", []):
        print(f"  Week {row.get('week')} {row.get('year')}  —  "
              f"sessions={fmt_num(row.get('sessions')):<8} "
              f"users={fmt_num(row.get('totalUsers')):<8} "
              f"new={fmt_num(row.get('newUsers'))}")

    section("9. TOP LANDING PAGES")
    for row in data.get("landing", []):
        print(f"  {row.get('landingPage','')[:50]:<52} "
              f"sessions={fmt_num(row.get('sessions')):<7} "
              f"new_users={fmt_num(row.get('newUsers')):<7} "
              f"bounce={fmt_pct(row.get('bounceRate'))}")

    analyse_and_recommend(data)

    # Save JSON for PDF generation
    out_file = f"ga4_data_{datetime.today().strftime('%Y%m%d')}.json"
    with open(out_file, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\n  Data saved to: {out_file}")
    print(f"  Generate PDF: python3 generate_pdf_report.py\n")


if __name__ == "__main__":
    main()
