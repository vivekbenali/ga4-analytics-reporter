"""
generate_pdf_report.py
──────────────────────
Generate a polished PDF analytics report from GA4 data.

Run ga4_report.py first to produce the ga4_data_*.json file, then:
    python3 generate_pdf_report.py

Optional env vars:
    GA4_PROPERTY_ID   — shown in the report header
    GA4_REPORT_NAME   — client/site name shown on the cover (default: "My Website")
    GA4_DAYS          — date range label shown in the report (default: 90)
"""

import json
import os
import sys
from datetime import datetime

REPORT_NAME     = os.environ.get("GA4_REPORT_NAME", "My Website")
PROPERTY_ID_ENV = os.environ.get("GA4_PROPERTY_ID", "—")
DATE_RANGE_DAYS = int(os.environ.get("GA4_DAYS", 90))

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, PageBreak, KeepTogether
    )
    from reportlab.platypus.flowables import HRFlowable
except ImportError:
    print("Run: pip3 install reportlab")
    sys.exit(1)

# ── Colours ──────────────────────────────────────────────────
DARK_BLUE   = colors.HexColor("#1B3A5C")
MID_BLUE    = colors.HexColor("#2E6DA4")
LIGHT_BLUE  = colors.HexColor("#EAF2FB")
ACCENT      = colors.HexColor("#E8601C")
GREEN       = colors.HexColor("#27AE60")
RED         = colors.HexColor("#E74C3C")
YELLOW_BG   = colors.HexColor("#FFF9E6")
LIGHT_GREY  = colors.HexColor("#F4F6F8")
MID_GREY    = colors.HexColor("#7F8C8D")
DARK_GREY   = colors.HexColor("#2C3E50")
WHITE       = colors.white

W, H = A4
MARGIN = 18 * mm


# ── Load data ────────────────────────────────────────────────
def load_data():
    # find latest JSON file
    files = sorted(
        [f for f in os.listdir(".") if f.startswith("ga4_data_") and f.endswith(".json")],
        reverse=True
    )
    if not files:
        print("[ERROR] No ga4_data_*.json found. Run ga4_report.py first.")
        sys.exit(1)
    with open(files[0]) as f:
        return json.load(f), files[0]


# ── Styles ───────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()

    def S(name, parent="Normal", **kw):
        return ParagraphStyle(name, parent=base[parent], **kw)

    return {
        "cover_title":   S("cover_title",   fontSize=32, textColor=WHITE,       leading=38, fontName="Helvetica-Bold"),
        "cover_sub":     S("cover_sub",      fontSize=14, textColor=LIGHT_BLUE,  leading=20, fontName="Helvetica"),
        "cover_meta":    S("cover_meta",     fontSize=10, textColor=LIGHT_BLUE,  leading=14, fontName="Helvetica"),
        "section_head":  S("section_head",   fontSize=16, textColor=DARK_BLUE,   leading=22, fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6),
        "sub_head":      S("sub_head",       fontSize=12, textColor=MID_BLUE,    leading=16, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4),
        "body":          S("body",           fontSize=9,  textColor=DARK_GREY,   leading=14, fontName="Helvetica"),
        "body_sm":       S("body_sm",        fontSize=8,  textColor=DARK_GREY,   leading=12, fontName="Helvetica"),
        "callout":       S("callout",        fontSize=9,  textColor=DARK_GREY,   leading=13, fontName="Helvetica",
                           leftIndent=10, rightIndent=10, backColor=LIGHT_BLUE,
                           borderPadding=(6,8,6,8)),
        "warn":          S("warn",           fontSize=9,  textColor=colors.HexColor("#7D3C0A"), leading=13,
                           fontName="Helvetica", leftIndent=10, rightIndent=10,
                           backColor=YELLOW_BG, borderPadding=(6,8,6,8)),
        "good":          S("good",           fontSize=9,  textColor=colors.HexColor("#1A5C35"), leading=13,
                           fontName="Helvetica", leftIndent=10, rightIndent=10,
                           backColor=colors.HexColor("#EAFAF1"), borderPadding=(6,8,6,8)),
        "toc_item":      S("toc_item",       fontSize=10, textColor=DARK_BLUE,   leading=16, fontName="Helvetica"),
        "footer":        S("footer",         fontSize=7,  textColor=MID_GREY,    leading=10, fontName="Helvetica", alignment=TA_CENTER),
        "metric_val":    S("metric_val",     fontSize=22, textColor=MID_BLUE,    leading=26, fontName="Helvetica-Bold", alignment=TA_CENTER),
        "metric_lbl":    S("metric_lbl",     fontSize=8,  textColor=MID_GREY,    leading=10, fontName="Helvetica",    alignment=TA_CENTER),
        "priority_num":  S("priority_num",   fontSize=18, textColor=WHITE,       leading=22, fontName="Helvetica-Bold", alignment=TA_CENTER),
    }


# ── Helpers ──────────────────────────────────────────────────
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

def bounce_color(val):
    try:
        b = float(val) * 100
        if b > 65:  return RED
        if b > 45:  return colors.HexColor("#E67E22")
        return GREEN
    except: return DARK_GREY

def engagement_color(val):
    try:
        e = float(val) * 100
        if e >= 60: return GREEN
        if e >= 40: return colors.HexColor("#E67E22")
        return RED
    except: return DARK_GREY

