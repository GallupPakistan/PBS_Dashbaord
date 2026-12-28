"""Shows a topic one chart at a time instead of stacking every chart down the page.

The render_* functions in the *_analytics modules are not changed. While one of
them runs, its `st` calls go to a ChartPage, which follows the "#### title"
headings to know which chart each call belongs to:

- calls for the selected chart are drawn as they are;
- calls for the other charts draw nothing, and their widgets return the value
  the visitor last chose (or the default), so the calculations are the same;
- filters that come before the first chart stay above the chart, and the key
  numbers and notes go in their own places on the page.
"""
import re
import textwrap
import threading

import streamlit as st

import wording

# Controls that sit in one chart but also drive later ones. They are shown
# above the chart for every chart they affect.
# {widget key: how many of the following charts it affects}
SHARED_CONTROLS = {"museum_rank_metric": 3, "heritage_rank_metric": 3, "mon_year": 2}

# More value labels than this on a line chart overlap at phone width.
MAX_PHONE_LABELS = 6
MAX_PHONE_NAMES = 16

_active = threading.local()


class _Router:
    """The `st` seen by the analytics modules: the ChartPage of the visitor being
    served, or plain Streamlit. Visitors are served in parallel threads that
    share these modules, so the page is looked up per thread."""

    def __getattr__(self, name):
        return getattr(getattr(_active, "page", None) or st, name)


def install(*modules):
    router = _Router()
    for m in modules:
        m.st = router


_WIDGETS = {"radio", "selectbox", "multiselect", "select_slider", "checkbox"}
_NOTES = {"info", "warning", "caption", "write", "markdown", "dataframe"}


def _on_phone():
    return "Mobi" in (st.context.headers.get("User-Agent") or "")


def _wrap(text, width):
    return "<br>".join(textwrap.wrap(text, width)) if text and "<br>" not in text else text


