"""Plain wording for everything the visitor reads.

The analytics modules keep their own titles and labels; ChartPage passes them
through here on the way to the screen. Only words change, never values.
"""
import re

import numpy as np
import pandas as pd

TITLES = {
    "Composition over time — % of total (stacked area)": "Share of each crime type over time",
    "Individual crime type trends (select to compare)": "Compare crime types over time",
    "Growth since 2000 (indexed, base=100)": "Growth since 2000 (2000 = 100)",
    "Total growth by type (first vs latest year)": "Growth by type, first to latest year",
    "Ranking — average annual share by type": "Average yearly share by type",
    "Full data table with computed YoY %": "Full data table",
    "Full data table — this level": "Full data table",
    "Offence mix — treemap (province → offence)": "Offences within each province",
    "Smaller regions comparison (Islamabad / GB / AJK / Railways)": "Islamabad, GB, AJK and Railways compared",
    "Composition (100% stacked) by province": "Share of each offence by province",
    "Gender composition (100% stacked)": "Share of men, women and transgender people",
    "Gender breakdown by type (stacked)": "Men, women and transgender people by type",
    "Treemap of all complaint categories": "All complaint types by size",
    "Top 5 categories — cumulative % of total": "How much the top 5 types add up to",
    "Male-to-Female ratio by type": "Men for every woman, by type",
    "Transgender complaints — where they occur": "Complaints by transgender people",
    "Total crimes by month (seasonality)": "Total crimes by month",
    "Seasonal index (month value vs monthly average)": "Each month compared with the average month",
    "Seasonal index (month vs monthly average)": "Each month compared with the average month",
    "Volatility — which crime types swing most month to month": "Crime types that change most from month to month",
    "Month-to-month volatility by vaccine": "Vaccines that change most from month to month",
    "Accidents vs Vehicles involved (correlation)": "Accidents and vehicles involved",
    "3-year moving average — total accidents": "Total accidents, 3-year average",
    "3-year moving average": "Films produced, 3-year average",
    "3-year moving average (TV produced)": "TV dramas produced, 3-year average",
    "Fatality rate trend (Killed / Total accidents)": "People killed per 100 accidents",
    "Injured-per-accident ratio (with trend line)": "People injured per accident",
    "Injured-per-accident ratio": "People injured per accident",
    "Doctor-to-institution ratio over time": "Doctors per health institution",
    "Student:Teacher ratio over time": "Students per teacher",
    "Beds per hospital (efficiency indicator)": "Beds per hospital",
    "Dose completion drop-off (dose I → III)": "First and third doses compared",
    "Polio dose series (0+1, II, III)": "Polio doses (0+1, II, III)",
    "BCG vs Measles growth (indexed, base=100)": "BCG and measles growth (first year = 100)",
    "Enrolment vs Teachers growth (indexed, base=100)": "Enrolment and teacher growth (first year = 100)",
    "Min vs Max month (top vaccine)": "Highest and lowest month (top vaccine)",
    "Top vaccine — seasonal pattern": "Top vaccine through the year",
    "Case Detection Rate (CDR) by province": "TB case detection rate by province",
    "CNR (Case Notification Rate) by province": "TB case notification rate by province",
    "TB Cases B+ vs Total (all types)": "B+ cases and all TB cases",
    "Total vs On ART (top 10)": "Patients and those on treatment (top 10)",
    "ART coverage — top 10 centres": "Share of patients on treatment (top 10)",
    "Visitors per year, 2015–2024 (as published vs like-for-like)": "Visitors per year, 2015–2024",
    "Backlog (produced − telecasted)": "Dramas produced but not broadcast",
    "Films not released (produced − released)": "Films produced but not released",
    "TV dramas: produced vs telecasted (with trend lines)": "TV dramas produced and broadcast",
    "Radio: produced vs broadcasted (2008-2012 only)": "Radio dramas produced and broadcast (2008–2012)",
    "Telecast rate over time (%)": "Share of TV dramas broadcast (%)",
    "Pre vs post-2013 average (TV produced)": "TV dramas produced before and after 2013",
    "Composition over time — % share by province (stacked area)": "Share of each province over time",
    "Composition over time — % share by operator (stacked area)": "Share of each operator over time",
    "Stacked composition over time": "Arrivals by region over time, added together",
    "Full monthly data table": "Full data table",
    "Full monthly data": "Full data table",
    # titles inside charts
    "Std. deviation across months (top 8)": "Variation between months (top 8)",
    "% on ART — top 10 centres": "Patients on treatment (ART), %",
}

# Key numbers that only repeat a filter or count rows.
FILLER_NUMBERS = {
    "Provinces/regions covered", "Offence types tracked", "Categories tracked", "Vaccines/doses tracked",
    "Age group", "Category", "Provinces/regions", "Sites tracked", "Regions tracked", "Years tracked",
    "Operators tracked", "Year",
}

