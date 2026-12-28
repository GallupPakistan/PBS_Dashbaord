"""No choice of filter, in any order, leads to an error or to an unexplained empty page."""
import random

import pytest

from dashboard import Dashboard, drawn, some, topics

RANDOM_STEPS = 30


def check_shown(page):
    shown = page.tables() or any(map(drawn, page.figures())) or page.messages() or page.may_be_empty
    assert shown, f"{page.topic}: the page is empty after {', then '.join(page.steps[-6:])}"


@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_every_filter_choice(category, topic):
    """All choices of each filter where it first appears, and a few of them on every other chart."""
    page = Dashboard(category, topic)
    tried = set()
    for number in range(len(page.charts)):
        page.show(number)
        for name in list(page.filters):
            for choice in some(page.filters[name], 4 if name in tried else 60):
                if name in page.filters:
                    page.choose(name, choice)
                    check_shown(page)
            tried.add(name)
        for name in list(page.switches):
            for choice in reversed(range(page.switches[name])):
                page.flip(name, choice)
                check_shown(page)


@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_changing_things_in_any_order(category, topic):
    """Charts, filters and tick boxes in a random order, and visits to another topic and back
    with the filters still set. The order is the same in every run, so a failure can be repeated."""
    dice = random.Random(topic)
    page = Dashboard(category, topic, phone=dice.random() < 0.5)
    for _ in range(RANDOM_STEPS):
        filters, ticks = list(page.filters), list(page.ticks)
        does = dice.choice(["chart", "chart", "away"] + ["filter"] * 4 * bool(filters) + ["tick"] * 2 * bool(ticks))
        if does == "chart":
            page.show(dice.randrange(len(page.charts)))
        elif does == "filter":
            name = dice.choice(filters)
            page.choose(name, dice.randrange(page.filters[name]))
        elif does == "tick":
            page.tick(dice.choice(ticks))
        else:
            page.go_to(*dice.choice(topics()))
            page.go_to(category, topic)
        check_shown(page)


def test_year_changed_while_the_quarter_filter_is_hidden():
    """28 December 2026: the chart that compares quarters has no Quarter filter, but the page
    remembered a quarter of 2022 after the year was changed to 2024, and showed an error."""
    page = Dashboard("Health", "TB by province")
    page.show(page.charts.index("Trend across quarters: national total"))
    for year in (1, 0, 1):
        page.choose("TB by province|tb_year", year)


def test_age_group_changed_after_vaccines_were_picked():
    """28 December 2026: each age group has its own vaccines, and changing it left none ticked."""
    page = Dashboard("Health", "Immunization, monthly")
    for group in (2, 1, 0):
        page.choose("Immunization, monthly|im_topic", group)
        assert any(box.value for box in page.ticks.values()), "no vaccine is ticked, so the chart is empty"
        assert all(map(drawn, page.figures()))
