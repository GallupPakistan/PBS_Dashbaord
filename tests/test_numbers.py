"""The numbers stay as approved, and national totals agree with the provinces.

If a number is meant to change, for example because new data was added, look at what the
failure lists, and if it is right, approve the new numbers:

    python -m pytest tests/test_numbers.py -n auto --approve
"""
import hashlib
import json
import re
from pathlib import Path

import pytest

from dashboard import Dashboard, some, topics, values

APPROVED = Path(__file__).with_name("approved_numbers")  # one file for each topic


def rounded(value):
    if isinstance(value, list):
        return [rounded(v) for v in value]
    if isinstance(value, float):
        # Computers differ in the 16th digit. The tiny push keeps that from turning a number
        # that lies exactly between two roundings up on one computer and down on another.
        return None if value != value else 0 if abs(value) < 1e-9 else float(f"{value * (1 + 1e-10):.8g}")
    return value


def summary(names, numbers):
    """A line that a person can compare, and a code that changes if any single value does."""
    flat = [v for v in numbers if isinstance(v, (int, float)) and v == v]
    code = hashlib.sha256(json.dumps(rounded([names, numbers]), default=str).encode()).hexdigest()[:10]
    return f"{len(numbers)} values, first {rounded(flat[:1])}, last {rounded(flat[-1:])}, total {rounded(float(sum(flat))):.8g}, code {code}"


def on_screen(page):
    """[(what it is, its names, its numbers)] for every line, group of bars, pie and table."""
    found = []
    for figure in page.figures():
        for trace in figure["data"]:
            if trace["type"] in ("pie", "treemap", "heatmap"):
                names, data = trace.get("labels") or trace.get("y"), values(trace.get("values") or trace.get("z"))
                data = [v for row in data for v in (row if isinstance(row, list) else [row])]
            elif trace.get("orientation") == "h":
                names, data = trace.get("y"), values(trace.get("x"))
            else:
                names, data = trace.get("x"), values(trace.get("y"))
            found.append((f"{trace['type']} {trace.get('name') or ''}".strip(), values(names), data))
    for table in page.tables():
        cells = [v for column in table.columns for v in table[column].tolist()]
        found.append((f"table {table.shape[0]} by {table.shape[1]}", [str(c) for c in table.columns], cells))
    return found


def numbers_of(category, topic):
    """What each chart shows when it opens, and one line for each of up to four choices of every filter."""
    page = Dashboard(category, topic)
    found = {"key numbers": {k: str(v) for k, v in page.key_numbers().items()}}
    for number, title in enumerate(page.charts):
        page.show(number)
        found[f"{number + 1}. {title}"] = [f"{what}: {summary(names, data)}" for what, names, data in on_screen(page)]
        for name in list(page.filters):
            opened_with = page.chosen(name)
            for choice in some(page.filters[name], 4):
                if choice != opened_with:
                    page.choose(name, choice)
                    shown = on_screen(page)
                    found[f"{number + 1}. {title}, {page.steps[-1]}"] = summary(
                        [[what, names] for what, names, _ in shown], [v for *_, data in shown for v in data])
            page.choose(name, opened_with)
    return found


@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_numbers_are_as_approved(category, topic, approve):
    file = APPROVED / (re.sub(r"\W+", "-", topic).strip("-").lower() + ".json")
    now = numbers_of(category, topic)
    if approve:
        file.parent.mkdir(exist_ok=True)
        file.write_text(json.dumps(now, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return
    assert file.exists(), f"{topic} is new: check its numbers, then approve them (see the top of this file)"
    approved = json.loads(file.read_text(encoding="utf-8"))
    changed = [f"{part}\n    approved: {approved.get(part)}\n    now:      {now.get(part)}"
               for part in {**approved, **now} if approved.get(part) != now.get(part)]
    assert not changed, f"{topic}: these numbers changed\n" + "\n".join(changed)


@pytest.mark.parametrize("year", [2022, 2024])
def test_national_tb_total_equals_the_provinces(year):
    import loaders
    for quarter, table in loaders.load_tb_by_province(year).items():
        national = table["Province/Region"].str.strip() == "Pakistan"
        assert national.sum() == 1, f"{quarter}: the Pakistan row was not read"
        for column in ("TB Cases B+", "Male", "Female", "Total"):
            assert table.loc[national, column].iloc[0] == table.loc[~national, column].sum(), f"{quarter}, {column}"


@pytest.mark.parametrize("province, printed", [
    ("Punjab", 1132901), ("Sindh", 72532), ("KP", 217340), ("Balochistan", 13843)])
def test_districts_add_up_to_the_province(province, printed):
    import loaders
    assert loaders.load_district_crime(province)["All Reported"].sum() == printed


def test_accidents_in_an_unfinished_year_are_compared():
    """The 2025 sheet ends in June, and the chart that compares the regions was empty."""
    import loaders
    topic = "Traffic accidents, monthly (Islamabad)"
    page = Dashboard("Health", topic)
    page.choose(f"{topic}|tm_year", 3)
    page.show(page.charts.index("Compare all regions: total accidents"))
    sheet = {region: [n for n in table["Total"].tolist() if n > 0]
             for region, table in loaders.load_traffic_monthly(2025).items()}
    assert {what.removeprefix("scatter "): numbers for what, _, numbers in on_screen(page)} == sheet


def test_monthly_crime_adds_up_to_the_yearly_total():
    """The last two crime types of 2024 were left out, so its total was far too low."""
    import loaders
    yearly = loaders.load_crime_annual().set_index("Year")["All Reported"]
    for year, table in loaders.load_month_wise_crime().items():
        assert table["Total"].sum() == yearly[year], year
        assert table.drop(columns=["Crime Type", "Total"]).sum().sum() == yearly[year], f"{year}, by month"