NUMBER_LABELS = {
    "ART coverage": "Share on treatment",
    "On ART": "On treatment (ART)",
    "Avg treatment success": "Average treatment success",
    "Avg fatality rate": "Average fatality rate",
    "TV telecasted": "TV dramas broadcast",
    "Telecast rate": "Share broadcast",
    "YoY-equivalent growth (Jan→Dec)": "Growth, January to December",
    "Top vaccine/dose": "Top vaccine",
}

NOTES = {
    "⚠ Fewer": "Fewer",
    "in this dataset — district breakdown not applicable": "in this data, so there is no district breakdown",
    "for this year — genuinely little to no registration activity, not a data gap":
        "for this year. There was little or no registration, so this is not missing data",
    "2020 → 2021": "2020 and 2021",
    "to 2019 — treat": "to 2019, so treat",
    "like-for-like basis** — the same": "like-for-like basis**: the same",
    "not a visitor reason — so": "not a visitor reason, so",
    "avoid clutter — hover for": "avoid clutter. Tap or hover for",
    "kept as published — worth": "kept as published, worth",
    "in this file — Punjab": "in this file. The Punjab",
    "Data notes — how": "Data notes: how",
}

# Misspelled words in the Excel sheets. They are corrected only on the way to the screen,
# because the code finds rows and columns by the words in the sheet.
SPELLING = {
    # months
    "Feburary": "February", "Septempber": "September", "Apri": "April",
    # crime
    "Dacocity": "Dacoity", "Kidnapping /Abduction": "Kidnapping/Abduction",
    "IrrelevantComplaint": "Irrelevant Complaint", "Harasment": "Harassment", "Blackmalling": "Blackmailing",
    "Un-authorized": "Unauthorized", "Juidiciary": "Judiciary", "Stakling": "Stalking", "Prgram": "Program",
    "ffequuesncies": "frequencies",
    # districts, towns and sites
    "Muree": "Murree", "Bhakar": "Bhakkar", "Bahawanagar": "Bahawalnagar", "Charsada": "Charsadda",
    "Bunir": "Buner", "Orkzai": "Orakzai", "Hernai": "Harnai", "THARPARKR": "THARPARKAR",
    "Jirgha": "Jirga", "Shehbaz Garhi": "Shahbaz Garhi",
    # hospitals
    "Abbotabad": "Abbottabad", "Bahaodin": "Bahauddin", "Bedd": "Bed", "Kjushab": "Khushab",
    "Jahurabad": "Jauharabad", "Sawabi": "Swabi", "Sawat": "Swat", "Sayd": "Syed", "Raheem Yar": "Rahim Yar",
    "People Medical College": "Peoples Medical College", "Bahawalpur.Victoria.Hospital": "Bahawalpur Victoria Hospital",
    # vaccines
    "Penta-valent": "Pentavalent", "Pentav-alent": "Pentavalent",
    # education
    "Atrs": "Arts", "Arts& Science": "Arts & Science", "Arts Science Colleges": "Arts & Science Colleges",
    "private Universities": "Private Universities", "Univeersity": "University", "SecondarySchool": "Secondary School",
}
_MISSPELLED = re.compile(r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, SPELLING)) + r")(?![A-Za-z])")

# Names from the code that can end up on a chart.
CODE_NAMES = {"_x", "_y", "x", "y", "value", "variable", "index", "v", "Value"}


def spelled(text):
    """The text with the sheets' misspelled words corrected."""
    if not isinstance(text, str):
        return text
    text = _MISSPELLED.sub(lambda m: SPELLING[m[0]], text)
    return re.sub(r"\bAnti ?- (?=[A-Z])", "Anti-", text)


def table(data):
    """A copy of a table with the spelling corrected in its headings and cells."""
    data = data.rename(columns=spelled, index=spelled)
    for i, kind in enumerate(data.dtypes):
        if not pd.api.types.is_numeric_dtype(kind):
            data.isetitem(i, data.iloc[:, i].map(spelled))
    return data


def _spelled_names(names):
    """The same for a list, or a list of lists, of names. None when it holds only numbers."""
    names = np.asarray(names)
    if names.dtype.kind not in "OUS" or not any(isinstance(v, str) for v in names.flat):
        return None
    return np.array([spelled(v) for v in names.flat], dtype=object).reshape(names.shape)


def _spell_chart(fig):
    """Correct the names on a chart: along its axes, on its parts, in its legend and when pointed at."""
    parts = [(trace, ("x", "y", "labels", "text", "customdata", "name", "hovertemplate")) for trace in fig.data]
    parts += [(a, ("categoryarray", "ticktext", "tickvals")) for a in (*fig.select_xaxes(), *fig.select_yaxes())]
    parts += [(note, ("text",)) for note in fig.layout.annotations]
    parts += [(fig.layout.title, ("text",))]
    for part, names in parts:
        for name in names:
            value = getattr(part, name, None)
            if isinstance(value, str):
                part[name] = spelled(value)
            elif value is not None:
                corrected = _spelled_names(value)
                if corrected is not None:
                    part[name] = corrected


