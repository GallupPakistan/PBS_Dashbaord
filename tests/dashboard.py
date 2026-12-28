"""Opens the dashboard without a browser, for the tests."""
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Says how many months, with no chart or table.
ONLY_WORDS = {"Months with zero registrations"}

# Charts that are empty for one choice, as they were in the original dashboard. The 2025 sheet
# holds January to June, and the code compares only regions with all 12 months of the year.
KNOWN_EMPTY = {("Compare all regions: total accidents", "2025")}


def topics():
    """[(category, topic)] as listed in app.py."""
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    start = source.index("CATEGORIES = {")
    found = {}
    exec(source[start:source.index("\n}\n", start) + 3], found)
    return [(category, topic) for category, names in found["CATEGORIES"].items() for topic in names]


def some(count, most):
    """Which choices to try when there are too many: the first, the last and evenly spaced ones between."""
    if count <= most:
        return list(range(count))
    return sorted({round(i * (count - 1) / (most - 1)) for i in range(most)})


class Dashboard:
    """One visitor, looking at one topic."""

    def __init__(self, category, topic, phone=False):
        self.category, self.topic = category, topic
        self.steps = []  # what the visitor did, for the error message
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        self.app.session_state["screen"] = {"narrow": phone}
        self.app.session_state["topic"] = (category, topic)
        self._run("open")

    def _run(self, step, act=None):
        self.steps.append(step)
        (act or self.app).run()
        assert not self.app.exception, (
            f"{self.topic} shows an error: {self.app.exception[0].message}\n"
            f"Steps that lead to it: {', then '.join(self.steps[-6:])}")

    @property
    def charts(self):
        for menu in self.app.radio:
            if menu.key == f"list|{self.topic}":
                return list(menu.options)
        return [self.topic]

    @property
    def title(self):
        return self.charts[self.app.session_state[f"chart|{self.topic}"] if len(self.charts) > 1 else 0]

    @property
    def may_be_empty(self):
        chosen = [str(w.value) for w in self._own(self.app.selectbox).values()]
        return self.title in ONLY_WORDS or any((self.title, choice) in KNOWN_EMPTY for choice in chosen)

    def show(self, number):
        self.app.session_state[f"chart|{self.topic}"] = number
        self._run(f"chart {number + 1} ({self.charts[number]})")

    def go_to(self, category, topic):
        self.category, self.topic = category, topic
        self.app.session_state["topic"] = (category, topic)
        self._run(f"topic {topic}")

    def _own(self, widgets):
        return {w.key: w for w in widgets if (w.key or "").startswith(self.topic + "|")}

    @property
    def filters(self):
        """{name: number of choices} for the filters that hold one choice each."""
        return {key: len(w.options) for key, w in self._own(self.app.selectbox).items()}

    def chosen(self, name):
        """The place of the current choice in the filter's list."""
        return self._own(self.app.selectbox)[name].index

    def choose(self, name, number):
        menu = self._own(self.app.selectbox)[name]
        self._run(f"{menu.label} = {menu.options[number]}", menu.select_index(number))

    @property
    def switches(self):
        """The Count / % switch and the like."""
        return {key: len(w.options) for key, w in self._own(self.app.radio).items()}

    def flip(self, name, number):
        switch = self._own(self.app.radio)[name]
        self._run(f"{switch.label} {switch.options[number]}", switch.set_value(switch.options[number]))

    @property
    def ticks(self):
        return self._own(self.app.checkbox)

    def tick(self, name):
        box = self.ticks[name]
        self._run(f"{'untick' if box.value else 'tick'} {box.label}", box.uncheck() if box.value else box.check())

    # ---- what is on the screen
    def figures(self):
        return [json.loads(c.proto.spec) for c in _walk(self.app.main) if c.type == "plotly_chart"]

    def tables(self):
        return [c.value for c in _walk(self.app.main) if c.type in ("arrow_data_frame", "dataframe")]

    def key_numbers(self):
        return {m.label: m.value for m in self.app.metric}

    def messages(self):
        return [m.value for m in (*self.app.info, *self.app.warning)]


def _walk(block):
    for child in block.children.values():
        if getattr(child, "children", None):
            yield from _walk(child)
        yield child


def values(data):
    """Plotly packs long lists of numbers; this unpacks them."""
    if isinstance(data, dict) and "bdata" in data:
        numbers = np.frombuffer(base64.b64decode(data["bdata"]), dtype=data["dtype"])
        if "shape" in data:
            numbers = numbers.reshape([int(n) for n in str(data["shape"]).split(",")])
        return numbers.tolist()
    return data if isinstance(data, list) else []


def drawn(figure):
    """Does the chart have at least one bar, point, slice or square to draw?"""
    def filled(data):
        return any(filled(v) if isinstance(v, list) else v is not None and v == v for v in data)
    return any(filled(values(trace.get(part))) for trace in figure["data"]
               for part in (("values", "z") if trace["type"] in ("pie", "treemap", "heatmap") else ("x", "y")))
