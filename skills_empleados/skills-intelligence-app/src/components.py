"""UI Components, Reusable HTML builders and CSS.

Viewo Telecom Premium Light Theme, Executive Consulting Style.
60-30-10 rule: whites/greys → blues → functional accents.
"""
from src.config import Theme as T


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KPI CARD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def kpi_card(label: str, value: str, subtitle: str, color: str, icon: str = "") -> str:
    return f'''<div style="
        background: {T.BG_CARD};
        border: 1px solid {T.BORDER};
        border-radius: 14px;
        padding: 22px 18px;
        text-align: center;
        position: relative;
        overflow: hidden;
        transition: box-shadow 0.3s ease, transform 0.2s ease;
    ">
        <div style="position:absolute;top:0;left:0;right:0;height:3px;background:{color};"></div>
        <div style="position:absolute;top:10px;right:14px;font-size:1.3rem;opacity:0.4;">{icon}</div>
        <div style="font-size:2.2rem;font-weight:900;color:{color};letter-spacing:-1.5px;margin:8px 0;">{value}</div>
        <div style="font-size:0.7rem;color:{T.TEXT};text-transform:uppercase;letter-spacing:1px;font-weight:700;">{label}</div>
        <div style="font-size:0.62rem;color:{T.TEXT_MUTED};margin-top:4px;">{subtitle}</div>
    </div>'''


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TIER BADGE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TIER_COLORS = {
    "Expert Verified": T.GREEN,
    "Confident": T.BLUE,
    "Developing": T.ORANGE,
    "Declared": T.GREY_MED,
    "Unverified": T.RED,
}


def tier_badge(tier: str, count: int = 0) -> str:
    color = TIER_COLORS.get(tier, T.GREY_MED)
    label = f"{tier} ({count})" if count else tier
    return f'<span style="padding:4px 12px;border-radius:20px;font-size:0.65rem;font-weight:600;background:{color}15;color:{color};border:1px solid {color}30;">{label}</span>'


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEADER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HEADER_HTML = f'''<div style="
    background: linear-gradient(135deg, {T.BLUE_DARK}, {T.BLUE});
    border-radius: 16px;
    padding: 28px 32px;
    margin-bottom: 20px;
    position: relative;
    overflow: hidden;
">
    <div style="position:absolute;top:-30%;right:-5%;width:200px;height:200px;background:radial-gradient(circle,rgba(255,255,255,0.08),transparent 70%);border-radius:50%;"></div>
    <div style="display:flex;align-items:center;justify-content:space-between;position:relative;z-index:1;">
        <div>
            <h1 style="margin:0;font-size:1.4rem;font-weight:800;color:#FFFFFF;letter-spacing:-0.5px;">Skills Intelligence Platform</h1>
            <p style="margin:4px 0 0;font-size:0.72rem;color:rgba(255,255,255,0.7);font-weight:400;">Viewo Telecom Global Talent · People Analytics · AI-Powered</p>
        </div>
        <div style="text-align:right;">
            <div style="display:flex;align-items:center;gap:8px;">
                <div style="width:7px;height:7px;border-radius:50%;background:#7ED957;box-shadow:0 0 8px #7ED95780;"></div>
                <span style="font-size:0.68rem;color:rgba(255,255,255,0.85);">Sistema activo</span>
            </div>
            <p style="margin:4px 0 0;font-size:0.58rem;color:rgba(255,255,255,0.5);">Unity Catalog · Genie · LLM · Databricks</p>
        </div>
    </div>
</div>'''


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CSS, Executive Consulting Light Theme
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
* {{ box-sizing: border-box; }}
body, .gradio-container {{
    background: {T.BG} !important;
    font-family: {T.FONT} !important;
    color: {T.TEXT} !important;
    max-width: 100% !important; width: 100% !important; padding: 0 16px !important;
}}
footer {{ display: none !important; }}