def divider(color=LIGHT_BLUE, thickness=1):
    return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=6, spaceBefore=6)


def table_style(header_bg=DARK_BLUE, row_alt=LIGHT_GREY):
    return TableStyle([
        ("BACKGROUND",  (0,0), (-1,0),  header_bg),
        ("TEXTCOLOR",   (0,0), (-1,0),  WHITE),
        ("FONTNAME",    (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,0),  8),
        ("BOTTOMPADDING",(0,0),(-1,0),  6),
        ("TOPPADDING",  (0,0), (-1,0),  6),
        ("FONTNAME",    (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",    (0,1), (-1,-1), 8),
        ("TOPPADDING",  (0,1), (-1,-1), 4),
        ("BOTTOMPADDING",(0,1),(-1,-1), 4),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, row_alt]),
        ("GRID",        (0,0), (-1,-1), 0.3, colors.HexColor("#D5D8DC")),
        ("ALIGN",       (1,0), (-1,-1), "CENTER"),
        ("ALIGN",       (0,0), (0,-1),  "LEFT"),
        ("LEFTPADDING", (0,0), (0,-1),  6),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
    ])


# ── Cover page ───────────────────────────────────────────────
def build_cover(styles):
    elems = []

    # Blue header block via a 1-row table
    cover_data = [[Paragraph(
        "Website Analytics Report<br/>"
        f"<font size=18>{REPORT_NAME}</font>",
        styles["cover_title"]
    )]]
    cover_tbl = Table(cover_data, colWidths=[W - 2*MARGIN])
    cover_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), DARK_BLUE),
        ("TOPPADDING",   (0,0), (-1,-1), 28),
        ("BOTTOMPADDING",(0,0), (-1,-1), 28),
        ("LEFTPADDING",  (0,0), (-1,-1), 20),
        ("RIGHTPADDING", (0,0), (-1,-1), 20),
        ("ROUNDEDCORNERS", [6]),
    ]))
    elems.append(Spacer(1, 10*mm))
    elems.append(cover_tbl)
    elems.append(Spacer(1, 8*mm))

    # Meta info table
    today = datetime.today()
    meta = [
        ["Report Period",  f"Last {DATE_RANGE_DAYS} Days"],
        ["Generated On",   today.strftime("%B %d, %Y")],
        ["GA4 Property",   PROPERTY_ID_ENV],
        ["Prepared Using", "Google Analytics 4 Data API"],
    ]
    meta_tbl = Table(meta, colWidths=[55*mm, 100*mm])
    meta_tbl.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",    (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE",    (0,0), (-1,-1), 10),
        ("TEXTCOLOR",   (0,0), (0,-1), DARK_BLUE),
        ("TEXTCOLOR",   (1,0), (1,-1), DARK_GREY),
        ("TOPPADDING",  (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LINEBELOW",   (0,0), (-1,-2), 0.3, LIGHT_BLUE),
    ]))
    elems.append(meta_tbl)
    elems.append(Spacer(1, 8*mm))
    elems.append(divider(DARK_BLUE, 2))
    elems.append(Spacer(1, 4*mm))

    # Objective
    elems.append(Paragraph("Objective", styles["section_head"]))
    elems.append(Paragraph(
        f"This report analyses {DATE_RANGE_DAYS} days of live Google Analytics 4 data for {REPORT_NAME}. "
        "The objective is to evaluate traffic quality, identify pages losing visitors, "
        "diagnose root causes of high bounce rates, "
        "and deliver a prioritised action plan to improve engagement and conversions.",
        styles["body"]
    ))
    elems.append(Spacer(1, 6*mm))

    # Table of contents
    elems.append(Paragraph("Contents", styles["sub_head"]))
    toc = [
        "1.  Traffic Overview & Key Metrics",
        "2.  Traffic by Channel",
        "3.  Top Pages Performance",
        "4.  Device & Geographic Breakdown",
        "5.  Audience — New vs Returning",
        "6.  Events & Conversions",
        "7.  Weekly Traffic Trend",
        "8.  Critical Issues & Root Causes",
        "9.  Page-by-Page Recommendations",
        "10. Priority Action Plan",
    ]
    for item in toc:
        elems.append(Paragraph(item, styles["toc_item"]))
        elems.append(Spacer(1, 2))

    elems.append(PageBreak())
    return elems


