"""Services, Business logic layer.

Each service function loads data, transforms it, and returns
presentation-ready outputs (HTML, DataFrames, Plotly Figures).
"""
import time
import re
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from src.config import Theme as T, GENIE_SPACE_ID, LLM_ENDPOINT
from src.database import run_sql, get_scalar, get_client
from src.charts import light_fig
from src.components import kpi_card, tier_badge, TIER_COLORS
from src import queries as Q


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REFERENCE DATA
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_employees_list() -> list[str]:
    df = run_sql(Q.EMPLOYEES_LIST)
    if df.empty:
        return ["EMP-0001 | ML Engineer | Data & AI"]
    return [f"{r['employee_id']} | {r['job_title']} | {r['department']}" for _, r in df.iterrows()]


def load_departments() -> list[str]:
    df = run_sql(Q.DEPARTMENTS)
    if df.empty:
        return ["Todos", "Data & AI", "Software Engineering", "Cloud & Infrastructure"]
    return ["Todos"] + df["department"].tolist()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COMMAND CENTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_home():
    kpis = {
        "emp": get_scalar(Q.KPI_EMPLOYEES),
        "skills": get_scalar(Q.KPI_SKILLS),
        "gaps": get_scalar(Q.KPI_CRITICAL_GAPS),
        "fits": get_scalar(Q.KPI_STRONG_FITS),
        "conf": get_scalar(Q.KPI_AVG_CONFIDENCE),
        "expert": get_scalar(Q.KPI_EXPERT_VERIFIED),
    }
    cards_data = [
        ("Empleados Perfilados", kpis["emp"], "Skills mapeadas con IA", T.BLUE, "👥"),
        ("Skills en Catalogo", kpis["skills"], "Taxonomia unificada", T.TEAL, "🧬"),
        ("Gaps Criticos", kpis["gaps"], "Requieren accion inmediata", T.RED, "⚠️"),
        ("Strong Fits", kpis["fits"], "Listos para movilidad", T.GREEN, "🎯"),
        ("Confianza Media", kpis["conf"], "Score ponderado 0-100", T.ORANGE, "📊"),
        ("Expert Verified", kpis["expert"], "Respaldadas por evidencia", T.PURPLE, "✓"),
    ]
    kpi_html = '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:20px;">'
    for label, val, sub, col, icon in cards_data:
        kpi_html += kpi_card(label, val, sub, col, icon)
    kpi_html += "</div>"

    # Confidence tiers bar
    try:
        df = run_sql(Q.CONFIDENCE_TIERS)
        df["n"] = df["n"].astype(int)
        colors = [TIER_COLORS.get(t, T.BLUE) for t in df["confidence_tier"]]
        fig1 = go.Figure(go.Bar(
            x=df["confidence_tier"], y=df["n"],
            marker=dict(color=colors, line=dict(width=0), cornerradius=6),
            text=df["n"], textposition="outside",
            textfont=dict(color=T.TEXT_DIM, size=11, weight=600)
        ))
        fig1 = light_fig(fig1, 350, "Distribucion por Confidence Tier")
    except Exception:
        fig1 = light_fig(go.Figure(), 350, "Sin datos")

    # Top gaps bar
    try:
        df = run_sql(Q.TOP_CRITICAL_GAPS)
        df["n"] = df["n"].astype(int)
        fig2 = go.Figure(go.Bar(
            y=df["skill"], x=df["n"], orientation="h",
            marker=dict(
                color=[f"rgba(229,57,53,{0.5+0.05*i})" for i in range(len(df))],
                line=dict(width=0), cornerradius=4
            ),
            text=df["n"], textposition="outside",
            textfont=dict(color=T.RED, size=10, weight=600)
        ))
        fig2.update_layout(yaxis=dict(autorange="reversed"))
        fig2 = light_fig(fig2, 380, "Top 10 Gaps Criticos")
    except Exception:
        fig2 = light_fig(go.Figure(), 380, "Sin datos")

    # Mobility donut
    try:
        df = run_sql(Q.MOBILITY_TIERS)
        df["n"] = df["n"].astype(int)
        mc = {"Strong Fit": T.GREEN, "Potential Fit": T.BLUE, "Weak Fit": T.ORANGE, "Top Match": T.TEAL}
        fig3 = go.Figure(go.Pie(
            labels=df["match_tier"], values=df["n"],
            marker=dict(
                colors=[mc.get(str(t), T.GREY_MED) for t in df["match_tier"]],
                line=dict(color=T.BG, width=3)
            ),
            hole=0.7, textinfo="percent+label",
            textfont=dict(color=T.TEXT_DIM, size=10)
        ))
        total = df["n"].sum()
        fig3.add_annotation(text=str(total), x=0.5, y=0.55, font=dict(size=26, color=T.TEXT, weight=900), showarrow=False)
        fig3.add_annotation(text="Matches", x=0.5, y=0.4, font=dict(size=9, color=T.TEXT_MUTED), showarrow=False)
        fig3 = light_fig(fig3, 370, "Movilidad Interna", has_axes=False)
    except Exception:
        fig3 = light_fig(go.Figure(), 370, "Sin datos", has_axes=False)

    # Heatmap
    try:
        df = run_sql(Q.HEATMAP_GAPS)
        df["n"] = df["n"].astype(int)
        pivot = df.pivot_table(index="department", columns="gap_severity", values="n", fill_value=0)
        fig4 = go.Figure(go.Heatmap(
            z=pivot.values.tolist(),
            x=[c.replace("_", " ").title() for c in pivot.columns.tolist()],
            y=[d[:18] for d in pivot.index.tolist()],
            colorscale=[[0, T.BG_ELEVATED], [0.3, "#B3D4FC"], [0.6, T.BLUE_BRIGHT], [1, T.BLUE]],
            text=pivot.values.tolist(), texttemplate="%{text}",
            textfont=dict(size=10, color=T.TEXT), showscale=False
        ))
        fig4 = light_fig(fig4, 370, "Gaps x Departamento x Severidad")
    except Exception:
        fig4 = light_fig(go.Figure(), 370, "Sin datos")

    return kpi_html, fig1, fig2, fig3, fig4


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TAXONOMY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_taxonomy():
    try:
        df = run_sql(Q.taxonomy_full())
        sm = run_sql(Q.TAXONOMY_SUMMARY)
        if not df.empty:
            df["frequency_in_org"] = pd.to_numeric(df["frequency_in_org"], errors="coerce").fillna(0)
            # Filter out zero values, sunburst cannot render zero-area slices
            df_chart = df[df["frequency_in_org"] > 0].head(100).copy()
            if not df_chart.empty:
                cat_colors = {"Technology": T.BLUE, "Business": T.ORANGE, "Leadership": T.GREEN, "Domain": T.TEAL, "Language": T.PURPLE}
                fig = px.sunburst(df_chart, path=["category_l1", "skill"], values="frequency_in_org", color="category_l1", color_discrete_map=cat_colors)
                fig.update_traces(textfont=dict(size=10, color=T.TEXT), marker=dict(line=dict(color=T.BG, width=2)))
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color=T.TEXT_DIM, family="Inter"), height=500, margin=dict(l=10, r=10, t=40, b=10), title=dict(text="Taxonomia Universal", font=dict(size=13, color=T.BLUE_DARK), x=0.02))
            else:
                fig = light_fig(go.Figure(), 500, "Sin datos con frecuencia > 0", has_axes=False)
        else:
            fig = light_fig(go.Figure(), 500, "Sin datos", has_axes=False)
        # Ensure summary columns are properly typed
        if not sm.empty:
            for col in sm.columns:
                try:
                    sm[col] = pd.to_numeric(sm[col], errors="ignore")
                except Exception:
                    pass
        return fig, sm if not sm.empty else pd.DataFrame({"Info": ["Sin datos"]})
    except Exception as e:
        print(f"[load_taxonomy error] {e}")
        return light_fig(go.Figure(), 500, f"Error: {e}", has_axes=False), pd.DataFrame({"Error": [str(e)]})


