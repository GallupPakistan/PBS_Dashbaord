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

import chart_colours
import wording

# Controls that sit in one chart but also drive later ones. They are shown
# above the chart for every chart they affect.
# {widget key: how many of the following charts it affects}
SHARED_CONTROLS = {"museum_rank_metric": 3, "heritage_rank_metric": 3, "mon_year": 2}

# Charts that a topic's filter cannot change, because they always show every level,
# province and so on. The filter is left out there, so nobody picks something and
# sees nothing happen. {widget key: places of those charts in the list, from 0}
NO_EFFECT = {
    "ap_court": {4},  # Court comparison
    "zoo_sel": {8},  # Compare total visitors across all 4 zoos
    "museum_incl_lahore": {0, 1, 2, 3, 4, 5, 10},  # everything but the rankings
    "hiv_month": {5},  # Trend across months
    "vt_topic": {6},  # Veterinary vs Animal Husbandry
    "tm_region": {4, 7},  # Compare all regions, Region ranking
    "tb_quarter": {5},  # Trend across quarters
    "hp_province": {4, 5, 8},  # Compare all provinces, Share of national beds
    "edu_sch_level": {6, 7},  # Enrolment across all levels
    "edu_col_level": {6, 7},
    "edu_uni_level": {6, 7},
}

# In the Filters panel, a filter with longer names than this takes a whole row.
MAX_HALF_ROW = 15

# The highest number the Filters button can show.
MOST_COUNTED = 60

# A list of choices longer than this can be searched by typing.
MAX_LIST_WITHOUT_SEARCH = 15

# More value labels than this on a line chart run into each other.
MAX_PHONE_LABELS = 6
MAX_LAPTOP_LABELS = 14
MAX_PHONE_NAMES = 16
# Up to this many sideways bars, each name sits above its bar, in full.
MAX_NAMES_ABOVE = 12
# Axis names that add nothing next to labels such as 2019 or March.
PLAIN_AXES = {None, "", "Year", "Month", "Quarter"}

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
    """The page switches to its phone layout below 768px, so the charts follow the
    width the browser reports. Until it has, the kind of browser decides."""
    narrow = (st.session_state.get("screen") or {}).get("narrow")
    return "Mobi" in (st.context.headers.get("User-Agent") or "") if narrow is None else narrow


_screen = st.components.v2.component("gallup_screen_width", js="""
export default function({setStateValue, data}) {
  let known = data.phone;
  const check = () => {
    const narrow = window.innerWidth < 768;
    if (narrow === known) return;
    known = narrow;
    setStateValue("narrow", narrow);
  };
  let timer;
  const later = () => { clearTimeout(timer); timer = setTimeout(check, 300); };
  check();
  window.addEventListener("resize", later);
  return () => { clearTimeout(timer); window.removeEventListener("resize", later); };
}""")


def watch_screen():
    """Redraw the charts when the browser turns out narrower or wider than thought."""
    _screen(key="screen", data={"phone": _on_phone()}, height=1, on_narrow_change=lambda: None)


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


def _names_above(fig):
    """Write each name above its sideways bar instead of beside it, so the bars
    can use the whole width. Returns the chart height, or 0 if it doesn't apply."""
    names = _categories(fig, "y")
    if len(fig.data) != 1 or fig.data[0].type != "bar" or not 0 < len(names) <= MAX_NAMES_ABOVE:
        return 0
    slot = 42
    for name in names:
        fig.add_annotation(x=0, xref="paper", xanchor="left", y=name, yanchor="middle", yshift=slot * 0.42,
                           text=_short(name, 44), showarrow=False, font=dict(size=13), align="left")
    fig.update_yaxes(showticklabels=False, ticks="")
    fig.update_layout(bargap=0.55)
    return slot * len(names) + 18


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
            extra = max(extra, 24 * len(names) - 250)
            if len(names) > 8 or max(map(len, names)) > 22:
                update(tickmode="array", tickvals=names, ticktext=[_short(n) for n in names])
        elif len(names) > 5:
            extra = max(extra, 7 * min(22, max(map(len, names))) - 50)
    return extra