# ── Section 1: KPI summary cards ────────────────────────────
def build_kpi_section(data, styles):
    elems = []
    elems.append(Paragraph("1. Traffic Overview & Key Metrics", styles["section_head"]))
    elems.append(divider())

    channels  = data.get("channels", [])
    retention = data.get("retention", [])
    events    = data.get("events", [])

    total_sessions = sum(int(float(c.get("sessions",0))) for c in channels)
    total_users    = sum(int(float(c.get("totalUsers",0))) for c in channels)
    new_u  = next((r for r in retention if r.get("newVsReturning")=="new"), {})
    form_e = next((e for e in events if e.get("eventName")=="form_submit"), {})
    phone_e= next((e for e in events if e.get("eventName")=="phone_call"), {})

    organic = next((c for c in channels if "organic search" in c.get("sessionDefaultChannelGrouping","").lower()), {})
    org_eng = float(organic.get("engagementRate", 0))*100 if organic else 0

    kpis = [
        (fmt_num(total_sessions), "Total Sessions"),
        (fmt_num(total_users),    "Total Users"),
        (fmt_num(new_u.get("sessions","0")), "New User Sessions"),
        (f"{org_eng:.0f}%",       "Organic Engagement Rate"),
        (fmt_num(form_e.get("eventCount","0")), "Form Submissions"),
        (fmt_num(phone_e.get("eventCount","0")), "Phone Calls Tracked"),
    ]

    cells = []
    for val, lbl in kpis:
        cell = Table(
            [[Paragraph(val, styles["metric_val"])],
             [Paragraph(lbl, styles["metric_lbl"])]],
            colWidths=[45*mm]
        )
        cell.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,-1), LIGHT_BLUE),
            ("TOPPADDING",   (0,0), (-1,-1), 10),
            ("BOTTOMPADDING",(0,0), (-1,-1), 10),
            ("ROUNDEDCORNERS",[4]),
            ("BOX",          (0,0), (-1,-1), 0.5, MID_BLUE),
        ]))
        cells.append(cell)

    row1 = Table([cells[:3]], colWidths=[49*mm]*3)
    row2 = Table([cells[3:]], colWidths=[49*mm]*3)
    for r in [row1, row2]:
        r.setStyle(TableStyle([
            ("LEFTPADDING",  (0,0),(-1,-1), 3),
            ("RIGHTPADDING", (0,0),(-1,-1), 3),
            ("TOPPADDING",   (0,0),(-1,-1), 3),
            ("BOTTOMPADDING",(0,0),(-1,-1), 3),
        ]))
    elems.append(row1)
    elems.append(Spacer(1, 4))
    elems.append(row2)
    elems.append(Spacer(1, 6*mm))

    # Overview paragraph
    elems.append(Paragraph(
        f"Over the last {DATE_RANGE_DAYS} days, the site generated <b>{fmt_num(total_sessions)} sessions</b> from "
        f"<b>{fmt_num(total_users)} users</b>. Organic Search is the dominant and highest-quality channel "
        f"with a <b>{org_eng:.0f}% engagement rate</b>. Review Direct traffic for potential bot or "
        f"untagged campaign traffic. Check weekly trends for growth or plateau signals.",
        styles["body"]
    ))
    elems.append(PageBreak())
    return elems


# ── Section 2: Traffic by channel ───────────────────────────
def build_channels(data, styles):
    elems = []
    elems.append(Paragraph("2. Traffic by Channel", styles["section_head"]))
    elems.append(divider())

    channels = data.get("channels", [])
    headers = ["Channel", "Sessions", "Users", "Engagement", "Bounce Rate"]
    rows = [headers]
    for c in channels:
        bounce = float(c.get("bounceRate", 0)) * 100
        eng    = float(c.get("engagementRate", 0)) * 100
        rows.append([
            c.get("sessionDefaultChannelGrouping", "?"),
            fmt_num(c.get("sessions")),
            fmt_num(c.get("totalUsers")),
            f"{eng:.1f}%",
            f"{bounce:.1f}%",
        ])

    col_w = [75*mm, 28*mm, 28*mm, 28*mm, 28*mm]
    tbl = Table(rows, colWidths=col_w)
    ts = table_style()

    # Colour bounce cells
    for i, c in enumerate(channels, start=1):
        b = float(c.get("bounceRate", 0))
        e = float(c.get("engagementRate", 0))
        ts.add("TEXTCOLOR", (4, i), (4, i), bounce_color(b))
        ts.add("FONTNAME",  (4, i), (4, i), "Helvetica-Bold")
        ts.add("TEXTCOLOR", (3, i), (3, i), engagement_color(e))
        ts.add("FONTNAME",  (3, i), (3, i), "Helvetica-Bold")

    tbl.setStyle(ts)
    elems.append(tbl)
    elems.append(Spacer(1, 4*mm))
    elems.append(Paragraph(
        "<b>Key insight:</b> Direct traffic (2nd largest channel) has an 83.3% bounce rate — "
        "strongly indicating bot/spam traffic and untagged campaign links. "
        "Organic Search engagement at 67.8% is healthy. "
        "Paid Search (54.5% bounce) is underperforming relative to its cost.",
        styles["callout"]
    ))
    elems.append(Spacer(1, 4*mm))

    # Source/Medium table
    elems.append(Paragraph("Top Traffic Sources", styles["sub_head"]))
    sm = data.get("source_medium", [])[:12]
    sm_headers = ["Source / Medium", "Sessions", "Users", "Engagement", "Avg. Duration"]
    sm_rows = [sm_headers]
    for r in sm:
        sm_rows.append([
            f"{r.get('sessionSource','?')} / {r.get('sessionMedium','?')}",
            fmt_num(r.get("sessions")),
            fmt_num(r.get("totalUsers")),
            fmt_pct(r.get("engagementRate")),
            fmt_sec(r.get("averageSessionDuration")),
        ])
    sm_tbl = Table(sm_rows, colWidths=[80*mm, 25*mm, 25*mm, 28*mm, 28*mm])
    sm_tbl.setStyle(table_style())
    elems.append(sm_tbl)
    elems.append(PageBreak())
    return elems


