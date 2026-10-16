# ui/components.py
import re
import streamlit as st

# Import configuration mappings
from config.settings import _RESOURCE_TYPE_STYLES, _STATUS_CLASS

# =========================================================
#  PREDICTION TAB COMPONENTS
# =========================================================
_RISK_ICONS = {
    "flood": "🌊", "landslide": "⛰️", "cyclone": "🌀", "heatwave": "🌡️",
    "drought": "🏜️", "earthquake": "🌍", "volcano": "🌋",
}

_LEVEL_CLASS = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low", "NONE": "none"}

def _dp_badge_html(level):
    cls = _LEVEL_CLASS.get(level, "none")
    return f"<span class='dp-badge dp-badge-{cls}'>{level}</span>"

def _dp_bar_html(label, pct, cls):
    pct = max(0, min(100, pct))
    return (
        f'<div class="dp-bar-row"><div class="dp-bar-label"><span>{label}</span><span>{pct}%</span></div>'
        f'<div class="dp-bar-track"><div class="dp-bar-fill dp-bar-fill-{cls}" style="width:{pct}%;"></div></div></div>'
    )

def _render_hazard_explain(detail, caveat=None):
    """Shared 'why' block: probability, confidence, reasons, and
    recommended actions for a single hazard prediction."""
    with st.expander("🔎 Why this prediction? / Recommended actions"):
        if caveat:
            st.caption(caveat)
        st.markdown("**Contributing factors**")
        for r in detail["reasons"]:
            st.markdown(f"- {r}")
        st.markdown("**Recommended actions**")
        for act in detail["actions"]:
            st.markdown(f"- {act}")