def _fit_phone(fig, beside_switch):
    """Make a chart readable on a phone: bigger text, the legend under the chart
    and the unit above it instead of at the sides, a height that suits a narrow
    screen, and no words running into each other. The values, chart type and
    colours stay the same, and tapping a point shows its value."""
    # What the chart measures reads across the top, not along its sides. Names such
    # as Punjab or Murder explain themselves, so their side needs no title at all.
    sideways = bool(_categories(fig, "y")) and all(t.type == "bar" for t in fig.data)
    unit = (fig.layout.xaxis.title.text if sideways else "" if _categories(fig, "y") else fig.layout.yaxis.title.text) or ""
    unit = "<br>".join(textwrap.wrap(unit.replace("<br>", " "), 23 if beside_switch else 48))
    if sideways:  # every bar carries its value, so the numbers underneath only repeat it
        fig.update_xaxes(title_text="", showticklabels=False)
    elif _categories(fig, "x"):
        fig.update_xaxes(title_text="")
    lines = textwrap.wrap(fig.layout.title.text or "", 23 if beside_switch else 36)
    title = [f"<b>{line}</b>" for line in lines] + ([f'<span style="font-weight:400;color:#526079">{unit}</span>'] if unit else [])
    fig.update_layout(title=dict(text="<br>".join(title), font=dict(size=14, weight="normal"), x=0, xanchor="left", xref="container",
                                 y=1, yanchor="top", yref="container", pad=dict(l=0, t=11, b=0)))
    top = max(14 + 19 * (len(title) + unit.count("<br>")), 46 if beside_switch else 0)
    fig.for_each_yaxis(lambda a: a.update(title_text="", tickfont_size=13))
    fig.for_each_xaxis(lambda a: a.update(
        title_text="" if a.title.text in PLAIN_AXES else _wrap(a.title.text, 26), title_font_size=14, tickfont_size=13))
    # Plotly keeps room for an axis title even when there is none
    for axis in (*fig.select_xaxes(), *fig.select_yaxes()):
        if not axis.title.text:
            axis.update(title_standoff=0, title_font_size=1)
    # Slanted or forced-flat labels collide when narrow: stand them up, or let
    # Plotly turn them if they don't fit.
    fig.for_each_xaxis(lambda a: a.update(tickangle=None if a.tickangle == 0 else -90)
                       if a.tickangle is not None else None)
    longest = max((len(t.x) for t in fig.data if getattr(t, "x", None) is not None), default=0)
    if longest > 11 and fig.layout.xaxis.dtick == 1:  # a label for every year
        fig.update_xaxes(tickangle=-90)
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)

    height = _names_above(fig) or (330 if (fig.layout.height or 0) < 500 else 480) + _fit_names(fig)

    _drop_labels(fig, MAX_PHONE_LABELS)
    for t in fig.data:
        if t.type == "heatmap" and t.texttemplate and len(_categories(fig, "x")) > 6:
            t.texttemplate = None  # the figures don't fit inside the squares
        if t.type in ("bar", "pie", "scatter"):
            t.textfont.size = 13
    fig.update_layout(uniformtext_minsize=11, uniformtext_mode="hide", hoverlabel_font_size=15)

    rows = _legend_rows(fig)
    round_or_boxes = all(t.type in ("pie", "treemap") for t in fig.data)
    words_below = bool(_categories(fig, "x")) or any(
        isinstance(v, str) for t in fig.data if getattr(t, "x", None) is not None for v in list(t.x)[:1])
    below = 4 if round_or_boxes or sideways else (80 if words_below else 34) + (22 if fig.layout.xaxis.title.text else 0)
    # Sideways bars need room for the value written after the longest one
    right = 54 if any(t.type == "bar" and t.orientation == "h" for t in fig.data) else 8
    if sideways and not fig.layout.yaxis.showticklabels and fig.layout.annotations:
        # Nothing is written beside or under these bars, so they need no margin there
        fig.update_xaxes(automargin=False, ticks="")
        fig.update_yaxes(automargin=False)
    fig.update_layout(height=height + top - 14 + 24 * rows,
                      margin=dict(l=0, r=right, t=top, b=below + 24 * rows if rows else 4))
    if rows:
        fig.update_layout(legend=dict(
            orientation="h", x=0, xanchor="left", y=0, yanchor="bottom", yref="container",
            font_size=14, title_text=""))
    if fig.layout.coloraxis.colorbar.title.text or fig.layout.coloraxis.colorscale:
        fig.update_layout(coloraxis_colorbar=dict(thickness=12, tickfont_size=13, title_text=""))
        if all(t.type == "bar" for t in fig.data):  # the bars' own length already shows the value
            fig.update_layout(coloraxis_showscale=False)