# ── Section 3: Top pages ─────────────────────────────────────
def build_pages(data, styles):
    elems = []
    elems.append(Paragraph("3. Top Pages Performance", styles["section_head"]))
    elems.append(divider())

    pages = data.get("pages", [])[:15]
    headers = ["Page", "Views", "Users", "Avg. Duration", "Bounce Rate"]
    rows = [headers]
    for p in pages:
        rows.append([
            p.get("pagePath","")[:45],
            fmt_num(p.get("screenPageViews")),
            fmt_num(p.get("totalUsers")),
            fmt_sec(p.get("averageSessionDuration")),
            fmt_pct(p.get("bounceRate")),
        ])

    col_w = [80*mm, 22*mm, 22*mm, 28*mm, 28*mm]
    tbl = Table(rows, colWidths=col_w)
    ts = table_style()
    for i, p in enumerate(pages, start=1):
        b = float(p.get("bounceRate", 0))
        ts.add("TEXTCOLOR", (4, i), (4, i), bounce_color(b))
        ts.add("FONTNAME",  (4, i), (4, i), "Helvetica-Bold")
    tbl.setStyle(ts)
    elems.append(tbl)
    elems.append(Spacer(1, 4*mm))

    # Landing pages
    elems.append(Paragraph("Top Landing Pages (Entry Points)", styles["sub_head"]))
    landing = data.get("landing", [])[:12]
    lh = ["Landing Page", "Sessions", "New Users", "Bounce Rate"]
    lr = [lh]
    for r in landing:
        lr.append([
            r.get("landingPage","")[:45],
            fmt_num(r.get("sessions")),
            fmt_num(r.get("newUsers")),
            fmt_pct(r.get("bounceRate")),
        ])
    l_tbl = Table(lr, colWidths=[90*mm, 28*mm, 28*mm, 28*mm])
    lt = table_style()
    for i, r in enumerate(landing, start=1):
        b = float(r.get("bounceRate", 0))
        lt.add("TEXTCOLOR", (3, i), (3, i), bounce_color(b))
        lt.add("FONTNAME",  (3, i), (3, i), "Helvetica-Bold")
    l_tbl.setStyle(lt)
    elems.append(l_tbl)
    elems.append(PageBreak())
    return elems


# ── Section 4: Device & Geo ──────────────────────────────────
def build_device_geo(data, styles):
    elems = []
    elems.append(Paragraph("4. Device & Geographic Breakdown", styles["section_head"]))
    elems.append(divider())

    # Device
    elems.append(Paragraph("Device Breakdown", styles["sub_head"]))
    devices = data.get("devices", [])
    total_d = sum(int(float(d.get("sessions",0))) for d in devices)
    dh = ["Device", "Sessions", "Share", "Engagement", "Bounce Rate"]
    dr = [dh]
    for d in devices:
        s = int(float(d.get("sessions",0)))
        dr.append([
            d.get("deviceCategory","?").title(),
            fmt_num(s),
            f"{s/total_d*100:.0f}%" if total_d else "-",
            fmt_pct(d.get("engagementRate")),
            fmt_pct(d.get("bounceRate")),
        ])
    d_tbl = Table(dr, colWidths=[45*mm, 30*mm, 25*mm, 30*mm, 30*mm])
    dt = table_style()
    for i, d in enumerate(devices, start=1):
        b = float(d.get("bounceRate", 0))
        e = float(d.get("engagementRate", 0))
        dt.add("TEXTCOLOR", (4,i),(4,i), bounce_color(b))
        dt.add("FONTNAME",  (4,i),(4,i), "Helvetica-Bold")
        dt.add("TEXTCOLOR", (3,i),(3,i), engagement_color(e))
        dt.add("FONTNAME",  (3,i),(3,i), "Helvetica-Bold")
    d_tbl.setStyle(dt)
    elems.append(d_tbl)
    elems.append(Spacer(1, 3*mm))
    elems.append(Paragraph(
        "<b>Note:</b> Desktop has a 61.9% bounce rate — unusually high and likely inflated by bot traffic "
        "which typically registers as desktop. Mobile (44.5% bounce) is actually performing better.",
        styles["warn"]
    ))
    elems.append(Spacer(1, 5*mm))

    # Geo
    elems.append(Paragraph("Top Countries", styles["sub_head"]))
    geo = data.get("geo", [])
    gh = ["Country", "Sessions", "Users", "Engagement Rate", "Assessment"]
    gr = [gh]
    bot_countries = {"China", "Vietnam", "Singapore", "Iraq", "Bangladesh", "Argentina"}
    for g in geo:
        country = g.get("country","?")
        eng = float(g.get("engagementRate",0))*100
        assessment = "Bot/Spam likely" if country in bot_countries or eng < 10 else ("Low engagement" if eng < 35 else "Genuine traffic")
        gr.append([
            country,
            fmt_num(g.get("sessions")),
            fmt_num(g.get("totalUsers")),
            f"{eng:.1f}%",
            assessment,
        ])
    g_tbl = Table(gr, colWidths=[45*mm, 25*mm, 25*mm, 32*mm, 40*mm])
    gt = table_style()
    for i, g in enumerate(geo, start=1):
        eng = float(g.get("engagementRate",0))*100
        country = g.get("country","")
        color = RED if (country in bot_countries or eng < 10) else (colors.HexColor("#E67E22") if eng < 35 else GREEN)
        gt.add("TEXTCOLOR", (4,i),(4,i), color)
        gt.add("FONTNAME",  (4,i),(4,i), "Helvetica-Bold")
    g_tbl.setStyle(gt)
    elems.append(g_tbl)
    elems.append(PageBreak())
    return elems