def _render_hazard_card(key, label, detail, caveat=None, extra_lines=None):
    """One self-contained hazard card: icon, name, risk badge, expected
    window, probability + confidence bars, then the existing
    'why this prediction' expander underneath."""
    level = detail["level"]
    cls = _LEVEL_CLASS.get(level, "none")
    icon = _RISK_ICONS.get(key, "⚠️")

    card_html = f"""
    <div class="dp-card dp-card-{cls}">
        <div class="dp-card-top">
            <div class="dp-card-heading">
                <span class="dp-card-icon">{icon}</span>
                <div>
                    <div class="dp-card-name">{label}</div>
                    <div class="dp-card-window">Expected: {detail['expected_window']}</div>
                </div>
            </div>
            {_dp_badge_html(level)}
        </div>
        {_dp_bar_html("Probability", detail['probability_pct'], cls)}
        {_dp_bar_html("Model confidence", detail['confidence_pct'], "conf")}
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

    if extra_lines:
        for line in extra_lines:
            st.caption(line)

    _render_hazard_explain(detail, caveat=caveat)


# =========================================================
#  EMERGENCY RESPONSE COMPONENTS
# =========================================================
def _get_resource_style(resource_type):
    return _RESOURCE_TYPE_STYLES.get(resource_type, {
        "color": "#5a6070", "bg": "#f5f7fa", "icon": "📍"
    })

def _resource_display_name(name):
    """Remove internal simulation suffixes from names shown to users."""
    return re.sub(r"\s+\(\d+\)$", "", str(name)).strip()

def _capacity_bar_html(label, current, total, color_class="er-capacity-fill-green"):
    pct = min(100, max(0, round((current / total) * 100))) if total > 0 else 0
    return (
        f'<div class="er-capacity-row"><span class="er-capacity-label">{label}</span>'
        f'<div class="er-capacity-track"><div class="er-capacity-fill {color_class}" style="width:{pct}%;"></div></div>'
        f'<span class="er-capacity-value">{current}/{total}</span></div>'
    )

def _render_resource_card(r):
    """Modern card-based resource display with visual capacity indicators."""
    style = _get_resource_style(r.get("type", ""))
    source_badge = (
        '<span class="er-source er-source-live">🟢 Live Data</span>'
        if r.get("source") == "live"
        else '<span class="er-source er-source-est">🔧 Estimated</span>'
    )
    status = r.get("status", "Operational")
    status_class = _STATUS_CLASS.get(status, "er-status-operational")
    display_name = _resource_display_name(r.get("name", "Resource"))

    # Build capacity bars based on resource type
    capacity_html = ""
    if "beds_available" in r:
        occ_pct = r.get("occupancy_pct", 0)
        bar_color = "er-capacity-fill-red" if occ_pct > 80 else "er-capacity-fill-yellow" if occ_pct > 50 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Beds", r["beds_available"], r["capacity"], bar_color)
        if "icu_beds" in r:
            icu_pct = (r["icu_beds"] - r["icu_available"]) / r["icu_beds"] * 100 if r["icu_beds"] > 0 else 0
            icu_color = "er-capacity-fill-red" if icu_pct > 80 else "er-capacity-fill-yellow" if icu_pct > 50 else "er-capacity-fill-blue"
            capacity_html += _capacity_bar_html("ICU", r["icu_available"], r["icu_beds"], icu_color)
    elif "fleet_size" in r:
        avail = r.get("ambulances_available", 0)
        bar_color = "er-capacity-fill-red" if avail < 2 else "er-capacity-fill-yellow" if avail < 4 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Available", avail, r["fleet_size"], bar_color)
    elif "current_occupants" in r:
        free = max(0, r["capacity"] - r["current_occupants"])
        bar_color = "er-capacity-fill-red" if free < 20 else "er-capacity-fill-yellow" if free < 50 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Free Space", free, r["capacity"], bar_color)
    elif "personnel" in r:
        avail = max(0, r["personnel"] - r.get("deployed", 0))
        bar_color = "er-capacity-fill-red" if avail < 5 else "er-capacity-fill-yellow" if avail < 15 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Available", avail, r["personnel"], bar_color)
    elif "blood_units_available" in r:
        units = r["blood_units_available"]
        bar_color = "er-capacity-fill-red" if units < 200 else "er-capacity-fill-yellow" if units < 500 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Blood Units", units, max(units, 1000), bar_color)
    elif "volunteers" in r:
        avail = max(0, r["volunteers"] - r.get("deployed", 0))
        bar_color = "er-capacity-fill-red" if avail < 5 else "er-capacity-fill-yellow" if avail < 15 else "er-capacity-fill-green"
        capacity_html += _capacity_bar_html("Available", avail, r["volunteers"], bar_color)

    # Contact & address
    contact_html = ""
    if r.get("contact"):
        contact_html += f'<div class="er-card-meta-item">📞 {r["contact"]}</div>'
    if r.get("address"):
        contact_html += f'<div class="er-card-meta-item">📍 {r["address"][:60]}{"..." if len(r.get("address","")) > 60 else ""}</div>'
    if r.get("last_updated"):
        contact_html += f'<div class="er-card-meta-item">⟳ Updated {r["last_updated"]}</div>'

    card_html = f"""<div class="er-card">
        <div class="er-card-header">
            <div style="display:flex;align-items:center;gap:10px;">
                <span style="font-size:1.6rem;">{style["icon"]}</span>
                <div>
                    <div class="er-card-name">{display_name}</div>
                    <div style="display:flex;gap:6px;margin-top:4px;align-items:center;">
                        <span class="er-card-type" style="background:{style["bg"]};color:{style["color"]};">{r.get("type", "Resource")}</span>{source_badge}
                    </div>
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:0.85rem;font-weight:800;color:#f8fafc;">{r["distance_km"]} km</div>
                <div style="font-size:0.72rem;color:#a8b3c2;">~{r.get("travel_time_min", "?")} min</div>
            </div>
        </div>
        <div class="er-card-meta">{contact_html}</div>{capacity_html}
        <span class="er-status {status_class}"><span style="width:7px;height:7px;border-radius:50%;background:currentColor;opacity:0.7;"></span>{status} ({r.get("occupancy_pct", "?")}% load)</span>
    </div>"""
    st.markdown(card_html, unsafe_allow_html=True)


def _render_quick_stats(analysis):
    """Summary statistics cards at the top of the response tab."""
    resources = (
        analysis["hospitals"] + analysis["food_places"] + analysis["shelters"]
        + analysis["ambulance_stations"] + analysis["police_stations"]
        + analysis["fire_stations"] + analysis["blood_banks"]
        + analysis["ngos"] + analysis["rescue_teams"] + analysis["community_kitchens"]
    )
    live_count = sum(1 for r in resources if r.get("source") == "live")
    est_count = len(resources) - live_count

    # Count hospitals with limited/overwhelmed status
    stressed = sum(1 for h in analysis["hospitals"] if h.get("status") in ["Limited Capacity", "Overwhelmed"])

    stats = [
        ("🏥", "Hospitals", len(analysis["hospitals"])),
        ("🏠", "Shelters", len(analysis["shelters"])),
        ("🚑", "Ambulance Stns", len(analysis["ambulance_stations"])),
        ("🟢", "Live Sources", live_count),
        ("🔧", "Est. Sources", est_count),
        ("⚠️", "Stressed", stressed),
    ]

    cards_html = "".join(
        f'<div class="er-stat-card"><div class="er-stat-icon">{icon}</div>'
        f'<div class="er-stat-value">{value}</div><div class="er-stat-label">{label}</div></div>'
        for icon, label, value in stats
    )
    st.markdown(f'<div class="er-quickstats">{cards_html}</div>', unsafe_allow_html=True)


def _render_resource_group(title, icon, resources, expanded=False, error=None):
    """Render one resource category in an isolated, consistently sized group."""
    with st.expander(f"{icon} {title}  ·  {len(resources)} available", expanded=expanded):
        if error and not resources:
            st.error(f"⚠️ {error}")
        if not resources:
            st.caption(f"No {title.lower()} found for this response area.")
            return

        columns = st.columns(2)
        for index, resource in enumerate(resources):
            with columns[index % 2]:
                _render_resource_card(resource)


def _render_ambulance_section(ambulance_info):
    """Clean ambulance dispatch cards."""
    for a in ambulance_info:
        available = a["total"] - a["dispatched"]
        status_color = "#c0392b" if available < 2 else "#e2a712" if available < 4 else "#27ae60"
        st.markdown(f"""
        <div class="er-ambulance-card">
            <div class="er-ambulance-name">🏥 {_resource_display_name(a["name"])}</div>
            <div class="er-ambulance-stats">
                <div class="er-ambulance-stat">
                    <div class="er-ambulance-stat-num">{a["total"]}</div>
                    <div class="er-ambulance-stat-label">Total</div>
                </div>
                <div class="er-ambulance-stat">
                    <div class="er-ambulance-stat-num" style="color:{status_color};">{available}</div>
                    <div class="er-ambulance-stat-label">Available</div>
                </div>
                <div class="er-ambulance-stat">
                    <div class="er-ambulance-stat-num">{a["dispatched"]}</div>
                    <div class="er-ambulance-stat-label">Dispatched</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