def _plain(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _years_are_names(fig):
    """"2011-12" is a year of study or accounts, but Plotly reads it as December 2011, and
    leaves out "2012-13" and every later year because there is no month 13."""
    for t in fig.data:
        x = getattr(t, "x", None)
        if x is not None and any(isinstance(v, str) and re.match(r"\d{4}[-–]\d{2}(?!\d|-)", v) for v in x):
            fig.update_xaxes(type="category")
            return


def _short_quarters(fig):
    """"1st Quarter, 2022 January to March" is too long under a point: write Q1 there.
    The full name still shows when a point is tapped."""
    names = list(dict.fromkeys(v for t in fig.data if getattr(t, "x", None) is not None for v in t.x if isinstance(v, str)))
    short = [re.sub(r"^\s*(\d)\w*\s+Quarter\b.*", r"Q\1", n) for n in names]
    if names and all(re.fullmatch(r"Q\d", n) for n in short):
        fig.update_xaxes(tickmode="array", tickvals=names, ticktext=short)


def _without_choices(title, chosen):
    """A chart's title without the filter choices already written above it:
    "Monthly doses: 0-11 months (2022)" becomes "Monthly doses"."""
    for choice in filter(None, chosen):
        c = re.escape(choice)
        title = re.sub(rf" *\({c}\)", "", title)
        title = re.sub(rf": *{c}(?=$| *\()", "", title)
        title = re.sub(rf"^{c}: *", "", title)
    title = title.strip()
    return title[:1].upper() + title[1:]


def _drop_labels(fig, most):
    """Take the figures off a line chart that has too many to read. Each one still
    shows when its point is pointed at or tapped."""
    labelled = [t for t in fig.data if t.type == "scatter" and "text" in (t.mode or "")]
    if sum(len(t.x) if t.x is not None else 0 for t in labelled) > most:
        for t in labelled:
            t.mode = "+".join(m for m in t.mode.split("+") if m != "text") or "markers"


def _fit_laptop(fig, heading):
    """Use the space at the top of a chart: its title becomes a quiet line under the
    heading, dropped if it only repeats the heading, and a short legend sits on one
    line above the plot instead of taking a strip at the side."""
    title = fig.layout.title.text or ""
    if _plain(title) == _plain(heading):
        title = ""
    names = [t.name for t in fig.data if t.name and t.showlegend is not False]
    beside = not any(t.type in ("pie", "treemap", "heatmap") for t in fig.data) and fig.layout.legend.orientation != "h"
    above = beside and 0 < len(names) and sum(9 + len(n) for n in names) < 80 and fig.layout.showlegend is not False
    top = 16 + (26 if title else 0) + (28 if above else 0)
    fig.update_layout(
        title=dict(text=title and f'<span style="font-weight:400">{title}</span>', x=0, xanchor="left", xref="container", y=1, yanchor="top", yref="container",
                   pad=dict(l=0, t=4, b=0), font=dict(size=14, weight="normal", color="#526079", family="Plus Jakarta Sans, Source Sans, sans-serif")),
        margin_t=top)
    _drop_labels(fig, MAX_LAPTOP_LABELS)
    fig.for_each_yaxis(lambda a: a.update(nticks=6) if a.type != "category" and not _categories(fig, "y") else None)
    if above:
        fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=1, yanchor="top", yref="container",
                                      title_text="", font_size=13))
        fig.update_layout(legend_y=1 - (26 if title else 0) / (fig.layout.height or 450))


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
    def __init__(self, topic, selected, places, body, notes, phone):
        self.topic, self.selected = topic, selected
        # places: heading, filter_bar, choices and switch
        self.places, self.body, self.notes, self.phone = places, body, notes, phone
        self.titles, self.numbers, self.boxes = [], [], []
        self.sheet, self.chosen = None, []  # the panel that the Filters button opens
        self.applied = None  # how many choices differ from what the chart opens with; None = untouched
        self.numbers_for = []  # filter choices that only the key numbers follow here
        self.switch = 0  # length of the words on the Count / % switch just drawn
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

        parent = self._parent(self.places["choices"])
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
                self.places["heading"].markdown(f"#### {self.titles[-1]}")
            return None
        return self._draw("markdown", text, *args, **kwargs)

    def metric(self, label, value, delta=None, **kwargs):
        if label in wording.FILLER_NUMBERS:
            return
        if self.current < 0:
            self.numbers.append((label, value, delta))
        else:
            self._draw("metric", wording.number_label(label), value, delta, **kwargs)

    def _filter_sheet(self):
        if self.sheet is None:
            # A new key each time "Show chart" is tapped, which closes the panel
            closed = st.session_state.setdefault("lists_closed", 0)
            self.sheet = self.places["filter_bar"].popover(
                "Filters", icon=":material/tune:", width="content",
                key=f"filters|{self.topic}|{self.selected}|{closed}").container(key="filter_sheet")
            self.boxes_in_sheet = self.sheet.container(key="sheet_boxes", horizontal=True)
        return self.boxes_in_sheet

    def finish_filters(self):
        """Write what is chosen near the Filters button. The name of the
        container tells the stylesheet to highlight the button, and with which number."""
        if self.sheet is None:
            return
        self.sheet.button("Show chart", key="show_chart", type="primary", width="stretch", on_click=_close_lists)
        if self.chosen:
            # "on_0": changed, but every name was cleared, so there is no number to show
            state = "off" if self.applied is None else f"on_{min(self.applied, MOST_COUNTED)}"
            self.places["said"].container(key=f"filters_{state}").caption(", ".join(self.chosen))

    def _filter(self, kind, label, options, kwargs):
        """One box for each filter, showing its name and what is chosen now, in the panel
        that the Filters button opens."""
        bar = self._filter_sheet()
        words = kwargs.get("format_func", str)
        if kind == "checkbox":
            return bar.checkbox(label, **kwargs)
        if kind == "multiselect":
            return self._tick_list(bar, label, options, words, kwargs)
        if kind == "select_slider" and "value" in kwargs:
            kwargs["index"] = options.index(kwargs.pop("value"))
        kwargs.pop("horizontal", None)
        if max(map(len, map(words, options)), default=0) > MAX_HALF_ROW:
            bar = bar.container(key="whole_row_" + _plain(label).replace(" ", "_"))
        # Only a long list needs typing to find a name; without it no keyboard opens on phones
        search = {} if len(options) > MAX_LIST_WITHOUT_SEARCH else {"filter_mode": None}
        return bar.selectbox(label, options, **search, **kwargs)

    def _tick_list(self, bar, label, options, words, kwargs):
        """Several choices at once: a list of names to tick."""
        key = kwargs["key"]
        chosen = st.session_state.get(key)
        if chosen is None:
            chosen = _default("multiselect", options, kwargs)
        # Kept apart from the tick boxes, because Streamlit forgets those while another chart shows
        st.session_state[key] = chosen
        said = words(chosen[0]) if len(chosen) == 1 else f"{len(chosen)} of {len(options)} chosen"
        sheet = bar.container(key="tick_list")
        sheet.markdown(f"*{label}* **{said}**")
        self._ticks(sheet, key, options, words, chosen)
        return chosen

    def _ticks(self, sheet, key, options, words, chosen):
        buttons = sheet.container(key="tick_buttons", horizontal=True)
        buttons.button("Choose all", key="tick_all", on_click=_set_choice, args=(key, list(options)))
        buttons.button("Clear", key="tick_none", on_click=_set_choice, args=(key, []))
        names = sheet.container(key="tick_names")
        for option in options:
            tick = f"{key}|{option}"
            st.session_state[tick] = option in chosen
            names.checkbox(words(option), key=tick, on_change=_ticked, args=(key, tick, option))

    def _last(self, key, kind, options, kwargs):
        """What the visitor last chose in a filter that isn't drawn now, or the default when
        that choice is no longer offered (each year of TB data names its own quarters)."""
        kept = self._kept.get(key)
        valid = kept is not None and kept != [] and (options is None or all(
            v in options for v in (kept if kind == "multiselect" else [kept])))
        return kept if valid else _default(kind, options, kwargs)

    def _widget(self, kind, label, options, kwargs):
        name = kwargs.get("key") or label
        key = f"{self.topic}|{name}"
        if kind != "checkbox":
            as_in_sheet = kwargs.get("format_func", str)
            kwargs = {**kwargs, "format_func": lambda option: wording.spelled(as_in_sheet(option))}
        shared = 0 < self.selected - self.current <= SHARED_CONTROLS.get(name, 0)
        if self.current >= 0 and not self._visible() and not shared:
            return self._last(key, kind, options, kwargs)
        if self.selected in NO_EFFECT.get(name, ()):
            value = self._last(key, kind, options, kwargs)
            if kind != "checkbox":
                self.numbers_for.append(str(kwargs.get("format_func", str)(value)))
            return value

        usual = _default(kind, options, kwargs)
        kwargs = {**kwargs, "key": key}
        if key not in st.session_state and key in self._kept:
            kept = self._kept[key]
            if options is None or all(v in options for v in (kept if kind == "multiselect" else [kept])):
                st.session_state[key] = kept
                for arg in ("index", "default", "value"):
                    kwargs.pop(arg, None)
        if kind == "multiselect":
            # Another filter can swap the whole list (vaccines differ by age group). The old
            # picks then match nothing and the chart would open empty, so start afresh.
            lists = st.session_state.setdefault("lists_offered", {})
            if lists.get(key, options) != options:
                still = [v for v in self._kept.get(key, []) if v in options]
                st.session_state[key] = still or _default(kind, options, kwargs)
                kwargs.pop("default", None)
            lists[key] = options
        if label == "View as" and self._visible():
            area = self.places["switch"] or self.body.container(key="view_as")
            self.switch = sum(len(str(o)) for o in options)
            value = getattr(area, kind)(label, options, **kwargs)
        else:
            value = self._filter(kind, label, options, kwargs)
        self._kept[key] = value
        if kind == "multiselect" and not value:
            self.body.info(f"Nothing is chosen. Open Filters and tick at least one.")
        if label != "View as":
            if kind == "multiselect":
                if set(value) != set(usual):  # every ticked name counts
                    self.applied = (self.applied or 0) + len(value)
            elif value != usual:
                self.applied = (self.applied or 0) + 1
            words = kwargs.get("format_func", str)
            if kind == "multiselect":
                self.chosen.append(f"{len(value)} of {len(options)} chosen")
            elif kind != "checkbox":
                self.chosen.append(str(words(value)))
            elif value:
                self.chosen.append(re.sub(r" *[(].*", "", label))
        return value

    def _draw(self, name, *args, **kwargs):
        box = self._box()
        if box and box._fixed:
            area = box._area()
        elif self.current < 0:
            area = self.notes if name in _NOTES else self.places["choices"]
        elif self._visible():
            area = self._area()
        else:
            return None
        if args and name in ("info", "warning", "caption", "markdown", "write"):
            args = (wording.note(args[0]), *args[1:])
        elif args and name == "dataframe":
            args = (wording.table(args[0]), *args[1:])
        return getattr(area, name)(*args, **kwargs)

    def plotly_chart(self, fig, *args, **kwargs):
        if self._visible():
            wording.chart(fig)
            chart_colours.apply(fig)
            _years_are_names(fig)
            _short_quarters(fig)
            # A figure written at the edge of the plot is not cut off
            fig.update_traces(cliponaxis=False, selector=lambda t: t.type == "scatter" and "text" in (t.mode or ""))
            title = _without_choices(fig.layout.title.text or "", self.chosen)
            fig.update_layout(title_text=title)
            if _on_phone():
                if self.titles and _plain(title) == _plain(self.titles[-1]):
                    title = ""  # the box above already names the chart
                fig.update_layout(title_text=title)
                unit = (fig.layout.xaxis if _categories(fig, "y") else fig.layout.yaxis).title.text or ""
                titled = bool(fig.layout.title.text)
                # Room for the unit, and any title, to the left of the switch?
                beside = 0 < self.switch <= 6 or bool(self.switch) and not titled and len(unit) + self.switch < 28
                self.switch = 0
                _fit_phone(fig, beside)
                if beside:
                    return self._area().container(key="chart_beside_switch").plotly_chart(fig, *args, **kwargs)
            else:
                _fit_laptop(fig, self.titles[-1] if self.titles else "")
        return self._draw("plotly_chart", fig, *args, **kwargs)

    def __getattr__(self, name):
        if name in _WIDGETS:
            def widget(label, options=None, *args, **kwargs):
                if args:
                    raise TypeError(f"{name}: pass everything after the options by name")
                return self._widget(name, label, None if name == "checkbox" else list(options), kwargs)
            return widget
        return lambda *args, **kwargs: self._draw(name, *args, **kwargs)


