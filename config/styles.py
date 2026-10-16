# config/styles.py
#Response_css, Home_css(334), Prediction_css(392), Analytics_css(476),Report_css(500) 
_RESPONSE_CSS = """
<style>
/* ── Base ── */
.er-container { font-family: 'Segoe UI', system-ui, sans-serif; }

/* ── Hero Banner ── */
.er-hero {
    background: linear-gradient(135deg, #1a3c6e 0%, #2c5aa0 50%, #1a3c6e 100%);
    border-radius: 16px;
    padding: 24px 28px;
    margin-bottom: 20px;
    color: white;
    box-shadow: 0 8px 32px rgba(26,60,110,0.25);
    position: relative;
    overflow: hidden;
}
.er-hero::before {
    content: "";
    position: absolute;
    top: -50%;
    right: -10%;
    width: 300px;
    height: 300px;
    background: rgba(255,255,255,0.03);
    border-radius: 50%;
}
.er-hero-title {
    font-size: 1.3rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin-bottom: 6px;
}
.er-hero-sub {
    font-size: 0.88rem;
    opacity: 0.85;
    line-height: 1.5;
}
.er-hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(255,255,255,0.15);
    backdrop-filter: blur(8px);
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-top: 12px;
}
.er-hero-badge .pulse {
    width: 8px;
    height: 8px;
    background: #2ecc71;
    border-radius: 50%;
    animation: pulse-dot 2s infinite;
}
@keyframes pulse-dot {
    0% { box-shadow: 0 0 0 0 rgba(46,204,113,0.7); }
    70% { box-shadow: 0 0 0 8px rgba(46,204,113,0); }
    100% { box-shadow: 0 0 0 0 rgba(46,204,113,0); }
}

/* ── Standby State ── */
.er-standby {
    background: linear-gradient(135deg, #27ae60, #1e8449);
    border-radius: 16px;
    padding: 28px;
    color: white;
    text-align: center;
    box-shadow: 0 6px 24px rgba(39,174,96,0.25);
}
.er-standby-icon { font-size: 3rem; margin-bottom: 10px; }
.er-standby-title { font-size: 1.2rem; font-weight: 700; margin-bottom: 6px; }
.er-standby-text { font-size: 0.88rem; opacity: 0.9; }

/* ── Section Headers ── */
.er-section-title {
    font-size: 1.05rem;
    font-weight: 800;
    color: #e8eef7;
    margin: 28px 0 14px 0;
    padding-bottom: 8px;
    border-bottom: 2px solid #2b3442;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ── Resource Cards ── */
.er-card {
    background: #171a22;
    border-radius: 14px;
    border: 1px solid #2b3442;
    padding: 18px 20px;
    margin-bottom: 12px;
    box-shadow: 0 8px 22px rgba(0,0,0,0.16);
    transition: all 0.2s ease;
}
.er-card:hover {
    box-shadow: 0 10px 28px rgba(0,0,0,0.28);
    transform: translateY(-1px);
}
.er-card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;
    flex-wrap: wrap;
    gap: 8px;
}
.er-card-name {
    font-weight: 750;
    font-size: 1.0rem;
    color: #f8fafc;
    line-height: 1.3;
}
.er-card-type {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 3px 10px;
    border-radius: 6px;
    white-space: nowrap;
}
.er-card-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 12px;
}
.er-card-meta-item {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.78rem;
    color: #cbd5e1;
    background: #222936;
    padding: 4px 10px;
    border-radius: 6px;
}
.er-card-address {
    font-size: 0.82rem;
    color: #a8b3c2;
    margin-bottom: 10px;
    line-height: 1.4;
}

/* ── Capacity Bars ── */
.er-capacity-row {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 6px;
}
.er-capacity-label {
    font-size: 0.75rem;
    color: #a8b3c2;
    min-width: 90px;
    flex-shrink: 0;
}
.er-capacity-track {
    flex: 1;
    height: 8px;
    background: #303948;
    border-radius: 4px;
    overflow: hidden;
}
.er-capacity-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.5s ease;
}
.er-capacity-fill-green { background: linear-gradient(90deg, #2ecc71, #27ae60); }
.er-capacity-fill-yellow { background: linear-gradient(90deg, #f1c40f, #e2a712); }
.er-capacity-fill-red { background: linear-gradient(90deg, #e74c3c, #c0392b); }
.er-capacity-fill-blue { background: linear-gradient(90deg, #3498db, #2980b9); }
.er-capacity-value {
    font-size: 0.75rem;
    font-weight: 700;
    color: #e8eef7;
    min-width: 50px;
    text-align: right;
}

/* ── Status Badge ── */
.er-status {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.78rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
    margin-top: 8px;
}
.er-status-operational { background: #e9f9ef; color: #1e8449; }
.er-status-limited { background: #fdf3da; color: #8a6206; }
.er-status-overwhelmed { background: #fdecea; color: #c0392b; }

/* ── Source Badge ── */
.er-source {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.7rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 4px;
}
.er-source-live { background: #123225; color: #86efac; border: 1px solid #286044; }
.er-source-est { background: #252d3a; color: #cbd5e1; border: 1px solid #465365; }

/* ── Quick Stats Row ── */
.er-quickstats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
    margin: 18px 0;
}
.er-stat-card {
    background: #171a22;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
    border: 1px solid #2b3442;
    box-shadow: 0 4px 14px rgba(0,0,0,0.14);
}
.er-stat-icon { font-size: 1.6rem; margin-bottom: 6px; }
.er-stat-value { font-size: 1.3rem; font-weight: 800; color: #f8fafc; }
.er-stat-label { font-size: 0.72rem; color: #a8b3c2; margin-top: 2px; text-transform: uppercase; letter-spacing: 0.03em; }

/* ── Route Cards ── */
.er-route-card {
    background: linear-gradient(135deg, #1c2430, #17202b);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 10px;
    border-left: 4px solid #2c5aa0;
}
.er-route-title { font-weight: 700; font-size: 0.92rem; color: #f8fafc; margin-bottom: 4px; }
.er-route-link {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #2c5aa0;
    color: white;
    padding: 8px 16px;
    border-radius: 8px;
    text-decoration: none;
    font-size: 0.82rem;
    font-weight: 600;
    margin-top: 8px;
    transition: background 0.2s;
}
.er-route-link:hover { background: #1a3c6e; }

/* ── Safe Path ── */
.er-safe-path {
    background: linear-gradient(135deg, #123225, #163d2d);
    border-radius: 12px;
    padding: 16px 20px;
    border: 1px solid #bfe8cf;
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}
.er-safe-path-step {
    background: #1f2937;
    padding: 6px 14px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    color: #86efac;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.er-safe-path-arrow { color: #27ae60; font-size: 1.2rem; font-weight: 700; }

/* ── Expandable Sections ── */
.er-expander-header {
    font-weight: 700;
    font-size: 0.95rem;
    color: #e8eef7;
    display: flex;
    align-items: center;
    gap: 8px;
}
.er-expander-count {
    background: #eef2f7;
    color: #5a6070;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    margin-left: auto;
}

/* ── Ambulance Dispatch ── */
.er-ambulance-card {
    background: #171a22;
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 10px;
    border: 1px solid #2b3442;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}
.er-ambulance-name { font-weight: 700; font-size: 0.9rem; color: #f8fafc; }
.er-ambulance-stats { display: flex; gap: 16px; }
.er-ambulance-stat { text-align: center; }
.er-ambulance-stat-num { font-size: 1.1rem; font-weight: 800; color: #2c5aa0; }
.er-ambulance-stat-label { font-size: 0.68rem; color: #a8b3c2; text-transform: uppercase; }

/* ── Disclaimer ── */
.er-disclaimer {
    background: #2b2414;
    border: 1px solid #725d23;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 0.78rem;
    color: #f5d58a;
    line-height: 1.5;
    margin-bottom: 18px;
}
</style>
"""

