"""Every chart in every topic opens without an error and has something in it."""
import pytest

from dashboard import Dashboard, drawn, topics


@pytest.mark.parametrize("phone", [False, True], ids=["laptop", "phone"])
@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_every_chart_opens(category, topic, phone):
    page = Dashboard(category, topic, phone)
    empty = []
    for number, title in enumerate(page.charts):
        page.show(number)
        if page.may_be_empty:
            continue
        figures, tables = page.figures(), page.tables()
        if not (figures or tables) or not all(map(drawn, figures)) or any(t.empty for t in tables):
            empty.append(title)
    assert not empty, f"{topic}: nothing is drawn in {empty}"
    missing = [label for label, value in page.key_numbers().items() if str(value).lower() in ("n/a", "nan", "none", "")]
    assert not missing, f"{topic}: no figure for {missing}"
