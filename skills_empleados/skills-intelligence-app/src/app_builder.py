"""App Builder, Gradio Blocks assembly.

Constructs the full Gradio app with all tabs, wiring
UI components to service functions.
Viewo Telecom Premium Light Theme, Executive Consulting Style.
"""
import gradio as gr
from src.config import Theme as T
from src.components import CSS, HEADER_HTML
from src.services import (
    load_home, load_taxonomy, load_before_after, search_taxonomy,
    load_employee_profile, load_recruiting, load_gaps, copilot_fn,
    load_employees_list, load_departments,
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEMO STORY DATA
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DEMO_STEPS = [
    {"step": 1, "title": "El Problema", "time": "1 min", "show": "Home → KPIs", "say": "Skills autodeclaradas en sistemas desconectados. Sin normalizacion ni validacion."},
    {"step": 2, "title": "Taxonomia Universal", "time": "2 min", "show": "Taxonomia → Sunburst", "say": "IA crea taxonomia unificada en 5 idiomas. Deteccion de skills emergentes."},
    {"step": 3, "title": "Perfil 360 + Trust Lens", "time": "2 min", "show": "People 360 → Radar", "say": "Confidence score validado por evidencia. Trust Lens diferencia verificado vs declarado."},
    {"step": 4, "title": "Gap Analysis", "time": "2 min", "show": "Gap Intelligence → Heatmap", "say": "Gaps por departamento. Next Best Action con upskilling priorizado."},
    {"step": 5, "title": "Recruiting Match", "time": "2 min", "show": "Recruiting → Shortlist", "say": "Ranking: skills exactas, adyacentes, potencial. Explicabilidad total."},
    {"step": 6, "title": "AI Copilot", "time": "2 min", "show": "Copilot → Pregunta", "say": "Genie SQL para analytics conversacional en lenguaje natural."},
    {"step": 7, "title": "Impacto", "time": "1 min", "show": "Home → Cierre", "say": "Menor time-to-fill, mejor retencion, workforce planning basado en datos."},
]


def _demo_story_html() -> str:
    html = f'<div style="background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:14px;padding:24px;"><h3 style="margin:0 0 6px;color:{T.BLUE};font-size:1rem;">Demo Ejecutiva, 12 min</h3><p style="color:{T.TEXT_MUTED};font-size:0.75rem;margin:0 0 18px;">Narrativa para Global Talent leadership.</p>'
    for s in DEMO_STEPS:
        html += f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:14px 14px 14px 20px;margin-bottom:10px;border-left:3px solid {T.BLUE};"><div style="display:flex;justify-content:space-between;align-items:center;"><div><span style="background:{T.BLUE};color:white;font-size:0.6rem;font-weight:700;padding:2px 7px;border-radius:8px;margin-right:8px;">{s["step"]}</span><strong style="color:{T.TEXT};font-size:0.82rem;">{s["title"]}</strong><span style="color:{T.TEXT_MUTED};font-size:0.7rem;margin-left:10px;">{s["show"]}</span></div><span style="font-size:0.6rem;color:{T.TEXT_MUTED};background:{T.BG};padding:3px 8px;border-radius:6px;">{s["time"]}</span></div><p style="margin:6px 0 0;font-size:0.72rem;color:{T.TEXT_DIM};font-style:italic;">"{s["say"]}"</p></div>'
    html += '</div>'
    return html


def _architecture_html() -> str:
    return f'''<div style="background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:14px;padding:28px;">
    <h3 style="margin:0 0 6px;color:{T.BLUE};font-size:1.1rem;">Arquitectura End-to-End</h3>
    <p style="color:{T.TEXT_MUTED};font-size:0.72rem;margin:0 0 24px;">Stack completo sobre Databricks, Unity Catalog, Lakeflow, Genie, LLM.</p>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:10px;margin-bottom:16px;">
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:12px;text-align:center;"><div style="font-size:1.2rem;margin-bottom:4px;">📄</div><div style="font-size:0.65rem;color:{T.TEXT};font-weight:700;">CVs / PDFs</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">ai_parse_document</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:12px;text-align:center;"><div style="font-size:1.2rem;margin-bottom:4px;">👤</div><div style="font-size:0.65rem;color:{T.TEXT};font-weight:700;">HRIS Data</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">Employee profiles</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:12px;text-align:center;"><div style="font-size:1.2rem;margin-bottom:4px;">🎓</div><div style="font-size:0.65rem;color:{T.TEXT};font-weight:700;">Certifications</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">Endorsements</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:12px;text-align:center;"><div style="font-size:1.2rem;margin-bottom:4px;">📋</div><div style="font-size:0.65rem;color:{T.TEXT};font-weight:700;">Vacancies</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">Role requirements</div></div>
    </div>
    <div style="text-align:center;color:{T.BLUE};font-size:1.2rem;margin:8px 0;">▼</div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:16px;">
        <div style="background:{T.BG_ELEVATED};border:1px solid #CD7F32;border-radius:12px;padding:16px;"><div style="font-size:0.6rem;color:#CD7F32;text-transform:uppercase;font-weight:700;letter-spacing:1px;">Bronze</div><div style="font-size:0.72rem;color:{T.TEXT_DIM};margin-top:6px;">cv_extraction_raw<br>cv_parse_raw<br>cv_registry</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid #A7B1BC;border-radius:12px;padding:16px;"><div style="font-size:0.6rem;color:#A7B1BC;text-transform:uppercase;font-weight:700;letter-spacing:1px;">Silver</div><div style="font-size:0.72rem;color:{T.TEXT_DIM};margin-top:6px;">skill_taxonomy_silver<br>skill_synonyms_silver<br>skill_evidence<br>vacancies_silver</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid #DAA520;border-radius:12px;padding:16px;"><div style="font-size:0.6rem;color:#DAA520;text-transform:uppercase;font-weight:700;letter-spacing:1px;">Gold</div><div style="font-size:0.72rem;color:{T.TEXT_DIM};margin-top:6px;">gold_skill_confidence<br>gold_skill_gap<br>gold_internal_mobility<br>gold_recruiting_shortlist</div></div>
    </div>
    <div style="text-align:center;color:{T.BLUE};font-size:1.2rem;margin:8px 0;">▼</div>
    <div style="background:{T.BG_ELEVATED};border:1px solid {T.BLUE}30;border-radius:14px;padding:18px;margin-bottom:16px;">
        <div style="font-size:0.62rem;color:{T.BLUE};text-transform:uppercase;font-weight:700;letter-spacing:1px;margin-bottom:10px;">AI / LLM Layer</div>
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;">
            <div style="background:{T.BG};border:1px solid {T.BORDER};border-radius:8px;padding:8px;text-align:center;"><div style="font-size:0.62rem;color:{T.TEAL};font-weight:600;">Normalizacion</div><div style="font-size:0.52rem;color:{T.TEXT_MUTED};">LLM multiidioma</div></div>
            <div style="background:{T.BG};border:1px solid {T.BORDER};border-radius:8px;padding:8px;text-align:center;"><div style="font-size:0.62rem;color:{T.TEAL};font-weight:600;">Confidence</div><div style="font-size:0.52rem;color:{T.TEXT_MUTED};">Multi-source scoring</div></div>
            <div style="background:{T.BG};border:1px solid {T.BORDER};border-radius:8px;padding:8px;text-align:center;"><div style="font-size:0.62rem;color:{T.TEAL};font-weight:600;">Gap Analysis</div><div style="font-size:0.52rem;color:{T.TEXT_MUTED};">vs Role requirements</div></div>
            <div style="background:{T.BG};border:1px solid {T.BORDER};border-radius:8px;padding:8px;text-align:center;"><div style="font-size:0.62rem;color:{T.TEAL};font-weight:600;">Matching</div><div style="font-size:0.52rem;color:{T.TEXT_MUTED};">Multi-dimensional</div></div>
        </div>
    </div>
    <div style="text-align:center;color:{T.BLUE};font-size:1.2rem;margin:8px 0;">▼</div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;">
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.GREEN}30;border-radius:12px;padding:14px;text-align:center;"><div style="font-size:1rem;margin-bottom:4px;">🔒</div><div style="font-size:0.68rem;color:{T.GREEN};font-weight:700;">Unity Catalog</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">Governance & ACLs</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.BLUE}30;border-radius:12px;padding:14px;text-align:center;"><div style="font-size:1rem;margin-bottom:4px;">🤖</div><div style="font-size:0.68rem;color:{T.BLUE};font-weight:700;">Genie Space</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">NL → SQL Copilot</div></div>
        <div style="background:{T.BG_ELEVATED};border:1px solid {T.PURPLE}30;border-radius:12px;padding:14px;text-align:center;"><div style="font-size:1rem;margin-bottom:4px;">📊</div><div style="font-size:0.68rem;color:{T.PURPLE};font-weight:700;">Gradio App</div><div style="font-size:0.55rem;color:{T.TEXT_MUTED};">Databricks Apps</div></div>
    </div>
</div>'''


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# APP FACTORY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def create_app() -> gr.Blocks:
    """Build and return the complete Gradio Blocks app."""
    DEPTS = load_departments()

    with gr.Blocks(css=CSS, title="Skills Intelligence, Viewo Telecom Global Talent", theme=gr.themes.Base()) as app:
        gr.HTML(HEADER_HTML)

        with gr.Tabs():
            # ── COMMAND CENTER ──
            with gr.Tab("Command Center"):
                gr.HTML(f'<p style="color:{T.TEXT_MUTED};font-size:0.75rem;margin:0 0 14px;">Vista ejecutiva: skills, gaps y movilidad en tiempo real.</p>')
                kpi_out = gr.HTML()
                with gr.Row(equal_height=True):
                    c1 = gr.Plot()
                    c2 = gr.Plot()
                with gr.Row(equal_height=True):
                    c3 = gr.Plot()
                    c4 = gr.Plot()
                gr.Button("Actualizar", variant="primary", size="lg").click(load_home, outputs=[kpi_out, c1, c2, c3, c4])

            # ── TAXONOMY ──
            with gr.Tab("Taxonomia"):
                gr.HTML(f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:14px;margin-bottom:14px;"><p style="color:{T.TEXT_DIM};font-size:0.78rem;margin:0;"><strong style="color:{T.TEXT};">Taxonomia unificada multidioma.</strong> Normalizacion ES/EN/PT/FR/DE. Skills emergentes.</p></div>')
                with gr.Row():
                    tax_search = gr.Textbox(label="Buscar skill", placeholder="machine learning, kubernetes...", scale=3)
                    tax_btn = gr.Button("Buscar", variant="primary", scale=1)
                tax_results = gr.Dataframe(label="Resultados", wrap=True)
                tax_btn.click(search_taxonomy, [tax_search], [tax_results])
                tax_search.submit(search_taxonomy, [tax_search], [tax_results])
                gr.HTML(f'<h4 style="color:{T.TEXT};margin:20px 0 6px;font-size:0.85rem;">Before / After, Normalizacion IA</h4>')
                ba_tbl = gr.Dataframe(label="Normalizacion", wrap=True)
                tax_plot = gr.Plot()
                tax_summary = gr.Dataframe(label="Resumen", wrap=True)
                gr.Button("Cargar Taxonomia", variant="primary").click(load_taxonomy, outputs=[tax_plot, tax_summary])

            # ── PEOPLE 360 ──
            with gr.Tab("People 360") as people_tab:
                gr.HTML(f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:14px;margin-bottom:14px;"><p style="color:{T.TEXT_DIM};font-size:0.78rem;margin:0;"><strong style="color:{T.TEXT};">Perfil enriquecido con IA.</strong> Confidence Score, Trust Lens, Next Best Action.</p></div>')
                emp_dd = gr.Dropdown(choices=[], value=None, label="Empleado", filterable=True, allow_custom_value=True)
                emp_btn = gr.Button("Analizar Perfil", variant="primary")
                emp_html = gr.HTML()
                emp_plot = gr.Plot()
                with gr.Row(equal_height=True):
                    emp_gaps = gr.Dataframe(label="Gaps", wrap=True)
                    emp_mob = gr.Dataframe(label="Oportunidades Movilidad", wrap=True)
                emp_nba = gr.Markdown(label="Next Best Action")
                emp_btn.click(load_employee_profile, [emp_dd], [emp_html, emp_plot, emp_gaps, emp_mob, emp_nba])
                emp_dd.change(load_employee_profile, [emp_dd], [emp_html, emp_plot, emp_gaps, emp_mob, emp_nba])

            # ── RECRUITING ──
            with gr.Tab("Recruiting"):
                gr.HTML(f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:14px;margin-bottom:14px;"><p style="color:{T.TEXT_DIM};font-size:0.78rem;margin:0;"><strong style="color:{T.TEXT};">Matching inteligente.</strong> Score por skills, potencial y aspiraciones.</p></div>')
                with gr.Row():
                    r_dept = gr.Dropdown(choices=DEPTS, value="Todos", label="Departamento", scale=2)
                    r_score = gr.Slider(0, 100, 50, step=5, label="Score minimo", scale=2)
                    r_btn = gr.Button("Generar Shortlist", variant="primary", scale=1)
                r_html = gr.HTML()
                r_tbl = gr.Dataframe(label="Shortlist", wrap=True)
                r_detail = gr.Markdown()
                r_btn.click(load_recruiting, [r_dept, r_score], [r_html, r_tbl, r_detail])

            # ── GAP INTELLIGENCE ──
            with gr.Tab("Gap Intelligence"):
                gr.HTML(f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BORDER};border-radius:10px;padding:14px;margin-bottom:14px;"><p style="color:{T.TEXT_DIM};font-size:0.78rem;margin:0;"><strong style="color:{T.TEXT};">Mapa de gaps.</strong> Acciones de upskilling priorizadas por impacto.</p></div>')
                gap_dept = gr.Dropdown(choices=DEPTS, value="Todos", label="Departamento")
                gap_btn = gr.Button("Analizar Gaps", variant="primary", size="lg")
                gap_plot = gr.Plot()
                gap_tbl = gr.Dataframe(label="Detalle", wrap=True)
                gap_actions = gr.HTML()
                gap_btn.click(load_gaps, [gap_dept], [gap_plot, gap_tbl, gap_actions])

            # ── AI COPILOT ──
            with gr.Tab("AI Copilot"):
                gr.HTML(f'<div style="background:{T.BG_ELEVATED};border:1px solid {T.BLUE}15;border-radius:10px;padding:14px;margin-bottom:14px;"><p style="color:{T.TEXT_DIM};font-size:0.78rem;margin:0;"><strong style="color:{T.TEXT};">Analytics conversacional.</strong> Pregunta en lenguaje natural → Genie genera SQL.</p></div>')
                cop_q = gr.Textbox(label="Pregunta", placeholder="Ej: Top 5 candidatos para ML Engineer, Vacantes con pipeline At Risk...", lines=2)
                cop_btn = gr.Button("Preguntar a Genie", variant="primary", size="lg")
                cop_route = gr.HTML(label="Fuente")
                cop_ans = gr.HTML(label="Respuesta")
                cop_sql = gr.Code(label="SQL generado", language="sql")
                cop_btn.click(copilot_fn, [cop_q], [cop_route, cop_ans, cop_sql])
                cop_q.submit(copilot_fn, [cop_q], [cop_route, cop_ans, cop_sql])

            # ── DEMO STORY ──
            with gr.Tab("Demo Story"):
                with gr.Tabs():
                    with gr.Tab("Narrativa Demo"):
                        gr.HTML(_demo_story_html())
                    with gr.Tab("Arquitectura"):
                        gr.HTML(_architecture_html())

        # Dynamic employee list refresh
        def _refresh_employees():
            emps = load_employees_list()
            return gr.Dropdown(choices=emps, value=emps[0] if emps else None)

        people_tab.select(_refresh_employees, outputs=[emp_dd])

        # Auto-load on page open
        app.load(load_home, outputs=[kpi_out, c1, c2, c3, c4])
        app.load(load_before_after, outputs=[ba_tbl])
        app.load(_refresh_employees, outputs=[emp_dd])

    return app