def title(text):
    if not text:
        return text
    text = re.sub(r"\s+", " ", text.replace("<br>", " ")).strip()
    if text in TITLES:
        return TITLES[text]
    text = re.sub(r" \((with trend lines?|ranked|grouped|stacked|pie|national, with trend line)\)", "", text)
    text = re.sub(r"\((pie, |100% stacked)", lambda m: "(" if "pie" in m[1] else "(share", text)
    text = re.sub(r"^(Month-by-month h|H)eatmap( —)? ?", "", text)
    text = text.replace("(visitors)", "Visitors by month and year") if text == "(visitors)" else text
    m = re.match(r"^(?:Year-over-year (?:% )?(?:change|growth)|YoY change)(?: \(%\))?(.*?)(?: \(%\))?$", text)
    if m:
        rest = re.sub(r"^ (?:— )", " in ", m[1])
        text = f"Yearly change{rest} (%)"
    text = text.replace("Month-over-month % change", "Monthly change (%)").replace("YoY change", "yearly change")
    text = text.replace("(Year-over-year %)", "(yearly %)").replace("Seasonal index — ", "Each month against the average: ")
    text = text.replace(" × ", " by ").replace(" → ", " to ").replace(" — ", ": ").replace("Std. deviation", "Variation")
    return text[:1].upper() + text[1:]


def number_label(text):
    for old, new in NUMBER_LABELS.items():
        if text == old or text.startswith(old + " ("):
            return new + text[len(old):]
    m = re.match(r"^(\d{4}–\d{4}) CAGR$", text)
    if m:
        return f"Average growth per year, {m[1]}"
    return re.sub(r"^YoY change(?: \((?:latest)\))?", "Change on previous year", text)


def split_label(label):
    """Take the detail out of a key number's name, to be written under the figure:
    "Enrolment (2023–24)" is Enrolment, 2023–24."""
    m = re.match(r"^(.+?) \((.{4,})\)$|^(.+), (\d{4}–\d{4})$", label)
    return (m[1] or m[3], m[2] or m[4]) if m else (label, "")


def note(text):
    if not isinstance(text, str):
        return text
    text = spelled(text)
    for old, new in NOTES.items():
        text = text.replace(old, new)
    return text.replace(" → ", " to ")


def axis(text):
    if text in CODE_NAMES:
        return ""
    return text.replace("YoY %", "Yearly change (%)").replace(" → ", " to ").replace(" — ", ": ") if text else text


def chart(fig):
    """Replace the words on a chart; its data is not touched."""
    _spell_chart(fig)
    if fig.layout.title.text:
        fig.update_layout(title_text=title(fig.layout.title.text))
    fig.for_each_xaxis(lambda a: a.update(title_text=axis(a.title.text)) if a.title.text else None)
    fig.for_each_yaxis(lambda a: a.update(title_text=axis(a.title.text)) if a.title.text else None)
    if fig.layout.legend.title.text in CODE_NAMES:
        fig.update_layout(legend_title_text="")
    if fig.layout.coloraxis.colorbar.title.text:
        fig.update_layout(coloraxis_colorbar_title_text=axis(fig.layout.coloraxis.colorbar.title.text))
    trends = [t for t in fig.data if (t.name or "").endswith(" trend")]
    if len(trends) == 1:
        trends[0].name = "Trend"
    for trace in fig.data:
        if trace.name == "3-yr MA":
            trace.name = "3-yr avg"
        if getattr(trace, "hovertemplate", None):
            tip = re.sub(r"(^|<br>|<extra>)(?:_x|_y|x|y|value|variable|index|v|label)=", r"\1", trace.hovertemplate)
            trace.hovertemplate = tip.replace("YoY %", "Yearly change (%)")


# The sheet heads five columns with one merged name and puts TT1 to TT5 underneath,
# which the loader reads as "Pregnant Women", "Pregnant Women-1" and so on.
DOSES = {f"{who}{f'-{n - 1}' if n > 1 else ''}": f"{said}, TT{n}"
         for who, said in (("Pregnant Women", "Pregnant women"), ("Childbearing age women", "Women of childbearing age"))
         for n in range(1, 6)}


class DoseNames:
    """The loaders, with the tetanus (TT) doses named as in the Excel sheet."""

    def __init__(self, loaders):
        self._loaders = loaders

    def __getattr__(self, name):
        return getattr(self._loaders, name)

    def load_immunization_monthly(self, *args):
        return self._loaders.load_immunization_monthly(*args).rename(columns=DOSES)