def load_before_after():
    try:
        df = run_sql(Q.normalization_examples())
        if df.empty:
            df = pd.DataFrame({"original_skill": ["machine learnig", "ML", "aprendizaje automatico", "k8s", "pytorch"], "canonical": ["Machine Learning", "Machine Learning", "Machine Learning", "Kubernetes", "PyTorch"], "category_l1": ["Technology"] * 5, "language_detected": ["EN", "EN", "ES", "EN", "EN"], "confidence": ["0.98", "0.95", "0.92", "0.94", "0.97"]})
        return df
    except Exception:
        return pd.DataFrame({"Info": ["Error"]})


def search_taxonomy(query: str):
    if not query or not query.strip():
        return pd.DataFrame({"Info": ["Escribe un termino para buscar"]})
    df = run_sql(Q.search_taxonomy_query(query))
    return df if not df.empty else pd.DataFrame({"Info": [f"No se encontraron skills para '{query}'"]})


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PEOPLE 360
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_employee_profile(emp_selection: str):
    if not emp_selection:
        return f"<p style='color:{T.TEXT_MUTED};'>Selecciona un empleado</p>", go.Figure(), pd.DataFrame(), pd.DataFrame(), ""
    eid = emp_selection.split("|")[0].strip()
    cf = run_sql(Q.employee_skills(eid))
    if cf.empty:
        return f'<p style="color:{T.RED};">Sin datos para {eid}</p>', go.Figure(), pd.DataFrame(), pd.DataFrame(), ""

    gp = run_sql(Q.employee_gaps(eid))
    mb = run_sql(Q.employee_matches(eid))
    cf["confidence_score"] = cf["confidence_score"].astype(float)
    avg_conf = cf["confidence_score"].mean()
    n_skills, n_verified = len(cf), len(cf[cf["confidence_tier"] == "Expert Verified"]) if "confidence_tier" in cf.columns else 0
    n_gaps = len(gp) if not gp.empty else 0
    trust_color = T.GREEN if avg_conf >= 75 else (T.ORANGE if avg_conf >= 50 else T.RED)
    trust_label = "Alta fiabilidad" if avg_conf >= 75 else ("Moderada" if avg_conf >= 50 else "Requiere validacion")
    tier_counts = cf["confidence_tier"].value_counts().to_dict() if "confidence_tier" in cf.columns else {}
    badges = " ".join([tier_badge(t, c) for t, c in tier_counts.items()])

    profile_html = f'''
    <div style="background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:14px;padding:24px;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
                <h2 style="margin:0;font-size:1.3rem;font-weight:800;color:{T.BLUE};">{eid}</h2>
                <p style="margin:4px 0 0;color:{T.TEXT_DIM};font-size:0.8rem;">{emp_selection.split("|")[1].strip() if "|" in emp_selection else ""}, {emp_selection.split("|")[2].strip() if emp_selection.count("|") > 1 else ""}</p>
            </div>
            <div style="text-align:right;">
                <div style="font-size:2.2rem;font-weight:900;color:{trust_color};">{avg_conf:.0f}</div>
                <div style="font-size:0.62rem;color:{T.TEXT_MUTED};text-transform:uppercase;">Confidence</div>
            </div>
        </div>
        <div style="margin-top:16px;padding-top:16px;border-top:1px solid {T.BORDER};display:flex;gap:28px;">
            <div><span style="font-size:1.5rem;font-weight:800;color:{T.BLUE};">{n_skills}</span><br><span style="font-size:0.6rem;color:{T.TEXT_MUTED};text-transform:uppercase;">Skills</span></div>
            <div><span style="font-size:1.5rem;font-weight:800;color:{T.GREEN};">{n_verified}</span><br><span style="font-size:0.6rem;color:{T.TEXT_MUTED};text-transform:uppercase;">Verificadas</span></div>
            <div><span style="font-size:1.5rem;font-weight:800;color:{T.RED};">{n_gaps}</span><br><span style="font-size:0.6rem;color:{T.TEXT_MUTED};text-transform:uppercase;">Gaps</span></div>
        </div>
        <div style="margin-top:14px;padding-top:12px;border-top:1px solid {T.BORDER};">
            <p style="font-size:0.75rem;color:{trust_color};font-weight:600;margin:0 0 8px;">{trust_label}, {int(n_verified/max(n_skills,1)*100)}% respaldado por evidencia</p>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">{badges}</div>
        </div>
    </div>'''

    # Radar
    top = cf.head(10)
    scores, skills = top["confidence_score"].tolist(), top["skill"].tolist()
    if len(scores) >= 3:
        fig = go.Figure(go.Scatterpolar(
            r=scores + [scores[0]], theta=skills + [skills[0]],
            fill="toself", fillcolor=f"rgba(0,87,184,0.1)",
            line=dict(color=T.BLUE, width=2.5),
            marker=dict(size=6, color=T.BLUE)
        ))
        fig.update_layout(polar=dict(
            bgcolor=T.BG_CARD,
            radialaxis=dict(range=[0, 100], gridcolor=T.BORDER, tickfont=dict(color=T.TEXT_MUTED, size=8)),
            angularaxis=dict(gridcolor=T.BORDER, tickfont=dict(color=T.TEXT_DIM, size=9))
        ))
        fig = light_fig(fig, 400, f"Competencias, {eid}", has_axes=False)
    else:
        fig = light_fig(go.Figure(), 400, "Pocas skills", has_axes=False)

    # Next Best Action
    actions = []
    if not gp.empty:
        actions.append(f"**Prioridad:** Cerrar gap en *{gp.iloc[0]['skill']}* ({gp.iloc[0]['gap_severity'].replace('_',' ')})")
    if n_verified < n_skills * 0.5:
        actions.append(f"**Validacion:** Solo {int(n_verified/max(n_skills,1)*100)}% verificado. Solicitar endorsement.")
    if not mb.empty:
        actions.append(f"**Movilidad:** Match con *{mb.iloc[0]['vacancy_title']}* (score: {mb.iloc[0]['overall_fit_score']})")
    nba = "\n\n".join(actions) if actions else "Perfil saludable. Sin acciones urgentes."

    return profile_html, fig, gp if not gp.empty else pd.DataFrame(), mb if not mb.empty else pd.DataFrame(), nba


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RECRUITING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_recruiting(dept, min_score):
    df = run_sql(Q.vacancy_shortlist(dept, int(min_score)))
    if df.empty:
        return f'<p style="color:{T.TEXT_MUTED};">No se encontraron candidatos.</p>', pd.DataFrame(), ""
    stats_df = df.groupby("match_tier").size().reset_index(name="count")
    tc = {"Strong Fit": T.GREEN, "Top Match": T.TEAL, "Potential Fit": T.BLUE, "Weak Fit": T.ORANGE}
    stats_html = '<div style="display:flex;gap:12px;margin-bottom:16px;">'
    for _, r in stats_df.iterrows():
        color = tc.get(r["match_tier"], T.GREY_MED)
        stats_html += f'<div style="background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:12px;padding:14px 22px;text-align:center;"><div style="font-size:1.6rem;font-weight:900;color:{color};">{r["count"]}</div><div style="font-size:0.62rem;color:{T.TEXT_MUTED};text-transform:uppercase;">{r["match_tier"]}</div></div>'
    stats_html += "</div>"
    top = df.iloc[0]
    why_html = f'''<div style="background:{T.BG_ELEVATED};border:1px solid {T.BLUE}30;border-radius:12px;padding:18px;margin-top:12px;">
        <p style="font-size:0.62rem;color:{T.BLUE};text-transform:uppercase;font-weight:700;margin:0 0 8px;">Por que este match?, {top.get("employee_id","")}</p>
        <p style="font-size:0.8rem;color:{T.TEXT};margin:0 0 6px;"><strong>Vacante:</strong> {top.get("vacancy_title","")}</p>
        <p style="font-size:0.75rem;color:{T.TEXT_DIM};margin:0;"><span style="color:{T.GREEN};">■</span> Exactas: {top.get("matched_skills","N/A")}<br><span style="color:{T.BLUE};">■</span> Adyacentes: {top.get("adjacent_skills","N/A")}<br><span style="color:{T.PURPLE};">■</span> Potencial: {top.get("learning_potential_skills","N/A")}</p>
    </div>'''
    display_df = df[["employee_id", "vacancy_title", "match_tier", "score"]].copy() if "score" in df.columns else df
    return stats_html + why_html, display_df, ""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GAP INTELLIGENCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_gaps(dept):
    try:
        df = run_sql(Q.gaps_by_department(dept))
        if df.empty:
            return light_fig(go.Figure(), 450, "Sin datos de gaps"), pd.DataFrame(), ""
        df["n"] = df["n"].astype(int)
        pivot = df.pivot_table(index="skill", columns="gap_severity", values="n", fill_value=0)
        fig = go.Figure()
        sev_colors = {"critical_gap": T.RED, "moderate_gap": T.ORANGE, "growth_opportunity": T.GREEN}
        for sev, col in sev_colors.items():
            if sev in pivot.columns:
                fig.add_trace(go.Bar(name=sev.replace("_", " ").title(), y=pivot.index[:12].tolist(), x=pivot[sev][:12].tolist(), orientation="h", marker=dict(color=col, line=dict(width=0), cornerradius=3)))
        fig.update_layout(barmode="stack", yaxis=dict(autorange="reversed"))
        fig = light_fig(fig, 460, f"Skill Gaps, {dept}")
        critical = df[df["gap_severity"] == "critical_gap"]
        actions_html = ""
        if not critical.empty:
            top_3 = critical.head(3)["skill"].tolist()
            items = "".join([f"<li>Formacion prioritaria en <strong>{s}</strong></li>" for s in top_3])
            actions_html = f'<div style="background:{T.RED}08;border:1px solid {T.RED}25;border-radius:12px;padding:16px;margin-top:12px;"><p style="font-size:0.62rem;color:{T.RED};text-transform:uppercase;font-weight:700;margin:0 0 8px;">Next Best Action, Upskilling</p><ul style="margin:0;padding-left:16px;color:{T.TEXT_DIM};font-size:0.78rem;">{items}</ul></div>'
        return fig, df.head(20), actions_html
    except Exception as e:
        print(f"[load_gaps error] {e}")
        return light_fig(go.Figure(), 450, f"Error: {dept}"), pd.DataFrame(), f"<p style='color:red;'>Error: {e}</p>"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COPILOT (Genie)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _format_copilot_route(source: str) -> str:
    return f'<div style="display:inline-flex;align-items:center;gap:8px;background:{T.BG_ELEVATED};border:1px solid {T.BLUE}30;border-radius:8px;padding:8px 14px;"><span style="font-size:0.7rem;color:{T.BLUE};font-weight:700;">{source}</span></div>'