_HOME_CSS = """
<style>
.dc-map-caption { color: #8a8f98; font-size: 0.85rem; margin-top: -6px; margin-bottom: 10px; }
.dc-updated { text-align: right; color: #8a8f98; font-size: 0.8rem; padding-top: 6px; }
.dc-legend-row { display: flex; align-items: center; gap: 18px; justify-content: center;
    margin-top: 10px; padding: 8px 4px; }
.dc-legend-item { display: flex; align-items: center; gap: 6px; font-size: 0.82rem; color: #cbd5e1; }
.dc-dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
.dc-side-heading { font-weight: 700; font-size: 0.95rem; margin-bottom: 8px; }
.dc-hotspot { display: flex; justify-content: space-between; align-items: center;
    padding: 8px 12px; margin-bottom: 6px; border-radius: 8px; background: #171a22; border: 1px solid #2b3442;
    font-size: 0.85rem; }
.dc-hotspot-rank { color: #94a3b8; font-weight: 700; margin-right: 8px; }
.dc-hotspot-score { font-weight: 700; color: #fb7185; }
.dc-location-card { margin-top: 10px; padding: 16px; border-radius: 12px; background: #171a22; border: 1px solid #2b3442; }
.dc-location-name { color: #f8fafc; font-size: 1rem; font-weight: 800; }
.dc-location-meta { color: #a8b3c2; font-size: .78rem; margin-top: 5px; line-height: 1.5; }
.dc-location-risk { display: inline-block; margin-top: 12px; padding: 5px 11px; border-radius: 999px; background: #1d4ed8; color: #dbeafe; font-size: .75rem; font-weight: 800; }
.dc-stat-box { margin-top: 14px; padding: 16px; border-radius: 10px;
    background: linear-gradient(135deg,#1a3c6e,#2c5aa0); color: white; text-align: center; }
.dc-stat-num { font-size: 1.7rem; font-weight: 800; line-height: 1; }
.dc-stat-label { font-size: 0.75rem; opacity: 0.85; margin-top: 4px; }
.dc-watch-summary { margin: 18px 0 12px; padding: 14px 16px; border-radius: 10px;
    background: #171a22; border: 1px solid #334155; color: #cbd5e1; font-size: .84rem; }
.dc-alert-card { min-height: 168px; padding: 16px; margin-bottom: 12px; border-radius: 12px;
    background: #171a22; border: 1px solid #334155; }
.dc-alert-card.red { border-left: 5px solid #ef4444; }
.dc-alert-card.orange { border-left: 5px solid #f97316; }
.dc-alert-card.green { border-left: 5px solid #facc15; }
.dc-alert-top { display: flex; justify-content: space-between; gap: 8px; align-items: center; }
.dc-alert-type { color: #f8fafc; font-weight: 800; font-size: .9rem; }
.dc-alert-level { border-radius: 999px; padding: 3px 9px; font-size: .68rem; font-weight: 800;
    background: #273244; color: #f8fafc; white-space: nowrap; }
.dc-alert-place { color: #e2e8f0; font-size: .86rem; font-weight: 700; margin-top: 10px; }
.dc-alert-meta { color: #94a3b8; font-size: .74rem; line-height: 1.5; margin-top: 6px; }
.dc-alert-link { display: inline-block; color: #7dd3fc !important; font-size: .74rem;
    font-weight: 700; margin-top: 9px; text-decoration: none; }
.dc-snapshot-banner { border-radius: 12px; padding: 16px 22px; display: flex;
    justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
    margin-bottom: 16px; color: white; }
.dc-snapshot-loc { font-weight: 700; font-size: 1.05rem; }
.dc-snapshot-coord { font-size: 0.8rem; opacity: 0.85; }
.dc-snapshot-risk { font-weight: 800; font-size: 0.9rem; padding: 5px 14px;
    border-radius: 20px; background: rgba(255,255,255,0.2); white-space: nowrap; }
.dc-metric-card { border-radius: 12px; padding: 18px 12px; text-align: center;
    border: 1px solid #2b3442; background: #171a22; }
.dc-metric-icon { font-size: 1.7rem; }
.dc-metric-label { font-size: 0.78rem; color: #cbd5e1; margin-top: 4px; }
.dc-metric-value { font-size: 1.2rem; font-weight: 800; margin-top: 4px; color: #f8fafc; }
.dc-risk-high { background: linear-gradient(135deg,#c0392b,#8e2418); border-color: #c0392b; }
.dc-risk-high .dc-metric-label, .dc-risk-high .dc-metric-value { color: white; }
.dc-risk-medium { background: linear-gradient(135deg,#f1c40f,#d4ac0d); border-color: #f1c40f; }
.dc-risk-medium .dc-metric-label, .dc-risk-medium .dc-metric-value { color: #4a3b00; }
.dc-risk-low { background: linear-gradient(135deg,#27ae60,#1e8449); border-color: #27ae60; }
.dc-risk-low .dc-metric-label, .dc-risk-low .dc-metric-value { color: white; }
</style>
"""