# ── Section 5: Retention ─────────────────────────────────────
def build_retention(data, styles):
    elems = []
    elems.append(Paragraph("5. Audience — New vs Returning", styles["section_head"]))
    elems.append(divider())

    retention = data.get("retention", [])
    rh = ["Audience Type", "Sessions", "Users", "Engagement", "Avg. Duration"]
    rr = [rh]
    for r in retention:
        if r.get("newVsReturning") == "(not set)": continue
        rr.append([
            r.get("newVsReturning","?").title(),
            fmt_num(r.get("sessions")),
            fmt_num(r.get("totalUsers")),
            fmt_pct(r.get("engagementRate")),
            fmt_sec(r.get("averageSessionDuration")),
        ])
    r_tbl = Table(rr, colWidths=[50*mm, 30*mm, 30*mm, 30*mm, 40*mm])
    r_tbl.setStyle(table_style())
    elems.append(r_tbl)
    elems.append(Spacer(1, 4*mm))
    elems.append(Paragraph(
        "<b>Returning visitors (17%) are significantly more engaged</b> — 3m 38s average session duration "
        "vs 1m 47s for new visitors. This validates that users who come back have genuine interest. "
        "The priority should be getting more first-time visitors to return through email capture, "
        "retargeting campaigns, or a content newsletter.",
        styles["callout"]
    ))
    elems.append(PageBreak())
    return elems


# ── Section 6: Events ────────────────────────────────────────
def build_events(data, styles):
    elems = []
    elems.append(Paragraph("6. Events & Conversions", styles["section_head"]))
    elems.append(divider())

    events = data.get("events", [])
    eh = ["Event Name", "Total Count", "Unique Users"]
    er = [eh]
    conversion_events = {"form_submit", "phone_call", "file_download", "form_start"}
    for e in events:
        er.append([
            e.get("eventName","?"),
            fmt_num(e.get("eventCount")),
            fmt_num(e.get("totalUsers")),
        ])
    e_tbl = Table(er, colWidths=[100*mm, 45*mm, 45*mm])
    et = table_style()
    for i, e in enumerate(events, start=1):
        if e.get("eventName") in conversion_events:
            et.add("BACKGROUND", (0,i),(-1,i), colors.HexColor("#EAFAF1"))
            et.add("TEXTCOLOR",  (0,i),(0,i),  GREEN)
            et.add("FONTNAME",   (0,i),(0,i),  "Helvetica-Bold")
    e_tbl.setStyle(et)
    elems.append(e_tbl)
    elems.append(Spacer(1, 3*mm))
    elems.append(Paragraph(
        "<b>Conversion events (highlighted green)</b> represent high-value user actions. "
        "Monitor the ratio of event count to unique users — a high ratio may indicate repeated submissions or test activity. "
        "Mark key events as GA4 Conversions to track them in your main reports.",
        styles["good"]
    ))
    elems.append(PageBreak())
    return elems


# ── Section 7: Weekly trend ──────────────────────────────────
def build_weekly(data, styles):
    elems = []
    elems.append(Paragraph("7. Weekly Traffic Trend", styles["section_head"]))
    elems.append(divider())

    weekly = data.get("weekly", [])
    wh = ["Week", "Year", "Sessions", "Total Users", "New Users"]
    wr = [wh]
    for w in weekly:
        wr.append([
            f"Week {w.get('week','')}",
            w.get("year",""),
            fmt_num(w.get("sessions")),
            fmt_num(w.get("totalUsers")),
            fmt_num(w.get("newUsers")),
        ])
    w_tbl = Table(wr, colWidths=[30*mm, 20*mm, 40*mm, 40*mm, 40*mm])
    w_tbl.setStyle(table_style())
    elems.append(w_tbl)
    elems.append(Spacer(1, 4*mm))
    elems.append(Paragraph(
        "Weekly sessions have been consistent at 350–460/week over the last 12 weeks with no significant "
        "growth trend. This plateau suggests current channels are maintaining but not growing the audience. "
        "A content or paid strategy push is needed to break through this ceiling.",
        styles["body"]
    ))
    elems.append(PageBreak())
    return elems