def _format_copilot_result(narr: str, df) -> str:
    html = ""
    if narr:
        html += f'<div style="margin-bottom:14px;"><p style="color:{T.TEXT};font-size:0.85rem;line-height:1.7;white-space:pre-wrap;">{narr}</p></div>'
    if df is not None and not df.empty:
        cols = df.columns.tolist()
        header = "".join([f'<th style="padding:8px 12px;text-align:left;font-size:0.65rem;color:{T.BLUE};text-transform:uppercase;font-weight:700;border-bottom:1px solid {T.BORDER};">{c}</th>' for c in cols])
        rows_html = ""
        for _, row in df.head(20).iterrows():
            cells = "".join([f'<td style="padding:8px 12px;font-size:0.78rem;color:{T.TEXT_DIM};border-bottom:1px solid {T.BORDER};">{row[c]}</td>' for c in cols])
            rows_html += f"<tr>{cells}</tr>"
        html += f'<div style="overflow-x:auto;border:1px solid {T.BORDER};border-radius:10px;"><table style="width:100%;border-collapse:collapse;background:{T.BG};"><thead><tr>{header}</tr></thead><tbody>{rows_html}</tbody></table></div>'
        html += f'<p style="color:{T.TEXT_MUTED};font-size:0.6rem;margin-top:8px;">{len(df)} filas devueltas</p>'
    if not html:
        html = f'<p style="color:{T.TEXT_MUTED};font-size:0.8rem;">Consulta procesada sin resultados tabulares.</p>'
    return html


