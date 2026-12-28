"""Every chart in every topic opens without an error and has something in it."""
import re

import pytest

from dashboard import Dashboard, drawn, topics, values


def years_cut_off(figure):
    """"2012-13" is not a date. A chart that takes "2011-12" for December 2011 ends there."""
    return figure["layout"].get("xaxis", {}).get("type") != "category" and any(
        isinstance(x, str) and re.match(r"\d{4}[-–]\d{2}(?!\d|-)", x) for trace in figure["data"] for x in values(trace.get("x")))


@pytest.mark.parametrize("phone", [False, True], ids=["laptop", "phone"])
@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_every_chart_opens(category, topic, phone):
    page = Dashboard(category, topic, phone)
    empty, cut_off = [], []
    for number, title in enumerate(page.charts):
        page.show(number)
        if page.may_be_empty:
            continue
        figures, tables = page.figures(), page.tables()
        if not (figures or tables) or not all(map(drawn, figures)) or any(t.empty for t in tables):
            empty.append(title)
        if any(map(years_cut_off, figures)):
            cut_off.append(title)
    assert not empty, f"{topic}: nothing is drawn in {empty}"
    assert not cut_off, f"{topic}: years are read as dates in {cut_off}"
    missing = [label for label, value in page.key_numbers().items() if str(value).lower() in ("n/a", "nan", "none", "")]
    assert not missing, f"{topic}: no figure for {missing}"