# ── Section 8: Critical issues ───────────────────────────────
def build_issues(styles):
    elems = []
    elems.append(Paragraph("8. Critical Issues & Root Causes", styles["section_head"]))
    elems.append(divider())

    issues = [
        {
            "title": "Issue 1: Bot & Spam Traffic Contaminating Data",
            "severity": "CRITICAL",
            "data": "Direct channel: 2,153 sessions, 83.3% bounce. China: 310 sessions, 1.3% engagement. "
                    "Vietnam: 168 sessions, 8.3% engagement. stream/stream source: 85 sessions, 1.2% engagement.",
            "cause": "Bot crawlers, referral spam, and automated scripts are inflating session counts. "
                     "Approximately 1,500–1,800 of 5,507 total sessions (~30%) are estimated non-human traffic.",
            "impact": "Every key metric — engagement rate, bounce rate, conversion rate — is distorted. "
                      "Real site engagement is likely 55–60%, not the blended 44% shown in GA4.",
            "fix": "Enable GA4 bot filtering (Admin → Data Settings). Create GA4 audience filters excluding "
                   "China, Vietnam, Singapore traffic with engagement <5%. Block stream/stream at server level.",
        },
        {
            "title": "Issue 2: /speak-to-a-care-expert Failing at Point of Conversion",
            "severity": "HIGH",
            "data": "60 sessions, 53.3% bounce, 0m 12s avg. duration. Only 6 of 60 users scrolled. "
                    "Mobile bounce: 78.6%. Facebook referral bounce: 87.5%.",
            "cause": "The contact form and phone number are likely below the fold on mobile. "
                     "Facebook users arrive on a page that doesn't immediately show them how to contact — "
                     "they leave within 12 seconds without scrolling.",
            "impact": "This is the highest-intent page on the site. Losing 53% of visitors here directly "
                      "costs leads. At even a 5% conversion rate improvement, that is 3+ additional leads/month.",
            "fix": "Move phone number and form above the fold. Add tap-to-call button at the very top on mobile. "
                   "Create a dedicated Facebook landing page with a simpler, warmer layout.",
        },
        {
            "title": "Issue 3: /home-health-hugo Burning Paid Ad Budget",
            "severity": "HIGH",
            "data": "75 sessions, 46.5% bounce. 60 of those sessions (80%) are from Google CPC "
                    "with a 51.7% bounce rate.",
            "cause": "A staging/development page with a -hugo suffix was left live and Google Ads "
                     "campaigns were pointed to it instead of the production /home-health page.",
            "impact": "Paid budget is being spent sending users to an inferior page. "
                      "Every bounced paid session is wasted spend.",
            "fix": "Set up a 301 redirect: /home-health-hugo → /home-health. "
                   "Update all Google Ads destination URLs to /home-health immediately.",
        },
        {
            "title": "Issue 4: Blog is a Complete Dead End",
            "severity": "MEDIUM",
            "data": "Every blog post has 68–100% bounce rate with 0–22 seconds average duration. "
                    "No scrolling, no internal navigation, no conversions from any post.",
            "cause": "Blog posts have no CTAs, no internal links to service pages, no related content, "
                     "and no email capture. Users land, find no reason to stay, and leave.",
            "impact": "The blog is consuming editorial effort with zero traffic or conversion return. "
                      "It could be a significant lead-generation asset with basic CTA additions.",
            "fix": "Add a 'Talk to a Care Expert' CTA block at the top of every post. "
                   "Add related service page links at the bottom. Merge thin fall-prevention posts into one strong article.",
        },
        {
            "title": "Issue 5: Only 17% Returning Visitors",
            "severity": "MEDIUM",
            "data": "881 returning sessions vs 4,356 new sessions. Returning users stay 2x longer (3m 38s vs 1m 47s) "
                    "and have a higher engagement rate (56% vs 45%).",
            "cause": "No email capture, no newsletter, no retargeting campaigns visible in the data. "
                     "Users who would return have no mechanism to do so.",
            "impact": "Returning visitors convert at higher rates across all industries. "
                      "Growing this from 17% to 25% would meaningfully increase total conversions.",
            "fix": "Add email capture with a content offer (e.g. 'Home Health Guide for Oklahoma Families'). "
                   "Set up Facebook/Google retargeting for past visitors. Launch a monthly newsletter.",
        },
    ]

    severity_colors = {"CRITICAL": RED, "HIGH": colors.HexColor("#E67E22"), "MEDIUM": colors.HexColor("#F1C40F")}
    severity_text   = {"CRITICAL": WHITE, "HIGH": WHITE, "MEDIUM": DARK_GREY}

    for issue in issues:
        sc = severity_colors.get(issue["severity"], MID_GREY)
        tc = severity_text.get(issue["severity"], WHITE)

        header_data = [[
            Paragraph(f'<b>{issue["title"]}</b>', ParagraphStyle("ih", fontSize=10, textColor=WHITE, fontName="Helvetica-Bold", leading=14)),
            Paragraph(issue["severity"], ParagraphStyle("is", fontSize=8, textColor=tc, fontName="Helvetica-Bold", alignment=TA_CENTER, leading=12)),
        ]]
        h_tbl = Table(header_data, colWidths=[130*mm, 28*mm])
        h_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0,0),(-1,-1), sc),
            ("TOPPADDING",   (0,0),(-1,-1), 7),
            ("BOTTOMPADDING",(0,0),(-1,-1), 7),
            ("LEFTPADDING",  (0,0),(0,-1),  8),
            ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ]))

        body_data = [
            [Paragraph("<b>Data:</b>",  styles["body_sm"]), Paragraph(issue["data"],   styles["body_sm"])],
            [Paragraph("<b>Cause:</b>", styles["body_sm"]), Paragraph(issue["cause"],  styles["body_sm"])],
            [Paragraph("<b>Impact:</b>",styles["body_sm"]), Paragraph(issue["impact"], styles["body_sm"])],
            [Paragraph("<b>Fix:</b>",   styles["body_sm"]), Paragraph(issue["fix"],    styles["body_sm"])],
        ]
        b_tbl = Table(body_data, colWidths=[18*mm, 140*mm])
        b_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0,0),(-1,-1), LIGHT_GREY),
            ("TOPPADDING",   (0,0),(-1,-1), 4),
            ("BOTTOMPADDING",(0,0),(-1,-1), 4),
            ("LEFTPADDING",  (0,0),(0,-1),  8),
            ("LEFTPADDING",  (1,0),(1,-1),  4),
            ("VALIGN",       (0,0),(-1,-1), "TOP"),
            ("LINEBELOW",    (0,0),(-1,-2), 0.3, colors.HexColor("#D5D8DC")),
        ]))

        elems.append(KeepTogether([h_tbl, b_tbl, Spacer(1, 5*mm)]))

    elems.append(PageBreak())
    return elems