def copilot_fn(question: str):
    if not question or not question.strip():
        return "", f'<p style="color:{T.TEXT_MUTED};">Escribe una pregunta para el Copilot.</p>', ""
    try:
        w = get_client()
        conv = w.genie.start_conversation(space_id=GENIE_SPACE_ID, content=question)
        cid, mid = conv.conversation_id, conv.message_id
        for _ in range(30):
            time.sleep(2)
            msg = w.genie.get_message(space_id=GENIE_SPACE_ID, conversation_id=cid, message_id=mid)
            if "COMPLETED" in str(msg.status):
                if msg.attachments:
                    narratives = []
                    sql_query = ""
                    df = pd.DataFrame()
                    for att in msg.attachments:
                        if att.text and att.text.content:
                            narratives.append(att.text.content)
                        if att.query and att.query.query and not sql_query:
                            sql_query = re.sub(r'\bLIKE\b', 'ILIKE', att.query.query, flags=re.IGNORECASE)
                            df = run_sql(sql_query, use_cache=False)
                    narr = "\n\n".join(narratives)
                    route_html = _format_copilot_route("Genie SQL Analytics")
                    result_html = _format_copilot_result(narr, df)
                    return route_html, result_html, sql_query
                return _format_copilot_route("Genie"), f'<p style="color:{T.TEXT_MUTED};">Consulta procesada sin resultados tabulares.</p>', ""
            elif "FAILED" in str(msg.status) or "CANCEL" in str(msg.status):
                return "", f'<p style="color:{T.RED};">Genie no pudo resolver la consulta. Intenta reformularla.</p>', ""
        return "", f'<p style="color:{T.ORANGE};">Timeout. Intenta de nuevo.</p>', ""
    except Exception as e:
        return "", f'<p style="color:{T.RED};">Error: {str(e)}</p>', ""
