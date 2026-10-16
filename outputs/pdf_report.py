# outputs/pdf_report.py

import datetime
from math import radians, cos
import matplotlib.pyplot as plt

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, KeepTogether, HRFlowable,
)
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Circle, String

from utils.logger import log_error
from outputs.voice import (
    get_preparedness_level,
    get_executive_summary,
    get_conclusion_text,
    get_recommendation_bullets
)

RISK_COLOR_MAP = {
    "HIGH": colors.HexColor("#c0392b"),
    "MEDIUM": colors.HexColor("#f1c40f"),
    "LOW": colors.HexColor("#27ae60"),
    "NONE": colors.HexColor("#27ae60"),
    "NO FLOOD RISK": colors.HexColor("#27ae60"),
}
RISK_TEXT_COLOR_MAP = {
    "HIGH": colors.white,
    "MEDIUM": colors.HexColor("#4a3b00"),
    "LOW": colors.white,
    "NONE": colors.white,
    "NO FLOOD RISK": colors.white,
}
BRAND_NAVY = colors.HexColor("#1a3c6e")

TABLE_HEADER_STYLE = ParagraphStyle(
    name="TableHeaderCell", fontName="Helvetica-Bold", fontSize=8.5,
    leading=10, textColor=colors.white,
)
TABLE_BODY_STYLE = ParagraphStyle(
    name="TableBodyCell", fontName="Helvetica", fontSize=8,
    leading=10, textColor=colors.HexColor("#1a1a1a"),
)
TABLE_HEADER_STYLE_CENTER = ParagraphStyle(name="TableHeaderCellCenter", parent=TABLE_HEADER_STYLE, alignment=TA_CENTER)
TABLE_BODY_STYLE_CENTER = ParagraphStyle(name="TableBodyCellCenter", parent=TABLE_BODY_STYLE, alignment=TA_CENTER)

def _table_cell_style(is_header, align):
    if is_header:
        return TABLE_HEADER_STYLE_CENTER if align == "CENTER" else TABLE_HEADER_STYLE
    return TABLE_BODY_STYLE_CENTER if align == "CENTER" else TABLE_BODY_STYLE

def _esc(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def _risk_color(level):
    return RISK_COLOR_MAP.get(level, colors.grey)

def _risk_text_color(level):
    return RISK_TEXT_COLOR_MAP.get(level, colors.white)

def _pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontSize=26, textColor=BRAND_NAVY, spaceAfter=4))
    styles.add(ParagraphStyle(name="ReportSubtitle", parent=styles["Normal"], fontSize=13, alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=4))
    styles.add(ParagraphStyle(name="SectionHeading", parent=styles["Heading2"], textColor=BRAND_NAVY, spaceBefore=10, spaceAfter=5))
    styles.add(ParagraphStyle(name="SmallGray", parent=styles["Normal"], fontSize=8, textColor=colors.grey))
    styles.add(ParagraphStyle(name="TightNormal", parent=styles["Normal"], spaceAfter=2))
    return styles

def _build_logo_drawing(size=64):
    d = Drawing(size, size)
    d.add(Circle(size / 2, size / 2, size / 2 - 2, fillColor=BRAND_NAVY, strokeColor=colors.HexColor("#0d1f3c"), strokeWidth=1.5))
    d.add(String(size / 2, size / 2 - 7, "DC", fontName="Helvetica-Bold", fontSize=size * 0.32, fillColor=colors.white, textAnchor="middle"))
    d.hAlign = "CENTER"
    return d

def _pdf_table(data, col_widths=None, header=True, zebra=True, col_align=None, repeat_header=False):
    n_cols = len(data[0]) if data else 0
    align_list = col_align or ["LEFT"] * n_cols

    wrapped_data = []
    for r_idx, row in enumerate(data):
        is_header = header and r_idx == 0
        wrapped_row = []
        for c_idx, cell in enumerate(row):
            align = align_list[c_idx] if c_idx < len(align_list) else "LEFT"
            style = _table_cell_style(is_header, align)
            wrapped_row.append(Paragraph(_esc(cell), style))
        wrapped_data.append(wrapped_row)

    table = Table(
        wrapped_data, colWidths=col_widths, hAlign="LEFT",
        repeatRows=1 if (repeat_header and header) else 0,
    )
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), BRAND_NAVY))
    if zebra and len(data) > 2:
        style.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6fa")]))
    table.setStyle(TableStyle(style))
    return table