_PREDICTION_CSS = """
<style>
.dp-hero {
    border-radius: 16px; padding: 22px 26px; margin-bottom: 18px; color: white;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.10);
}
.dp-hero-high { background: linear-gradient(120deg,#c0392b,#8e2418); }
.dp-hero-medium { background: linear-gradient(120deg,#e2a712,#c98a0a); }
.dp-hero-low { background: linear-gradient(120deg,#1e8449,#166638); }
.dp-hero-title { font-size: 1.05rem; font-weight: 700; opacity: 0.92; letter-spacing: 0.02em; }
.dp-hero-sub { font-size: 0.85rem; opacity: 0.85; margin-top: 2px; }
.dp-hero-score { text-align: right; }
.dp-hero-score-num { font-size: 2.1rem; font-weight: 800; line-height: 1; }
.dp-hero-score-label { font-size: 0.72rem; opacity: 0.85; text-transform: uppercase; letter-spacing: 0.05em; }

.dp-alert-strip { display: flex; gap: 10px; overflow-x: auto; padding: 4px 2px 10px 2px; margin-bottom: 4px; }
.dp-alert-chip {
    flex: 0 0 auto; border-radius: 10px; padding: 10px 14px; min-width: 190px;
    color: white; box-shadow: 0 2px 8px rgba(0,0,0,0.12);
}
.dp-alert-chip-high { background: linear-gradient(135deg,#c0392b,#932a1c); }
.dp-alert-chip-medium { background: linear-gradient(135deg,#e2a712,#b9800a); }
.dp-alert-chip-title { font-weight: 700; font-size: 0.88rem; }
.dp-alert-chip-meta { font-size: 0.72rem; opacity: 0.9; margin-top: 3px; }
.dp-alert-clear {
    border-radius: 12px; padding: 14px 18px; background: linear-gradient(135deg,#123225,#163d2d);
    border: 1px solid #286044; color: #86efac; font-weight: 600; font-size: 0.9rem;
    display: flex; align-items: center; gap: 10px; margin-bottom: 4px;
}
.dp-section-title {
    font-size: 1.05rem; font-weight: 800; margin: 26px 0 10px 0; color: #e8eef7;
    display: flex; align-items: center; gap: 8px;
}
.dp-info-pill {
    display: inline-block; background: #252d3a; color: #cbd5e1; font-size: 0.74rem;
    padding: 3px 10px; border-radius: 999px; margin-bottom: 14px;
}

.dp-card {
    border-radius: 14px; border: 1px solid #e8eaee; padding: 16px 18px; margin-bottom: 14px;
    background: #171a22; border-color: #2b3442; box-shadow: 0 8px 22px rgba(0,0,0,0.16);
}
.dp-card-high { border-left: 5px solid #c0392b; }
.dp-card-medium { border-left: 5px solid #e2a712; }
.dp-card-low { border-left: 5px solid #3a8fd8; }
.dp-card-none { border-left: 5px solid #27ae60; }

.dp-card-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; }
.dp-card-heading { display: flex; align-items: center; gap: 10px; }
.dp-card-icon { font-size: 1.5rem; line-height: 1; }
.dp-card-name { font-weight: 750; font-size: 1.0rem; color: #f8fafc; }
.dp-card-window { font-size: 0.78rem; color: #a8b3c2; margin-top: 1px; }

.dp-badge {
    font-size: 0.72rem; font-weight: 800; padding: 4px 12px; border-radius: 999px;
    letter-spacing: 0.03em; white-space: nowrap;
}
.dp-badge-high { background: #fdecea; color: #c0392b; border: 1px solid #f3c2bd; }
.dp-badge-medium { background: #fdf3da; color: #8a6206; border: 1px solid #f0dca0; }
.dp-badge-low { background: #e8f2fc; color: #2367a5; border: 1px solid #bfdcf5; }
.dp-badge-none { background: #e9f9ef; color: #1e8449; border: 1px solid #bfe8cf; }

.dp-bar-row { margin-top: 12px; }
.dp-bar-label { display: flex; justify-content: space-between; font-size: 0.74rem; color: #cbd5e1; margin-bottom: 4px; }
.dp-bar-track { background: #303948; border-radius: 6px; height: 9px; overflow: hidden; }
.dp-bar-fill { height: 100%; border-radius: 6px; }
.dp-bar-fill-high { background: linear-gradient(90deg,#e0574a,#c0392b); }
.dp-bar-fill-medium { background: linear-gradient(90deg,#f0c04d,#e2a712); }
.dp-bar-fill-low { background: linear-gradient(90deg,#6ab0e8,#3a8fd8); }
.dp-bar-fill-none { background: linear-gradient(90deg,#5bc98a,#27ae60); }
.dp-bar-fill-conf { background: linear-gradient(90deg,#9aa5b1,#5f6b7a); }

.dp-weather-grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(140px,1fr)); gap: 12px; margin-bottom: 6px; }
.dp-weather-card {
    border-radius: 12px; padding: 14px; text-align: center; background: #171a22;
    border: 1px solid #2b3442;
}
.dp-weather-icon { font-size: 1.5rem; }
.dp-weather-label { font-size: 0.72rem; color: #a8b3c2; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.03em; }
.dp-weather-value { font-size: 1.15rem; font-weight: 800; color: #f8fafc; margin-top: 2px; }
</style>
"""