def _close_lists():
    st.session_state["lists_closed"] += 1


def _set_choice(key, chosen):
    st.session_state[key] = chosen


def _ticked(key, tick, option):
    rest = [v for v in st.session_state[key] if v != option]
    st.session_state[key] = rest + [option] if st.session_state[tick] else rest


def _go(key, index):
    st.session_state[key] = index


def _picked(key, widget_key):
    # When a filter renames a chart ("Top 10 in 2024" to "Top 10 in 2023"), the browser
    # still sends the old name, which arrives as text. Only a real pick is a number.
    if isinstance(st.session_state[widget_key], int):
        st.session_state[key] = st.session_state[widget_key]


def show(topic, render, topic_menu):
    """Run `render` and show only the chart the visitor picked. `topic_menu` draws
    the list of topics that sits above the list of charts on wider screens."""
    key = f"chart|{topic}"
    selected = st.session_state.setdefault(key, 0)

    with st.container(key="chart_page"):
        side, main = st.columns([1, 3.2], gap="medium")
        with side:
            with st.container(key="laptop_charts"):
                topic_menu()
                chart_list = st.container(key="chart_list")
        with main:
            with st.container(key="chart_main"):
                phone_picker = st.container(key="phone_charts")
                head = st.container(key="chart_head", horizontal=True, vertical_alignment="center")
                heading = head.container(key="heading")
                # "said" is where the chosen filters are written out
                if _on_phone():
                    filter_bar = said = st.container(key="filter_bar", horizontal=True)
                    switch = None  # it goes beside the chart's unit
                    choices = st.container(key="choices")
                else:
                    filter_bar = head.container(key="filter_bar", width="content")
                    switch = head.container(key="view_as", width="content")
                    choices = said = st.container(key="choices")
                body = st.container(key="chart_body")
                buttons = st.container(key="phone_buttons")
                numbers = st.container(key="numbers")
                notes = st.container(key="notes")

    places = dict(heading=heading, filter_bar=filter_bar, choices=choices, switch=switch, said=said)
    page = ChartPage(topic, selected, places, body, notes, _on_phone())
    _active.page = page
    try:
        render()
    finally:
        _active.page = None
    page.finish_filters()

    count = len(page.titles)
    if count and selected >= count:  # a filter left this topic with fewer charts
        st.session_state[key] = count - 1
        st.rerun()

    if page.numbers:
        if page.numbers_for:
            numbers.caption(f"Key numbers for {', '.join(page.numbers_for)}")
        for col, (label, value, delta) in zip(numbers.columns(len(page.numbers)), page.numbers):
            label, detail = wording.split_label(wording.number_label(wording.spelled(label)))
            value = wording.spelled(value)
            (col.container(key="long_" + _plain(label)) if len(str(value)) > 12 else col).metric(label, value)
            # Plain text: most of these are context, not a rise or fall
            context = ", ".join(t for t in (detail, wording.note(delta)) if t)
            if context:
                col.caption(context)

    if count > 1:
        options = list(range(count))
        # A new key for each chart, so the list closes once a chart is picked
        chart_menu = phone_picker.popover(page.titles[selected], key=f"menu|{topic}|{selected}", width="stretch").container(key="chart_options")
        for area, wkey in ((chart_list, f"list|{topic}"), (chart_menu, f"drop|{topic}")):
            st.session_state[wkey] = selected
            area.radio("Choose a chart", options, format_func=lambda i: page.titles[i], key=wkey, on_change=_picked, args=(key, wkey),
                       label_visibility="visible" if area is chart_list else "collapsed")
        before, place, after = buttons.columns(3)
        place.caption(f"{selected + 1} of {count}")
        before.button("‹ Previous", key="previous_chart", disabled=selected == 0,
                      on_click=_go, args=(key, selected - 1), width="stretch")
        after.button("Next ›", key="next_chart", disabled=selected == count - 1, type="primary",
                     on_click=_go, args=(key, selected + 1), width="stretch")
    elif count:
        phone_picker.markdown(f"**{page.titles[0]}**")