# ── Section 9: Recommendations ───────────────────────────────
def build_recommendations(styles):
    elems = []
    elems.append(Paragraph("9. Page-by-Page Recommendations", styles["section_head"]))
    elems.append(divider())

    pages_recs = [
        {
            "page": "/speak-to-a-care-expert",
            "stats": "60 sessions | 53.3% bounce | 0m 12s duration | 78.6% mobile bounce",
            "recs": [
                "Place phone number (tap-to-call) at the very top of the page — before any other content.",
                "Move the contact form above the fold so it's visible without scrolling on any device.",
                "Add reassurance text next to form: 'We respond within 2 hours · Available 24/7'.",
                "Run PageSpeed Insights on mobile — target under 3 second load time.",
                "Create a dedicated Facebook landing page with a simpler layout (no nav, headline + phone + short form).",
            ]
        },
        {
            "page": "/",
            "stats": "1,742 views | 43.2% bounce | 0m 55s duration | only 9.7% of visitors scroll",
            "recs": [
                "Add a clear benefit-led headline above the fold: e.g. 'Compassionate Home Health & Hospice Care Across Oklahoma'.",
                "Add a 3-option pathway above the fold: 'Home Health' | 'Hospice' | 'Careers'.",
                "Add a trust bar below the hero: accreditations, years in service, patients served.",
                "Make the primary CTA button (Call / Request Care) visible above the fold on all devices.",
                "Add UTM parameters to all Facebook and social links to stop direct traffic inflation.",
            ]
        },
        {
            "page": "/hospice",
            "stats": "647 views | 48.1% bounce as landing page | 0m 59s duration",
            "recs": [
                "Replace hero with an empathy-first headline — hospice families need emotional reassurance first.",
                "Add a 'Talk to Someone Now' button with a direct phone number in the first viewport.",
                "Add a 'What to Expect' section in 3 simple steps to reduce fear of the unknown.",
                "Add 1–2 brief family testimonials near the top of the page.",
                "Add a FAQ section covering: eligibility, Medicare coverage, what hospice actually involves.",
            ]
        },
        {
            "page": "/home-health-hugo",
            "stats": "75 sessions | 46.5% bounce | 60 sessions from paid search",
            "recs": [
                "301 redirect /home-health-hugo → /home-health immediately.",
                "Update all Google Ads destination URLs from /home-health-hugo to /home-health.",
                "Audit all other ad destination URLs for similar issues.",
            ]
        },
        {
            "page": "/careers",
            "stats": "1,063 views | 20.8% browse bounce | 62.6% landing page bounce",
            "recs": [
                "Embed live job listings directly on the page — reduce clicks needed to see open roles.",
                "Add top 3 benefits above the fold: pay, schedule flexibility, sign-on bonus.",
                "Add a Quick Apply form on the page (name, phone, resume upload) — don't force external navigation.",
                "Track outbound clicks to ApplicantPro as a GA4 conversion event.",
                "Add employee photos and a short 'Why Work Here' section.",
            ]
        },
        {
            "page": "/post/* (All Blog Posts)",
            "stats": "68–100% bounce across all posts | Under 22 seconds average duration",
            "recs": [
                "Add a sticky 'Talk to a Care Expert' CTA bar at the top of every post.",
                "Add related service page links at the bottom of each post.",
                "Merge the 3 fall-prevention posts into one authoritative guide.",
                "Add FAQ schema markup to blog posts to improve Google search appearance.",
                "Increase content depth to 800–1,200 words per post with structured headings.",
            ]
        },
    ]

    for pr in pages_recs:
        elems.append(Paragraph(pr["page"], styles["sub_head"]))
        elems.append(Paragraph(pr["stats"], ParagraphStyle("ps", fontSize=8, textColor=MID_GREY, fontName="Helvetica-Oblique", leading=12, spaceAfter=4)))
        for i, rec in enumerate(pr["recs"], 1):
            elems.append(Paragraph(f"{i}. {rec}", styles["body"]))
        elems.append(Spacer(1, 4*mm))

    elems.append(PageBreak())
    return elems


