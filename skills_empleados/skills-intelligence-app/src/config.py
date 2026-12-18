"""Configuration, Environment variables and Viewo Telecom Premium Theme.

Single source of truth for all settings and color system.
Executive Consulting Style: Clean, light, 60-30-10 rule.
"""
import os


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENVIRONMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GENIE_SPACE_ID = os.getenv("GENIE_SPACE_ID", "")  # set in app.yaml or the environment
LLM_ENDPOINT = "databricks-meta-llama-3-3-70b-instruct"
WAREHOUSE_ID = os.getenv("DATABRICKS_WAREHOUSE_ID", "")  # set in app.yaml or the environment
CATALOG_SCHEMA = "skills_demo.skills_empleados"
CACHE_TTL = 180  # seconds


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# VIEWO PREMIUM LIGHT THEME, Executive Consulting Style
# 60% whites/greys, 30% Viewo Telecom blues, 10% functional accent
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
class Theme:
    """Viewo Telecom/Viewo Premium Light, Executive Consulting."""

    # Canvas (60%, whites & light greys)
    BG = "#FFFFFF"
    BG_CARD = "#F7F9FC"
    BG_ELEVATED = "#F0F4F8"
    BORDER = "#DCE3EA"
    GLASS = "rgba(247, 249, 252, 0.85)"

    # Primary blues (30%, Viewo Telecom blue system)
    BLUE = "#0057B8"           # Azul Viewo principal
    BLUE_DARK = "#003B70"      # Azul oscuro (títulos, headers)
    BLUE_BRIGHT = "#009FE3"    # Azul brillante digital
    BLUE_LIGHT = "#00B0F0"     # Azul claro UI

    # Functional accents (10%, semantic colors)
    GREEN = "#00A859"          # Verde analytics / éxito
    GREEN_SEC = "#43B02A"      # Verde secundario
    GREEN_LIGHT = "#7ED957"    # Verde claro moderno
    ORANGE = "#F28C00"         # Naranja mediación / warning
    RED = "#E53935"            # Rojo warning / critical
    PURPLE = "#6F42C1"         # Morado governance

    # Turquesas digitales (series adicionales)
    TEAL = "#00C7B1"
    TEAL_MED = "#00D1C1"
    TEAL_LIGHT = "#5CE1E6"

    # Typography
    TEXT = "#0B1F33"           # Texto principal (casi negro)
    TEXT_DIM = "#334155"       # Texto normal
    TEXT_MUTED = "#5F6B7A"     # Texto secundario
    FONT = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"

    # Grises corporativos
    GREY_BORDER = "#D9E1E8"
    GREY_MED = "#A7B1BC"

    # Semantic aliases
    SUCCESS = GREEN
    WARNING = ORANGE
    DANGER = RED
    INFO = BLUE

    # Chart color sequence (for Plotly)
    SEQUENCE = [BLUE, GREEN, ORANGE, PURPLE, RED, BLUE_BRIGHT, GREEN_SEC, TEAL]