def _kpi_card(label, value, accent):
    inner = Table(
        [[Paragraph(f'<font size=7 color="#666666">{label}</font>')],
         [Paragraph(f'<font size=15 color="#1a1a1a"><b>{value}</b></font>')]],
        colWidths=[3.1 * cm],
    )
    inner.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("LINEABOVE", (0, 0), (-1, 0), 3, accent),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fafafa")),
    ]))
    return inner

def _build_kpi_row(a):
    risk_col = _risk_color(a["overall_risk"])
    cards = [
        _kpi_card("TEMPERATURE", f"{a['temperature']}\u00b0C", BRAND_NAVY),
        _kpi_card("RAINFALL (6H)", f"{round(a['rainfall'], 1)} mm", BRAND_NAVY),
        _kpi_card("WIND SPEED", f"{a['windspeed']} km/h", BRAND_NAVY),
        _kpi_card("OVERALL RISK", a["overall_risk"], risk_col),
        _kpi_card("RISK SCORE", f"{round(a['risk_score'], 1)}", risk_col),
    ]
    row = Table([cards], colWidths=[3.3 * cm] * 5, hAlign="LEFT")
    row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return row

def _build_risk_table(a):
    rows = [
        ["Hazard", "Current Risk", "Prediction"],
        ["Flood", a["flood_risk"], a["flood_prediction"]],
        ["Earthquake", a["earthquake_risk"], a["earthquake_prediction"]],
        ["Volcano", a["volcano_risk"], a["volcano_prediction"]],
    ]
    table = Table(rows, colWidths=[5 * cm, 4.5 * cm, 4.5 * cm], hAlign="LEFT")
    style_cmds = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]
    for row_idx, cur_key, pred_key in [(1, "flood_risk", "flood_prediction"),
                                        (2, "earthquake_risk", "earthquake_prediction"),
                                        (3, "volcano_risk", "volcano_prediction")]:
        for col_idx, key in [(1, cur_key), (2, pred_key)]:
            level = a[key]
            style_cmds.append(("BACKGROUND", (col_idx, row_idx), (col_idx, row_idx), _risk_color(level)))
            style_cmds.append(("TEXTCOLOR", (col_idx, row_idx), (col_idx, row_idx), _risk_text_color(level)))
            style_cmds.append(("FONTNAME", (col_idx, row_idx), (col_idx, row_idx), "Helvetica-Bold"))
    table.setStyle(TableStyle(style_cmds))
    return table

def _capacity_summary(r):
    if "beds_available" in r:
        return f"{r['beds_available']}/{r['capacity']} beds"
    if "fleet_size" in r:
        return f"{r['ambulances_available']}/{r['fleet_size']} ambulances"
    if "current_occupants" in r:
        return f"{max(0, r['capacity'] - r['current_occupants'])}/{r['capacity']} free"
    if "personnel" in r:
        return f"{max(0, r['personnel'] - r['deployed'])}/{r['personnel']} available"
    if "blood_units_available" in r:
        return f"{r['blood_units_available']} units"
    if "volunteers" in r:
        return f"{max(0, r['volunteers'] - r['deployed'])}/{r['volunteers']} available"
    return "-"

def _build_resource_detail_table(a):
    groups = [
        ("Hospital", a["hospitals"], 5),
        ("Shelter", a["shelters"], 3),
        ("Food/Relief", a["food_places"], 3),
        ("Ambulance Stn.", a["ambulance_stations"], 3),
        ("Police", a["police_stations"], 3),
        ("Fire", a["fire_stations"], 3),
        ("Blood Bank", a["blood_banks"], 3),
        ("NGO", a["ngos"], 3),
        ("Rescue Team", a["rescue_teams"], 3),
        ("Kitchen", a["community_kitchens"], 3),
    ]
    rows = [["Category", "Name", "Dist (km)", "ETA (min)", "Availability", "Load %", "Status", "Src"]]
    for label, items, top_n in groups:
        for r in items[:top_n]:
            rows.append([
                label, r["name"], f"{r['distance_km']}", f"{r.get('travel_time_min', '-')}",
                _capacity_summary(r), f"{r.get('occupancy_pct', '-')}", r.get("status", "-"),
                "Live" if r.get("source") == "live" else "Est.",
            ])
    return _pdf_table(
        rows,
        col_widths=[2.0 * cm, 4.1 * cm, 1.3 * cm, 1.3 * cm, 2.5 * cm, 1.1 * cm, 2.5 * cm, 1.0 * cm],
        col_align=["LEFT", "LEFT", "CENTER", "CENTER", "LEFT", "CENTER", "LEFT", "CENTER"],
        repeat_header=True,
    )

