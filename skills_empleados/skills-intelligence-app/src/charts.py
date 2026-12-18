"""Charts, Plotly light theme styling.

Executive consulting style: white backgrounds, clean axes,
Viewo Telecom blue accents. Minimal, professional.
"""
import plotly.graph_objects as go
from src.config import Theme as T


def light_fig(fig: go.Figure, h: int = 380, title: str = None, has_axes: bool = True) -> go.Figure:
    """Apply Viewo Telecom Premium Light styling to any Plotly figure."""
    layout = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=T.BG_CARD,
        font=dict(family=T.FONT, color=T.TEXT_DIM, size=11),
        height=h,
        margin=dict(l=50, r=20, t=50 if title else 15, b=45),
        title=dict(
            text=title,
            font=dict(size=13, color=T.BLUE_DARK, weight=700),
            x=0.01, y=0.97
        ) if title else None,
        showlegend=True,
        legend=dict(
            font=dict(size=10, color=T.TEXT_DIM),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
        ),
    )
    if has_axes:
        axis_style = dict(
            gridcolor=T.BORDER,
            zerolinecolor=T.GREY_MED,
            tickfont=dict(color=T.TEXT_MUTED, size=10),
            linecolor=T.BORDER,
        )
        layout["xaxis"] = axis_style
        layout["yaxis"] = dict(**axis_style)
    fig.update_layout(**layout)
    return fig


# Keep backward compatibility alias
dark_fig = light_fig
