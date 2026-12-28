"""One colour system for every chart, applied just before a chart is drawn.

Colours say what kind of information they carry:
- one series: navy, whatever the chart;
- several series: the SERIES colours, always in this order. The first eight were
  checked for colour-blind readers;
- a rise or fall: navy above the baseline, amber below it. It says which way a
  figure moved, not whether that is good or bad;
- heatmaps: pale to dark navy.

Only colours are set here. The values, chart types and labels are not touched.
"""
import re

SERIES = ["#1D4F91", "#D98E04", "#00919A", "#B4472E", "#5F97DB",
          "#6A4C93", "#7C8B2D", "#A85C84", "#6B7785", "#8C6A3F"]
NAVY, AMBER = SERIES[:2]
RAMP = ["#EAF1F9", "#BDD2EA", "#7FA6D3", "#3F74B3", "#1D4F91", "#0B2A55"]
# Paler steps, only for pies with more than ten slices
MORE = ["#9DB4D3", "#E8BE6D", "#7CC4C8", "#D9A294", "#ABA0C4", "#BDC58A"]
GREY = "#6B7785"  # "Others" in a pie, and background bands

# The colours the charts are built with: the modules' own list, Plotly's and Streamlit's
_BUILT_WITH = [
    ["#2C5F8A", "#C1440E", "#4C8C4A", "#8A5FC1", "#C19A2C", "#3A9BA0", "#B03A5B", "#6B6B6B", "#5B7C99", "#9C6B30"],
    ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A", "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52"],
    [f"#{i:06d}" for i in range(1, 11)],
]
_SLOT = {colour: i for colours in _BUILT_WITH for i, colour in enumerate(colours)}

_ROSE, _FELL = {"Up", "Increase", "Backlog grew"}, {"Down", "Decrease", "Backlog shrank"}


def _slot(colour):
    return _SLOT.get(colour.upper()) if isinstance(colour, str) else None


def _parts(trace):
    """The places in a trace that hold one colour for the whole series."""
    return [part for part in (getattr(trace, "marker", None), getattr(trace, "line", None))
            if part is not None and _slot(getattr(part, "color", None)) is not None]


def _series(fig):
    slots = {}
    names = {t.name for t in fig.data if t.name}
    moves = bool(names) and names <= _ROSE | _FELL
    for trace in fig.data:
        for part in _parts(trace):
            place = slots.setdefault(_slot(part.color), len(slots))
            part.color = (NAVY if trace.name in _ROSE else AMBER) if moves else SERIES[place]
        if _slot(getattr(trace, "fillcolor", None)) is not None:
            trace.fillcolor = SERIES[slots.setdefault(_slot(trace.fillcolor), len(slots))]
        if trace.type in ("pie", "treemap"):
            trace.marker.line = dict(color="white", width=1.5)
            names = [str(n) for n in (trace.labels if trace.type == "pie" and trace.labels is not None else [])]
            if {"Other", "Others"} & set(names) and len(set(names)) == len(names) <= len(SERIES):
                bright = iter(c for c in SERIES if c != GREY)
                trace.marker.colors = [GREY if n in ("Other", "Others") else next(bright) for n in names]
            elif trace.marker.colors is not None:
                order = {}
                trace.marker.colors = [c if _slot(c) is None else SERIES[order.setdefault(_slot(c), len(order))]
                                       for c in trace.marker.colors]
    # A trend line takes the colour of the series it belongs to
    main = {t.name: t.line.color for t in fig.data if t.type == "scatter" and t.name and t.line.dash in (None, "solid")}
    for trace in fig.data:
        if trace.type == "scatter" and trace.line.dash not in (None, "solid"):
            owner = main.get(re.sub(r"[ (]*trend[)]*$", "", trace.name or "", flags=re.I))
            if owner:
                trace.line.color = owner
    fig.update_layout(colorway=SERIES, piecolorway=SERIES + MORE, treemapcolorway=SERIES)


def _scale(fig):
    """Colours that follow a value."""
    axis = fig.layout.coloraxis
    if not axis.colorscale and not any(t.type == "heatmap" for t in fig.data):
        return
    bars = bool(fig.data) and all(t.type == "bar" for t in fig.data)
    if not bars:
        axis.colorscale = [[i / (len(RAMP) - 1), c] for i, c in enumerate(RAMP)]
        return
    # The length of each bar already shows its value, so colour only tells rises from falls
    measure = f"{axis.colorbar.title.text or ''} {fig.layout.title.text or ''}".lower()
    axis.update(cmid=100 if "index" in measure else 0, showscale=False,
                colorscale=[[0, AMBER], [0.5, AMBER], [0.5, NAVY], [1, NAVY]])


def apply(fig):
    _series(fig)
    _scale(fig)
    for shape in fig.layout.shapes:
        if _slot(shape.fillcolor) is not None:
            shape.fillcolor = GREY