def _legend_rows(fig):
    names = []
    for t in fig.data:
        if t.type == "pie":
            names += [str(v) for v in (t.labels if t.labels is not None else [])]
        elif t.name and getattr(t, "showlegend", False) is not False:
            names.append(str(t.name))
    if not names or fig.layout.showlegend is False or (
            len(names) < 2 and len(fig.data) < 2 and not getattr(fig.data[0], "showlegend", False)):
        return 0
    names = list(dict.fromkeys(names))
    if len(names) > 8:  # Plotly lines long legends up in equal columns
        return -(-len(names) // max(1, 340 // (50 + 8 * max(map(len, names)))))
    rows, used = 1, 0
    for name in names:
        width = 50 + 8 * len(name)
        if used and used + width > 340:
            rows, used = rows + 1, 0
        used += width
    return rows


def _categories(fig, side):
    """The category names along one side of a bar chart or heatmap, in order."""
    names = {}
    for t in fig.data:
        values = getattr(t, side, None) if t.type in ("bar", "heatmap") else None
        if values is not None and len(values) and all(isinstance(v, str) for v in values):
            names.update(dict.fromkeys(values))
    return list(names)


def _short(name, room=22):
    return name if len(name) <= room else name[:room - 1].rstrip() + "…"


def _fit_names(fig):
    """Shorten long names beside the bars and give the chart the height they
    need. The full name still shows on tap."""
    extra = 0
    for side, update in (("x", fig.update_xaxes), ("y", fig.update_yaxes)):
        names = _categories(fig, side)
        if not names:
            continue
        if side == "x" and (max(map(len, names)) > 22 or len(names) > MAX_PHONE_NAMES):
            shown = names[::-(-len(names) // MAX_PHONE_NAMES)]
            update(tickmode="array", tickvals=shown, ticktext=[_short(n) for n in shown])
        if side == "y":
            extra = max(extra, 24 * len(names) - 260)
            if len(names) > 8 or max(map(len, names)) > 22:
                update(tickmode="array", tickvals=names, ticktext=[_short(n) for n in names])
        elif len(names) > 5:
            extra = max(extra, 7 * min(22, max(map(len, names))) - 50)
    if extra > 0:
        fig.update_layout(height=(fig.layout.height or 450) + extra)


def _fit_phone(fig):
    """Make a chart readable on a phone: bigger text, the legend under the chart
    instead of beside it, and no words running into each other. The values,
    chart type and colours stay the same, and tapping a point shows its value."""
    if fig.layout.title.text:
        lines = textwrap.wrap(fig.layout.title.text, 36)
        fig.update_layout(title_text="<br>".join(lines), title_font_size=17)
        fig.update_layout(margin_t=max(fig.layout.margin.t or 0, 26 + 24 * len(lines)))
    else:
        top = fig.layout.margin.t
        fig.update_layout(margin_t=30 if top is None else min(top, 30))
    axis_text = dict(tickfont_size=14, title_font_size=15)
    fig.for_each_xaxis(lambda a: a.update(title_text=_wrap(a.title.text, 34), **axis_text))
    fig.for_each_yaxis(lambda a: a.update(title_text=_wrap(a.title.text, 30), **axis_text))
    # Slanted or forced-flat labels collide when narrow: stand them up, or let
    # Plotly turn them if they don't fit.
    fig.for_each_xaxis(lambda a: a.update(tickangle=None if a.tickangle == 0 else -90)
                       if a.tickangle is not None else None)
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)

    _fit_names(fig)

    labelled = [t for t in fig.data if t.type == "scatter" and "text" in (t.mode or "")]
    if sum(len(t.x) if t.x is not None else 0 for t in labelled) > MAX_PHONE_LABELS:
        for t in labelled:
            t.mode = "+".join(m for m in t.mode.split("+") if m != "text") or "markers"
    for t in fig.data:
        if t.type == "heatmap" and t.texttemplate and len(_categories(fig, "x")) > 6:
            t.texttemplate = None  # the figures don't fit inside the squares
        if t.type in ("bar", "pie", "scatter"):
            t.textfont.size = 13
    fig.update_layout(uniformtext_minsize=11, uniformtext_mode="hide", hoverlabel_font_size=15)

    rows = _legend_rows(fig)
    if rows:
        fig.update_layout(height=(fig.layout.height or 450) + 24 * rows, legend=dict(
            orientation="h", x=0, xanchor="left", y=0, yanchor="bottom", yref="container",
            font_size=14, title_text=""))
        fig.update_layout(margin_b=24 * rows + (90 if any(t.type != "pie" for t in fig.data) else 20))
    if fig.layout.coloraxis.colorbar.title.text or fig.layout.coloraxis.colorscale:
        fig.update_layout(coloraxis_colorbar=dict(thickness=12, tickfont_size=13, title_text=""))


def _default(kind, options, kwargs):
    if kind == "checkbox":
        return kwargs.get("value", False)
    if kind == "multiselect":
        return list(kwargs.get("default") or [])
    if kind == "select_slider":
        return kwargs.get("value", options[0])
    return options[kwargs.get("index", 0)] if options else None


class _Box:
    """Stands in for a column, container or expander."""

    def __init__(self, page, make, parent, fixed=False):
        self._page, self._make, self._parent = page, make, parent
        self._section, self._fixed, self._real = page.current, fixed, None

    def _area(self):
        if self._real is None:
            self._real = self._make(self._parent())
        return self._real

    def __enter__(self):
        self._page.boxes.append(self)
        return self

    def __exit__(self, *exc):
        self._page.boxes.remove(self)
        return False

    def __getattr__(self, name):
        def call(*args, **kwargs):
            with self:
                return getattr(self._page, name)(*args, **kwargs)
        return call


class ChartPage:
    def __init__(self, topic, selected, filters, body, notes):
        self.topic, self.selected = topic, selected
        self.filters, self.body, self.notes = filters, body, notes
        self.titles, self.numbers, self.boxes = [], [], []
        self.current = -1  # -1 = before the first chart
        self._kept = st.session_state.setdefault("kept_choices", {})

    # ---- where a call is drawn
    def _box(self):
        for box in reversed(self.boxes):
            if box._section == self.current:
                return box
        return None

    def _area(self):
        box = self._box()
        return box._area() if box else self.body

    def _visible(self):
        return self.current == self.selected

    # ---- layout
    def columns(self, spec, **kwargs):
        made = []

        def column(i):
            def make(parent):
                if not made:
                    made.extend(parent.columns(spec, **kwargs))
                return made[i]
            return make

        parent = self._parent(self.filters)
        count = spec if isinstance(spec, int) else len(spec)
        return [_Box(self, column(i), parent) for i in range(count)]

    def _parent(self, before_first_chart):
        if self.current < 0:
            return lambda: before_first_chart
        area = self._area() if self._visible() else None
        return lambda: area

    def container(self, **kwargs):
        return _Box(self, lambda parent: parent.container(**kwargs), self._parent(self.notes),
                    fixed=self.current < 0)

    def expander(self, label, **kwargs):
        # The only expander holds notes about the whole topic, so it is always shown.
        return _Box(self, lambda parent: parent.expander(wording.note(label), **kwargs), lambda: self.notes, fixed=True)

    def divider(self):
        pass

    # ---- headings, numbers, widgets, everything else
    def markdown(self, text, *args, **kwargs):
        if str(text).startswith("#### "):
            self.titles.append(wording.title(re.sub(r"^\d+[.] *", "", text[5:].strip())))
            self.current += 1
            if self._visible():
                self.body.markdown(f"#### {self.titles[-1]}")
            return None
        return self._draw("markdown", text, *args, **kwargs)

    def metric(self, label, value, delta=None, **kwargs):
        if label in wording.FILLER_NUMBERS:
            return
        if self.current < 0:
            self.numbers.append((label, value, delta))
        else:
            self._draw("metric", wording.number_label(label), value, delta, **kwargs)

    def _widget(self, kind, label, options, kwargs):
        name = kwargs.get("key") or label
        key = f"{self.topic}|{name}"
        shared = 0 < self.selected - self.current <= SHARED_CONTROLS.get(name, 0)
        if self.current >= 0 and not self._visible() and not shared:
            kept = self._kept.get(key)
            valid = kept is not None and (options is None or all(
                v in options for v in (kept if kind == "multiselect" else [kept])))
            return kept if valid else _default(kind, options, kwargs)

        kwargs = {**kwargs, "key": key}
        if key not in st.session_state and key in self._kept:
            kept = self._kept[key]
            if options is None or all(v in options for v in (kept if kind == "multiselect" else [kept])):
                st.session_state[key] = kept
                for arg in ("index", "default", "value"):
                    kwargs.pop(arg, None)
        area = self.filters if shared or (self.current < 0 and not self._box()) else self._area()
        draw = getattr(area, kind)
        value = draw(label, **kwargs) if options is None else draw(label, options, **kwargs)
        self._kept[key] = value
        return value

    def _draw(self, name, *args, **kwargs):
        box = self._box()
        if box and box._fixed:
            area = box._area()
        elif self.current < 0:
            area = self.notes if name in _NOTES else self.filters
        elif self._visible():
            area = self._area()
        else:
            return None
        if args and name in ("info", "warning", "caption", "markdown"):
            args = (wording.note(args[0]), *args[1:])
        return getattr(area, name)(*args, **kwargs)

    def plotly_chart(self, fig, *args, **kwargs):
        if self._visible():
            wording.chart(fig)
            if _on_phone():
                _fit_phone(fig)
        return self._draw("plotly_chart", fig, *args, **kwargs)

    def __getattr__(self, name):
        if name in _WIDGETS:
            def widget(label, options=None, *args, **kwargs):
                if args:
                    raise TypeError(f"{name}: pass everything after the options by name")
                return self._widget(name, label, None if name == "checkbox" else list(options), kwargs)
            return widget
        return lambda *args, **kwargs: self._draw(name, *args, **kwargs)


def _go(key, index):
    st.session_state[key] = index


def _picked(key, widget_key):
    st.session_state[key] = st.session_state[widget_key]


def show(topic, render):
    """Run `render` and show only the chart the visitor picked."""
    key = f"chart|{topic}"
    selected = st.session_state.setdefault(key, 0)

    with st.container(key="chart_page"):
        side, main = st.columns([1, 3.2], gap="medium")
        with side:
            chart_list = st.container(key="laptop_charts")
        with main:
            with st.container(key="chart_main"):
                numbers = st.container(key="numbers")
                phone_picker = st.container(key="phone_charts")
                filters = st.container(key="filters")
                body = st.container(key="chart_body")
                buttons = st.container(key="phone_buttons")
                notes = st.container(key="notes")

    page = ChartPage(topic, selected, filters, body, notes)
    _active.page = page
    try:
        render()
    finally:
        _active.page = None

    count = len(page.titles)
    if count and selected >= count:  # a filter left this topic with fewer charts
        st.session_state[key] = count - 1
        st.rerun()

    if page.numbers:
        for col, (label, value, delta) in zip(numbers.columns(len(page.numbers)), page.numbers):
            col.metric(wording.number_label(label), value)
            if delta:  # plain text: most of these are context, not a rise or fall
                col.caption(wording.note(delta))

    if count > 1:
        options = list(range(count))
        for area, kind, wkey, label in (
            (chart_list, "radio", f"list|{topic}", "Choose a chart"),
            (phone_picker, "selectbox", f"drop|{topic}", f"Chart {selected + 1} of {count}"),
        ):
            st.session_state[wkey] = selected
            getattr(area, kind)(label, options, format_func=lambda i: page.titles[i], key=wkey,
                                on_change=_picked, args=(key, wkey))
        before, after = buttons.columns(2)
        before.button("‹ Previous", key="previous_chart", disabled=selected == 0,
                      on_click=_go, args=(key, selected - 1), use_container_width=True)
        after.button("Next chart ›", key="next_chart", disabled=selected == count - 1, type="primary",
                     on_click=_go, args=(key, selected + 1), use_container_width=True)