def _build_location_map_png(analysis, path="location_map.png", dark_theme=False):
    from matplotlib.patches import Circle as RangeCircle

    a = analysis
    lat0, lon0 = a["lat"], a["lon"]

    groups = [
        ("Hospitals", a.get("hospitals", []), "#c0392b", "o"),
        ("Shelters", a.get("shelters", []), "#9b59b6", "s"),
        ("Food/Relief", a.get("food_places", []), "#e67e22", "^"),
        ("Ambulance Stns.", a.get("ambulance_stations", []), "#16a085", "P"),
        ("Police", a.get("police_stations", []), "#2980b9", "X"),
        ("Fire", a.get("fire_stations", []), "#d35400", "*"),
        ("Blood Banks", a.get("blood_banks", []), "#e91e63", "D"),
        ("NGOs", a.get("ngos", []), "#27ae60", "v"),
        ("Rescue Teams", a.get("rescue_teams", []), "#1abc9c", "v"),
        ("Kitchens", a.get("community_kitchens", []), "#f1c40f", "p"),
    ]

    background = "#0f1117" if dark_theme else "white"
    panel = "#171a22" if dark_theme else "white"
    foreground = "#f8fafc" if dark_theme else "#111827"
    muted = "#94a3b8" if dark_theme else "#666666"
    grid_color = "#334155" if dark_theme else "#d6dbe1"
    fig, ax = plt.subplots(figsize=(8.2, 6.2))
    fig.patch.set_facecolor(background)
    ax.set_facecolor(panel)

    for radius_km, style in [(5, ":"), (10, "--"), (20, "-")]:
        ax.add_patch(RangeCircle((0, 0), radius_km, fill=False, linestyle=style, edgecolor=muted, linewidth=1.2, alpha=.75, zorder=1))
        ax.text(0, radius_km + 0.45, f"{radius_km} km", fontsize=8, color=muted, ha="center", fontweight="600")

    for label, items, color, marker in groups:
        if not items:
            continue
        xs, ys = [], []
        for r in items[:5]:
            dx = (r["lon"] - lon0) * 111.0 * cos(radians(lat0))
            dy = (r["lat"] - lat0) * 111.0
            xs.append(dx)
            ys.append(dy)
        ax.scatter(xs, ys, c=color, marker=marker, s=64, label=label, edgecolors=background, linewidths=1, alpha=.92, zorder=3)

    ax.scatter([0], [0], c="#38bdf8", marker="*", s=300, zorder=5, edgecolors="white", linewidths=1.2)
    ax.annotate("Disaster Location", (0, 0), textcoords="offset points", xytext=(10, 10), fontsize=10, color=foreground, fontweight="bold", bbox={"boxstyle": "round,pad=.3", "facecolor": panel, "edgecolor": "#38bdf8", "alpha": .9})

    extent = 22
    ax.set_xlim(-extent, extent)
    ax.set_ylim(-extent, extent)
    ax.set_aspect("equal")
    ax.set_xlabel("East-West Distance (km)", color=muted, labelpad=8)
    ax.set_ylabel("North-South Distance (km)", color=muted, labelpad=8)
    ax.set_title(f"Location & Nearby Emergency Resources — {a['district']}", color=foreground, fontsize=15, fontweight="bold", pad=16)
    if any(items for _, items, _, _ in groups):
        legend = ax.legend(loc="upper left", fontsize=8, framealpha=.95, ncol=2, borderpad=.7, columnspacing=1.1)
        legend.get_frame().set_facecolor("#1e293b" if dark_theme else "white")
        legend.get_frame().set_edgecolor("#475569" if dark_theme else "#d1d5db")
        for text in legend.get_texts():
            text.set_color(foreground)
    ax.tick_params(colors=muted, labelsize=9)
    ax.grid(color=grid_color, alpha=.45, linewidth=.7)
    for spine in ax.spines.values():
        spine.set_color("#475569" if dark_theme else "#1f2937")

    plt.tight_layout(pad=1.2)
    plt.savefig(path, dpi=150)
    plt.close(fig)
    return path