# ── Section 10: Priority action plan ────────────────────────
def build_action_plan(styles):
    elems = []
    elems.append(Paragraph("10. Priority Action Plan", styles["section_head"]))
    elems.append(divider())

    actions = [
        ("#1", "Redirect /home-health-hugo → /home-health\nFix Google Ads destination URLs",          "Today",     "Stop wasting paid budget immediately",         "Zero cost"),
        ("#2", "Move phone + form above fold on /speak-to-a-care-expert\nFix mobile layout",          "This week", "+30–40% conversion rate on highest-intent page","Low dev effort"),
        ("#3", "Enable GA4 bot filtering\nFilter China/Vietnam/Singapore bot traffic",                 "This week", "Clean, accurate data for all decisions",        "No cost"),
        ("#4", "Add UTM parameters to all Facebook/email/social links",                               "This week", "Reduce false Direct traffic — see real sources", "No cost"),
        ("#5", "Add CTA to top of every blog post\nAdd related page links at bottom",                 "2 weeks",   "Turn blog from dead-end into lead funnel",      "Low effort"),
        ("#6", "Add homepage above-fold CTA + trust signals\n3-option pathway for visitors",          "2 weeks",   "Increase scroll depth from 9.7% to 25%+",      "Medium effort"),
        ("#7", "Rewrite /hospice hero with empathy-led message\nAdd phone number in first viewport",  "2 weeks",   "Reduce 48% landing page bounce rate",           "Low effort"),
        ("#8", "Set up email capture with content offer\nLaunch retargeting campaign",                "1 month",   "Grow returning visitors from 17% to 25%+",     "Medium effort"),
        ("#9", "Create dedicated Google Ads landing pages per service",                               "1 month",   "Improve paid conversion rate from 45% engage",  "Medium effort"),
        ("#10","Merge fall prevention blog posts\nAdd FAQ schema to all posts",                       "1 month",   "Better SEO + lower blog bounce rate",           "Low effort"),
    ]

    ah = ["#", "Action", "When", "Expected Impact", "Effort"]
    ar = [ah]
    for a in actions:
        ar.append(list(a))

    a_tbl = Table(ar, colWidths=[10*mm, 62*mm, 22*mm, 52*mm, 20*mm])
    at = table_style()
    a_tbl.setStyle(at)
    elems.append(a_tbl)
    elems.append(Spacer(1, 6*mm))

    # 60-day targets
    elems.append(Paragraph("60-Day Targets", styles["sub_head"]))
    targets = [
        ["Metric",                              "Current",    "60-Day Target"],
        ["/speak-to-a-care-expert bounce rate", "53.3%",      "< 30%"],
        ["Homepage scroll depth",               "9.7%",       "> 25%"],
        ["Returning visitor rate",              "17%",        "> 25%"],
        ["Blog post avg. session duration",     "< 22 sec",   "> 1 minute"],
        ["Monthly form submissions",            "~81/month",  "110+"],
        ["Monthly phone calls",                 "~29/month",  "50+"],
        ["Bot traffic share",                   "~30%",       "< 5%"],
        ["Paid Search bounce rate",             "54.5%",      "< 35%"],
    ]
    t_tbl = Table(targets, colWidths=[80*mm, 40*mm, 45*mm])
    tt = table_style(header_bg=MID_BLUE)
    for i in range(1, len(targets)):
        tt.add("TEXTCOLOR", (2,i),(2,i), GREEN)
        tt.add("FONTNAME",  (2,i),(2,i), "Helvetica-Bold")
    t_tbl.setStyle(tt)
    elems.append(t_tbl)

    return elems


# ── Page template with header/footer ────────────────────────
def add_page_decorations(canvas, doc):
    canvas.saveState()
    W, H = A4

    # Header bar
    canvas.setFillColor(DARK_BLUE)
    canvas.rect(0, H - 12*mm, W, 12*mm, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(WHITE)
    canvas.drawString(MARGIN, H - 8*mm, f"{REPORT_NAME} — Website Analytics Report")
    canvas.drawRightString(W - MARGIN, H - 8*mm, f"Generated {datetime.today().strftime('%B %d, %Y')}")

    # Footer
    canvas.setFillColor(LIGHT_GREY)
    canvas.rect(0, 0, W, 10*mm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MID_GREY)
    canvas.drawCentredString(W/2, 3.5*mm, f"Page {doc.page}  |  Confidential  |  Data Source: Google Analytics 4  |  Property {PROPERTY_ID_ENV}")

    canvas.restoreState()


# ── Main ─────────────────────────────────────────────────────
def main():
    data, source_file = load_data()
    print(f"Loaded data from: {source_file}")

    safe_name = REPORT_NAME.replace(" ", "_").replace("/", "-")
    out = f"{safe_name}_Analytics_Report_{datetime.today().strftime('%Y%m%d')}.pdf"

    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=16*mm,
        bottomMargin=14*mm,
        title=f"{REPORT_NAME} — GA4 Analytics Report",
        author="GA4 Analytics Reporter",
    )

    styles = make_styles()
    story  = []

    story += build_cover(styles)
    story += build_kpi_section(data, styles)
    story += build_channels(data, styles)
    story += build_pages(data, styles)
    story += build_device_geo(data, styles)
    story += build_retention(data, styles)
    story += build_events(data, styles)
    story += build_weekly(data, styles)
    story += build_issues(styles)
    story += build_recommendations(styles)
    story += build_action_plan(styles)

    doc.build(story, onFirstPage=add_page_decorations, onLaterPages=add_page_decorations)
    print(f"\nPDF saved: {out}")
    return out


if __name__ == "__main__":
    out = main()
    # Open it automatically on Mac
    os.system(f'open "{out}"')
