"""SQL Query Definitions, Centralized query catalog.

All queries reference CATALOG_SCHEMA from config.
Parameterized queries are factory functions.
"""
from src.config import CATALOG_SCHEMA


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LITERAL ESCAPING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _lit(value: str) -> str:
    """Escapa un string para interpolarlo dentro de comillas simples en SQL."""
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


def _like(value: str) -> str:
    """Escapa un string para un patron LIKE (comodines % y _ como literales)."""
    return _lit(value).replace("%", "\\%").replace("_", "\\_")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KPIs
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
KPI_EMPLOYEES = f"SELECT COUNT(DISTINCT employee_id) FROM {CATALOG_SCHEMA}.gold_skill_confidence"
KPI_SKILLS = f"SELECT COUNT(*) FROM {CATALOG_SCHEMA}.skill_taxonomy_silver"
KPI_CRITICAL_GAPS = f"SELECT COUNT(*) FROM {CATALOG_SCHEMA}.gold_skill_gap WHERE gap_severity='critical_gap'"
KPI_STRONG_FITS = f"SELECT COUNT(*) FROM {CATALOG_SCHEMA}.gold_internal_mobility_match WHERE match_tier='Strong Fit'"
KPI_AVG_CONFIDENCE = f"SELECT ROUND(AVG(confidence_score),1) FROM {CATALOG_SCHEMA}.gold_skill_confidence"
KPI_EXPERT_VERIFIED = f"SELECT COUNT(*) FROM {CATALOG_SCHEMA}.gold_skill_confidence WHERE confidence_tier='Expert Verified'"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AGGREGATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONFIDENCE_TIERS = f"SELECT confidence_tier, COUNT(*) as n FROM {CATALOG_SCHEMA}.gold_skill_confidence GROUP BY 1 ORDER BY n DESC"
TOP_CRITICAL_GAPS = f"SELECT skill_name_en as skill, COUNT(*) as n FROM {CATALOG_SCHEMA}.gold_skill_gap WHERE gap_severity='critical_gap' GROUP BY 1 ORDER BY n DESC LIMIT 10"
MOBILITY_TIERS = f"SELECT match_tier, COUNT(*) as n FROM {CATALOG_SCHEMA}.gold_internal_mobility_match GROUP BY 1"
HEATMAP_GAPS = f"SELECT department, gap_severity, COUNT(*) as n FROM {CATALOG_SCHEMA}.gold_skill_gap GROUP BY 1, 2"
TAXONOMY_SUMMARY = f"SELECT category_l1, COUNT(*) as skills, SUM(CASE WHEN is_emerging=true THEN 1 ELSE 0 END) as emerging FROM {CATALOG_SCHEMA}.skill_taxonomy_silver GROUP BY 1 ORDER BY skills DESC"
EMPLOYEES_LIST = f"SELECT p.employee_id, FIRST(p.assigned_role) as job_title, FIRST(g.department) as department FROM {CATALOG_SCHEMA}.gold_employee_profile p LEFT JOIN (SELECT DISTINCT employee_id, department FROM {CATALOG_SCHEMA}.gold_skill_gap) g ON p.employee_id = g.employee_id GROUP BY p.employee_id ORDER BY p.employee_id"
DEPARTMENTS = f"SELECT DISTINCT department FROM {CATALOG_SCHEMA}.gold_skill_gap ORDER BY department"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PARAMETERIZED QUERIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def employee_skills(eid: str) -> str:
    return f"SELECT skill_name_en as skill, confidence_score, confidence_tier, category_l1, total_evidence_count as evidence_sources FROM {CATALOG_SCHEMA}.gold_skill_confidence WHERE employee_id='{_lit(eid)}' ORDER BY confidence_score DESC"

def employee_gaps(eid: str) -> str:
    return f"SELECT skill_name_en as skill, gap_severity, priority_score, recommended_action FROM {CATALOG_SCHEMA}.gold_skill_gap WHERE employee_id='{_lit(eid)}' ORDER BY priority_score DESC"

def employee_matches(eid: str) -> str:
    return f"SELECT vacancy_title, match_tier, overall_fit_score, skills_matched_list as matched_skills, adjacent_skills_count as adjacent_skills, learning_potential_score as learning_potential_skills FROM {CATALOG_SCHEMA}.gold_internal_mobility_match WHERE employee_id='{_lit(eid)}' ORDER BY overall_fit_score DESC LIMIT 5"

def vacancy_shortlist(dept_filter: str = "", min_score: int = 50) -> str:
    parts = [f"overall_fit_score >= {min_score}"]
    if dept_filter and dept_filter != "Todos":
        parts.append(f"vacancy_department='{_lit(dept_filter)}'")
    where = "WHERE " + " AND ".join(parts)
    return f"SELECT employee_id, vacancy_title, vacancy_department, match_tier, ROUND(overall_fit_score,1) as score, skills_matched_list as matched_skills, adjacent_skills_count as adjacent_skills, learning_potential_score as learning_potential_skills FROM {CATALOG_SCHEMA}.gold_internal_mobility_match {where} ORDER BY overall_fit_score DESC LIMIT 30"

def gaps_by_department(dept: str = "Todos") -> str:
    where = "" if dept == "Todos" else f"WHERE department='{_lit(dept)}'"
    return f"SELECT skill_name_en as skill, gap_severity, COUNT(*) as n FROM {CATALOG_SCHEMA}.gold_skill_gap {where} GROUP BY 1,2 ORDER BY n DESC LIMIT 40"

def taxonomy_full() -> str:
    return f"SELECT category_l1, skill_name_en as skill, frequency_in_org, is_emerging FROM {CATALOG_SCHEMA}.skill_taxonomy_silver ORDER BY category_l1, frequency_in_org DESC"

def normalization_examples() -> str:
    return f"SELECT n.original_text as original_skill, n.skill_name_en as canonical, t.category_l1, n.original_language as language_detected, ROUND(n.similarity_score, 2) as confidence FROM {CATALOG_SCHEMA}.gold_skill_normalization n LEFT JOIN {CATALOG_SCHEMA}.skill_taxonomy_silver t ON n.skill_canonical_id = t.skill_canonical_id ORDER BY n.similarity_score DESC LIMIT 20"

def search_taxonomy_query(term: str) -> str:
    t = _like(term.lower().strip())
    return f"SELECT DISTINCT t.skill_name_en as skill, t.category_l1, t.category_l2, t.frequency_in_org, t.is_emerging, t.skill_name_es FROM {CATALOG_SCHEMA}.skill_taxonomy_silver t LEFT JOIN {CATALOG_SCHEMA}.skill_synonyms_silver s ON t.skill_canonical_id = s.skill_canonical_id WHERE LOWER(t.skill_name_en) LIKE '%{t}%' OR LOWER(t.skill_name_es) LIKE '%{t}%' OR LOWER(s.synonym_text) LIKE '%{t}%' ORDER BY t.frequency_in_org DESC LIMIT 20"