def _hyperlink(url, label, styles):
    return Paragraph(f'<link href="{url}" color="#1a73e8"><u>{label}</u></link>', styles["Normal"])

def _pdf_footer(canvas, doc_):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#dddddd"))
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.35 * cm, A4[0] - 2 * cm, 1.35 * cm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1 * cm, "Generated by Disaster Copilot AI")
    canvas.drawCentredString(A4[0] / 2, 1 * cm, datetime.datetime.now().strftime("%d %b %Y, %I:%M %p"))
    canvas.drawRightString(A4[0] - 2 * cm, 1 * cm, f"Page {doc_.page}")
    canvas.restoreState()

def create_pdf(analysis):
    a = analysis
    styles = _pdf_styles()
    doc = SimpleDocTemplate(
        "report.pdf", pagesize=A4,
        topMargin=1.4 * cm, bottomMargin=1.6 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    content = []

    content.append(Spacer(1, 20))
    content.append(_build_logo_drawing())
    content.append(Spacer(1, 8))
    content.append(Paragraph("DISASTER COPILOT", styles["ReportTitle"]))
    content.append(Paragraph("Disaster Analysis &amp; Emergency Response Report", styles["ReportSubtitle"]))
    content.append(Spacer(1, 16))

    risk_banner = Table([[f"OVERALL RISK LEVEL: {a['overall_risk']}"]], colWidths=[14 * cm])
    risk_banner.hAlign = "CENTER"
    risk_banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), _risk_color(a["overall_risk"])),
        ("TEXTCOLOR", (0, 0), (-1, -1), _risk_text_color(a["overall_risk"])),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTSIZE", (0, 0), (-1, -1), 14),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    content.append(risk_banner)
    content.append(Spacer(1, 18))

    cover_info = _pdf_table([
        ["Location", f"{a['district']}, {a['state']}, {a['country']}"],
        ["Coordinates", f"{a['lat']}, {a['lon']}"],
        ["Report Date", a["current_date"]],
        ["Report Time", a["current_time"]],
    ], col_widths=[4 * cm, 10 * cm], header=False, zebra=False)
    cover_info.hAlign = "CENTER"
    content.append(cover_info)
    content.append(Spacer(1, 16))

    content.append(Paragraph("Executive Summary", styles["SectionHeading"]))
    content.append(Paragraph(get_executive_summary(a), styles["Normal"]))
    content.append(Spacer(1, 10))
    content.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#dddddd")))
    content.append(Spacer(1, 4))
    content.append(Paragraph(
        "Generated by Disaster Copilot, a predictive multi-agent early-warning and emergency "
        "response system combining live environmental data with modeled emergency-resource estimates.",
        styles["SmallGray"],
    ))
    content.append(PageBreak())

    content.append(KeepTogether([
        Paragraph("Key Metrics", styles["SectionHeading"]),
        _build_kpi_row(a),
    ]))
    content.append(Spacer(1, 10))

    content.append(Paragraph("1. Location &amp; Climatic Zone", styles["SectionHeading"]))
    content.append(_pdf_table([
        ["Field", "Value"],
        ["District", a["district"]], ["State / Region", a["state"]], ["Country", a["country"]],
        ["Coordinates", f"{a['lat']}, {a['lon']}"], ["Climatic Zone", a["zone"]],
        ["Common Disaster Types", ", ".join(a["disasters"])],
    ], col_widths=[5 * cm, 9 * cm]))
    content.append(Spacer(1, 10))

    content.append(Paragraph("2. Location Map", styles["SectionHeading"]))
    try:
        map_path = _build_location_map_png(a)
        content.append(Image(map_path, width=13 * cm, height=12.4 * cm))
    except Exception as e:
        log_error("Location map generation failed; continuing without it.", exc=e)
    content.append(Spacer(1, 10))

    content.append(KeepTogether([
        Paragraph("3. Disaster Risk Assessment &amp; Prediction", styles["SectionHeading"]),
        _build_risk_table(a),
        Spacer(1, 6),
        Paragraph(f"<b>Computed Risk Score:</b> {round(a['risk_score'], 2)}", styles["Normal"]),
    ]))
    content.append(Spacer(1, 10))

    content.append(Paragraph("4. 24-Hour Forecast Charts", styles["SectionHeading"]))
    chart_cells = []
    if a["rain_24h"]:
        plt.figure(figsize=(4.2, 2.6))
        plt.plot(a["rain_24h"], color="#1a73e8")
        plt.title("Rainfall Forecast (mm)", fontsize=9)
        plt.xlabel("Hours", fontsize=8)
        plt.ylabel("mm", fontsize=8)
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig("rain.png", dpi=150)
        plt.close()
        chart_cells.append(Image("rain.png", width=7.8 * cm, height=4.8 * cm))
    if a["temp_24h"]:
        plt.figure(figsize=(4.2, 2.6))
        plt.plot(a["temp_24h"], color="#e67e22")
        plt.title("Temperature Forecast (\u00b0C)", fontsize=9)
        plt.xlabel("Hours", fontsize=8)
        plt.ylabel("\u00b0C", fontsize=8)
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig("temp.png", dpi=150)
        plt.close()
        chart_cells.append(Image("temp.png", width=7.8 * cm, height=4.8 * cm))
    if chart_cells:
        charts_row = Table([chart_cells], colWidths=[8 * cm] * len(chart_cells))
        charts_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        content.append(charts_row)
    content.append(Spacer(1, 8))

    content.append(PageBreak())
    content.append(Paragraph("5. Emergency Response Summary", styles["SectionHeading"]))

    if a["mas_active"]:
        resource_groups = [
            ("Hospitals & Clinics", a["hospitals"]), ("Shelters", a["shelters"]),
            ("Food & Relief Resources", a["food_places"]), ("Ambulance Stations", a["ambulance_stations"]),
            ("Police Stations", a["police_stations"]), ("Fire Stations", a["fire_stations"]),
            ("Blood Banks", a["blood_banks"]), ("NGOs / Aid Organizations", a["ngos"]),
            ("Rescue Teams", a["rescue_teams"]), ("Community Kitchens", a["community_kitchens"]),
        ]
        summary_rows = [["Resource Type", "Live", "Estimated", "Total"]]
        for label, items in resource_groups:
            live_count = sum(1 for x in items if x.get("source") == "live")
            summary_rows.append([label, str(live_count), str(len(items) - live_count), str(len(items))])
        content.append(_pdf_table(summary_rows, col_widths=[6 * cm, 2.5 * cm, 2.7 * cm, 2.3 * cm],
                                   col_align=["LEFT", "CENTER", "CENTER", "CENTER"], repeat_header=True))
        content.append(Spacer(1, 10))

        content.append(Paragraph("Detailed Resource Availability", styles["Heading3"]))
        content.append(_build_resource_detail_table(a))
        content.append(Spacer(1, 10))

        content.append(Paragraph(f"<b>Smart Safe Route:</b> {' &rarr; '.join(a['safe_path'])}", styles["Normal"]))
        content.append(Spacer(1, 3))
        content.append(_hyperlink(a["evacuation_url"], "Open Evacuation Route in Google Maps", styles))
        if a["hospital_routes"]:
            content.append(Spacer(1, 3))
            for r in a["hospital_routes"][:3]:
                content.append(_hyperlink(r["url"], f"Ambulance route from {r['name']}", styles))
    else:
        content.append(Paragraph(
            "Risk levels are low. The emergency response system is on standby and was not "
            "activated for this analysis.",
            styles["Normal"],
        ))
    content.append(Spacer(1, 10))

    content.append(Paragraph("6. Recommendations", styles["SectionHeading"]))
    bullet_items = [ListItem(Paragraph(b, styles["Normal"]), leftIndent=10) for b in get_recommendation_bullets(a)]
    content.append(ListFlowable(bullet_items, bulletType="bullet"))
    content.append(Spacer(1, 10))

    level_label, _ = get_preparedness_level(a)
    content.append(Paragraph("7. Conclusion", styles["SectionHeading"]))
    content.append(Paragraph(f"<b>Preparedness Level:</b> {level_label}", styles["Normal"]))
    content.append(Spacer(1, 4))
    content.append(Paragraph(get_conclusion_text(a), styles["Normal"]))
    content.append(Spacer(1, 12))

    content.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#dddddd")))
    content.append(Spacer(1, 4))
    content.append(Paragraph(
        "Note: Where live OpenStreetMap coverage was insufficient for a resource category, this "
        "report supplements it with clearly-marked modeled estimates (see 'Src'/'Source' columns "
        "above) so response planning is not left with gaps.",
        styles["SmallGray"],
    ))

    doc.build(content, onFirstPage=_pdf_footer, onLaterPages=_pdf_footer)

    with open("report.pdf", "rb") as f:
        return f.read()