/* Tabs, clean pill style */
.tabs > .tab-nav {{
    background: {T.BG_CARD} !important; border: 1px solid {T.BORDER} !important;
    border-radius: 12px !important; padding: 4px !important; margin-bottom: 18px !important;
}}
.tabs > .tab-nav > button {{
    background: transparent !important; border: none !important;
    color: {T.TEXT_MUTED} !important; border-radius: 9px !important;
    font-size: 0.78rem !important; padding: 10px 18px !important; font-weight: 600 !important;
    transition: all 0.2s ease !important;
}}
.tabs > .tab-nav > button.selected {{
    background: {T.BLUE} !important; color: white !important; font-weight: 700 !important;
    box-shadow: 0 2px 8px {T.BLUE}40 !important;
}}
.tabs > .tab-nav > button:hover:not(.selected) {{
    background: {T.BG_ELEVATED} !important; color: {T.TEXT_DIM} !important;
}}

/* Blocks & Panels */
.block {{
    background: {T.BG_CARD} !important; border: 1px solid {T.BORDER} !important;
    border-radius: 12px !important; padding: 14px !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
}}
.panel, .form {{ background: transparent !important; border: none !important; }}

/* Inputs */
input, textarea, select, .wrap {{
    background: {T.BG} !important; border: 1px solid {T.BORDER} !important;
    color: {T.TEXT} !important; border-radius: 8px !important; font-size: 0.85rem !important;
}}
input:focus, textarea:focus {{
    border-color: {T.BLUE} !important; box-shadow: 0 0 0 3px {T.BLUE}15 !important;
}}

/* Buttons */
button.primary {{
    background: {T.BLUE} !important;
    color: white !important; border: none !important; font-weight: 700 !important;
    border-radius: 8px !important; padding: 11px 24px !important; font-size: 0.82rem !important;
    box-shadow: 0 2px 8px {T.BLUE}30 !important; transition: all 0.2s ease !important;
    text-transform: uppercase !important; letter-spacing: 0.5px !important;
}}
button.primary:hover {{
    background: {T.BLUE_DARK} !important;
    box-shadow: 0 4px 16px {T.BLUE}40 !important;
    transform: translateY(-1px) !important;
}}

/* Tables, clean executive style */
.dataframe {{ border-radius: 10px !important; overflow: hidden !important; border: 1px solid {T.BORDER} !important; }}
table {{ background: {T.BG} !important; border: none !important; width: 100% !important; }}
table th {{
    background: {T.BG_ELEVATED} !important; color: {T.BLUE} !important;
    font-size: 0.65rem !important; text-transform: uppercase !important;
    border: none !important; padding: 11px 12px !important;
    letter-spacing: 0.8px !important; font-weight: 700 !important;
}}
table td {{
    color: {T.TEXT_DIM} !important; border-bottom: 1px solid {T.BORDER} !important;
    padding: 10px 12px !important; font-size: 0.78rem !important;
}}
table tr:hover td {{ background: {T.BG_ELEVATED} !important; }}

/* Labels & markdown */
label {{ color: {T.TEXT_DIM} !important; font-size: 0.7rem !important; text-transform: uppercase !important; letter-spacing: 0.6px !important; font-weight: 600 !important; }}
.markdown-text, .prose {{ color: {T.TEXT_DIM} !important; line-height: 1.7 !important; }}
.markdown-text strong {{ color: {T.TEXT} !important; }}
.markdown-text code {{ background: {T.BG_ELEVATED} !important; color: {T.BLUE} !important; padding: 2px 6px !important; border-radius: 4px !important; }}

/* Dropdown */
ul.options {{ background: {T.BG} !important; border-color: {T.BORDER} !important; }}
li.item {{ color: {T.TEXT_DIM} !important; }}
li.item.active, li.item:hover {{ background: {T.BLUE}10 !important; color: {T.BLUE} !important; }}

/* Misc */
input[type=range] {{ accent-color: {T.BLUE} !important; }}
::-webkit-scrollbar {{ width: 6px; height: 6px; }}
::-webkit-scrollbar-track {{ background: {T.BG_ELEVATED}; }}
::-webkit-scrollbar-thumb {{ background: {T.GREY_MED}; border-radius: 3px; }}
::-webkit-scrollbar-thumb:hover {{ background: {T.BLUE}; }}
pre, .code-block {{ background: {T.BG_ELEVATED} !important; border: 1px solid {T.BORDER} !important; color: {T.BLUE} !important; border-radius: 8px !important; }}
"""