_ANALYTICS_CSS = """
<style>
.an-hero { background: linear-gradient(135deg,#172554,#1e3a8a 55%,#0f766e); border-radius: 18px; padding: 24px 28px; color: white; margin-bottom: 18px; box-shadow: 0 8px 26px rgba(15,23,42,.22); }
.an-hero-top { display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }
.an-hero-title { font-size:1.35rem; font-weight:800; }
.an-hero-sub { font-size:.85rem; opacity:.82; margin-top:5px; }
.an-hero-score { text-align:right; }
.an-hero-score-value { font-size:2rem; font-weight:900; line-height:1; }
.an-hero-score-label { font-size:.7rem; text-transform:uppercase; letter-spacing:.08em; opacity:.78; margin-top:5px; }
.an-kpi-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:16px 0 24px; }
.an-kpi { background:#171a22; border:1px solid #2b3240; border-radius:14px; padding:15px 16px; }
.an-kpi-label { color:#9ca8ba; font-size:.72rem; text-transform:uppercase; letter-spacing:.05em; }
.an-kpi-value { color:#f8fafc; font-size:1.35rem; font-weight:800; margin-top:5px; }
.an-kpi-note { color:#7f8da3; font-size:.72rem; margin-top:3px; }
.an-section { color:#f8fafc; font-size:1.05rem; font-weight:800; margin:24px 0 10px; }
.an-alert { background:#291b1b; border:1px solid #713f3f; color:#fecaca; border-radius:11px; padding:13px 16px; margin:8px 0; font-size:.84rem; }
.an-alert-head { display:flex; justify-content:space-between; gap:12px; font-weight:800; color:#fff1f2; }
.an-alert-meta { color:#fda4af; font-size:.75rem; margin-top:5px; }
.an-alert-detail { color:#fecdd3; line-height:1.5; margin-top:8px; }
.an-alert-actions { color:#fed7aa; line-height:1.5; margin-top:7px; }
@media (max-width: 800px) { .an-kpi-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
</style>
"""

_REPORT_CSS = """
<style>.report-hero{background:linear-gradient(135deg,#172554,#1e3a8a 55%,#0f766e);border-radius:18px;padding:22px 26px;color:white;margin-bottom:18px}.report-title{font-size:1.3rem;font-weight:800}.report-sub{font-size:.85rem;opacity:.82;margin-top:5px}.report-panel{background:#171a22;border:1px solid #2b3442;border-radius:14px;padding:16px;color:#cbd5e1;margin-bottom:14px}.report-panel-title{color:#f8fafc;font-weight:800;margin-bottom:5px}[data-testid='stDownloadButton'] button{border-radius:10px;border:1px solid #3b82f6;background:#1d4ed8;color:white;font-weight:700}[data-testid='stDownloadButton'] button:hover{background:#2563eb;border-color:#60a5fa}</style>
"""