def _render_route_section(analysis):
    """Evacuation routes with styled cards."""
    # Safe path
    if analysis.get("safe_path"):
        path_steps = ""
        for i, step in enumerate(analysis["safe_path"]):
            path_steps += f'<span class="er-safe-path-step">{step}</span>'
            if i < len(analysis["safe_path"]) - 1:
                path_steps += '<span class="er-safe-path-arrow">→</span>'
        st.markdown(f"""
        <div class="er-section-title">🛣️ Smart Safe Route</div>
        <div class="er-safe-path">{path_steps}</div>
        """, unsafe_allow_html=True)

    # Google Maps evacuation route
    if analysis.get("evacuation_url"):
        st.markdown(f"""
        <div class="er-route-card">
            <div class="er-route-title">🗺️ Evacuation Route (Google Maps)</div>
            <div style="font-size:0.8rem;color:#a8b3c2;">Navigate from your location to the nearest safe zone</div>
            <a href="{analysis["evacuation_url"]}" target="_blank" class="er-route-link">
                🗺️ Open in Google Maps
            </a>
        </div>
        """, unsafe_allow_html=True)

    # Hospital routes
    if analysis.get("hospital_routes"):
        st.markdown('<div class="er-section-title">🚑 Ambulance Routes</div>', unsafe_allow_html=True)
        for r in analysis["hospital_routes"][:3]:
            st.markdown(f"""
            <div class="er-route-card" style="border-left-color:#16a085;">
                <div class="er-route-title">🚑 Route from {_resource_display_name(r["name"])}</div>
                <a href="{r["url"]}" target="_blank" class="er-route-link" style="background:#16a085;">
                    🗺️ View Route
                </a>
            </div>
            """, unsafe_allow_html=True)