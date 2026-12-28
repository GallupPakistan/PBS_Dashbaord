import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import warnings

warnings.filterwarnings("ignore")
import loaders as L
import crime_analytics as CA
import tourism_analytics as TA
import heritage_analytics as HR
import health_analytics as HA
import health_extra as HX
import appeals_analytics as AP
import media_analytics as MA
import education_analytics as EA
import chart_helpers as CH
import chart_page

CH.reset_counter()
chart_page.install(CA, TA, HR, HA, HX, AP, MA, EA, CH)

st.set_page_config(page_title="PBS Social Statistics Dashboard", layout="wide")

# Colours and typeface follow galluppakistandigitalanalytics.com: navy, white and
# one amber accent that marks what is selected. Chart styling is not touched here.
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

  .stApp {--navy: #0B1F3A; --ink: #1B2A41; --muted: #526079; --line: #D9DFEA; --wash: #F3F6FA; --amber: #F2A900;}
  #MainMenu, footer {visibility: hidden;}
  .stMainBlockContainer {max-width: 1320px; padding-top: 1rem !important; padding-bottom: 2rem;}
  .stApp h1, .stApp h4, .stApp label p, .stApp button p, [data-testid="stMetric"] *, [data-testid="stSelectbox"] *,
  [data-testid="stAlert"] p, [data-testid="stCaptionContainer"] p, .pbs-header p {
      font-family: 'Plus Jakarta Sans', 'Source Sans', sans-serif;}

  .pbs-header {display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 20px; margin-bottom: 0.6rem;}
  .pbs-header h1 {font-size: 24px !important; font-weight: 800; letter-spacing: -0.01em; color: var(--navy); margin: 0; padding: 0;}
  .pbs-header p {font-size: 14px; margin: 0; color: var(--muted);}

  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color: var(--muted) !important; opacity: 1 !important;}
  h4 {font-size: 21px !important; font-weight: 700 !important; color: var(--navy); padding: 0 !important; margin: 0 !important;}
  [data-testid="stMarkdownContainer"]:has(h4) {margin-bottom: 0 !important;}
  .st-key-chart_main, .st-key-chart_body {gap: 0.7rem;}

  .st-key-numbers [data-testid="stColumn"] [data-testid="stVerticalBlock"] {gap: 0 !important;}
  .st-key-numbers [data-testid="stCaptionContainer"] {padding-left: 15px;}
  /* Key numbers: one quiet row, not a set of cards */
  [data-testid="stMetric"] {border-left: 1px solid var(--line); padding: 0 0 0 14px;}
  [data-testid="stMetricLabel"] p {font-size: 13px; color: var(--muted);}
  [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {white-space: normal !important; overflow: visible !important;}
  [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {font-size: 20px; font-weight: 700; color: var(--navy);
      white-space: normal !important; overflow-wrap: normal !important; word-break: normal !important; line-height: 1.25;}

  /* Small choices, such as Count / % */
  div[data-testid="stRadio"] > div[role="radiogroup"] {gap: 6px; flex-wrap: wrap;}
  div[data-testid="stRadio"] [role="radiogroup"] label {border: 1px solid var(--line); border-radius: 6px; padding: 5px 12px 5px 8px;}
  div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {border-color: var(--navy); background: var(--wash);}
  div[data-testid="stRadio"] [role="radiogroup"] label:has(input:focus-visible) {outline: 3px solid var(--amber); outline-offset: 1px;}

  /* The choices read as tabs and buttons, so the radio circles are not needed */
  div[data-testid="stRadio"] [role="radiogroup"] label > div > div:first-child:not([data-testid]) {display: none;}
  div[data-testid="stRadio"] [role="radiogroup"] label {padding: 6px 14px; cursor: pointer;}
  div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p {font-weight: 600; color: var(--navy);}
  div[data-testid="stRadio"] [role="radiogroup"] label:hover {border-color: var(--muted);}

  /* Categories, then topics */
  .st-key-nav_dataset [role="radiogroup"] label:has(input:checked) {background: var(--navy) !important;}
  .st-key-nav_dataset [role="radiogroup"] label:has(input:checked) p {color: #FFFFFF !important;}
  .st-key-laptop_topics {gap: 0.6rem;}
  .st-key-laptop_topics [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 14px;}
  .st-key-nav_category, .st-key-nav_category [data-testid="stRadio"] {width: 100% !important;}
  .st-key-nav_category [role="radiogroup"] {gap: 26px !important; border-bottom: 1px solid var(--line); width: 100%;}
  .st-key-nav_category [role="radiogroup"] label {border: 0 !important; border-bottom: 3px solid transparent !important; border-radius: 0 !important;
      background: none !important; padding: 6px 0 8px 0 !important;}
  .st-key-nav_category [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 16px; font-weight: 600; color: var(--muted);}
  .st-key-nav_category [role="radiogroup"] label:has(input:checked) {border-bottom-color: var(--amber) !important;}
  .st-key-nav_category [role="radiogroup"] label:has(input:checked) p {color: var(--navy) !important;}

  /* List of charts beside the chart */
  .st-key-laptop_charts, .st-key-laptop_charts [data-testid="stElementContainer"], .st-key-laptop_charts [data-testid="stRadio"] {width: 100% !important;}
  .st-key-laptop_charts [role="radiogroup"] {flex-direction: column; align-items: stretch; gap: 0 !important; width: 100% !important;}
  .st-key-laptop_charts [role="radiogroup"] label {border: 0 !important; border-left: 3px solid var(--line) !important;
      border-radius: 0 !important; background: none !important; padding: 7px 14px !important; width: 100% !important; max-width: none !important; box-sizing: border-box;}
  .st-key-laptop_charts [role="radiogroup"] label:has(input:checked) {border-left-color: var(--amber) !important; background: var(--wash) !important;}
  .st-key-laptop_charts [role="radiogroup"] label:has(input:checked) p {font-weight: 600; color: var(--navy);}

  .st-key-phone_topics, .st-key-phone_charts, .st-key-phone_buttons {display: none;}

  @media (min-width: 768px) and (max-width: 1050px) {
    /* Tablets: three key numbers to a row, so that no figure breaks in two */
    .st-key-numbers [data-testid="stHorizontalBlock"] {flex-flow: row wrap; gap: 14px 10px;}
    .st-key-numbers [data-testid="stColumn"] {min-width: calc(33% - 7px); flex: 0 0 calc(33% - 7px); width: auto;}
  }

  @media (min-width: 768px) {
    /* Keep the key numbers on one line when some labels wrap */
    .st-key-numbers [data-testid="stMetricLabel"] {min-height: 36px; align-items: flex-end;}
  }

  @media (max-width: 767px) {
    .pbs-header, .st-key-laptop_topics, .st-key-laptop_charts {display: none;}
    [data-testid="stColumn"]:has(.st-key-laptop_charts) {display: none;}
    .st-key-phone_topics, .st-key-phone_charts, .st-key-phone_buttons {display: flex;}
    .stMainBlockContainer {padding: 0.5rem 0.75rem 1.5rem 0.75rem !important;}
    .stMainBlockContainer > [data-testid="stVerticalBlock"], .st-key-chart_page {gap: 0.6rem;}
    [data-testid="stLayoutWrapper"]:empty, [data-testid="stElementContainer"]:has(.pbs-header), [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {display: none;}

    /* Easy to read and to tap */
    .stButton button {min-height: 48px;}
    .stButton button p, [data-testid="stSelectbox"] input {font-size: 16px !important; font-weight: 600;}
    [data-testid="stWidgetLabel"] p {font-size: 14px;}
    div[data-testid="stRadio"] [role="radiogroup"] label {min-height: 44px; padding: 10px 18px;}
    h4 {font-size: 19px !important; line-height: 1.3 !important;}
    [data-testid="stCaptionContainer"] p, [data-testid="stAlert"] p {font-size: 15px;}

    /* The chart toolbar would cover the chart's title on a narrow screen */
    [data-testid="stPlotlyChart"] .modebar-container, [data-testid="stPlotlyChart"] .modebar {display: none !important;}

    /* Key numbers go below the chart, two to a row */
    [data-testid="stLayoutWrapper"]:has(> .st-key-numbers) {order: 5; margin-top: 10px;}
    [data-testid="stLayoutWrapper"]:has(> .st-key-notes) {order: 6;}
    .st-key-numbers [data-testid="stHorizontalBlock"], .st-key-phone_buttons [data-testid="stHorizontalBlock"] {
        flex-flow: row wrap; gap: 14px 10px;}
    .st-key-numbers [data-testid="stColumn"], .st-key-phone_buttons [data-testid="stColumn"] {
        min-width: calc(50% - 5px); flex: 1 1 calc(50% - 5px); width: auto;}
    [data-testid="stMetricLabel"] p {font-size: 14px;}
  }
</style>
""", unsafe_allow_html=True)

# On the Gallup site the page carries this title just above the dashboard
if not st.context.is_embedded:
    st.markdown('<div class="pbs-header"><h1>Social Statistics</h1><p>Pakistan Bureau of Statistics</p></div>',
                unsafe_allow_html=True)

CATEGORIES = {
    "Crime": [
        "Crime by type, annual trend",
        "Crime by type & province",
        "Cyber crime",
        "Month-wise crime",
        "District-wise crime",
        "Traffic accidents, yearly",
        "Appeals & petitions (High Courts)",
    ],
    "Tourism & Heritage": [
        "Museum visitors 2015–2025",
        "Heritage site visitors 2015–2025",
        "Museums & heritage, monthly (2022–2025)",
        "Zoo statistics",
        "Tourist arrivals by region",
        "Tourist arrivals by mode",
    ],
    "Health": [
        "Health institutes & beds",
        "Immunization, yearly",
        "Immunization, monthly",
        "HIV/AIDS treatment centres",
        "Traffic accidents, monthly (Islamabad)",
        "Veterinary registrations, monthly",
        "TB by province",
        "Dental doctors (registered, PMDC)",
        "Hospitals, dispensaries & beds by province",
    ],
    "Media & Telecom": [
        "Documentary films",
        "Dramas & plays",
        "TV sets by province",
        "Telecom subscribers, monthly",
    ],
    "Education": [
        "Schools",
        "Colleges",
        "Universities",
    ],
}

PALETTE = CA.PALETTE


import chart_helpers as CH
bar = CH.bar


line = CH.line


def pie(df=None, names=None, values=None, title="", hole=0.45):
    if df is not None:
        fig = px.pie(df, names=names, values=values, title=title, hole=hole, color_discrete_sequence=PALETTE)
    else:
        fig = px.pie(names=names, values=values, title=title, hole=hole, color_discrete_sequence=PALETTE)
    fig.update_traces(textinfo="label+percent", textposition="inside")
    st.plotly_chart(fig, use_container_width=True)


def render_dataset(dataset):
    # ============ CRIME ============
    if dataset == "Crime by type, annual trend":
        CA.render_crime_annual()
    elif dataset == "Crime by type & province":
        CA.render_crime_province()
    elif dataset == "Cyber crime":
        CA.render_cyber_crime()
    elif dataset == "Month-wise crime":
        CA.render_month_wise()
    elif dataset == "District-wise crime":
        CA.render_district()
    elif dataset == "Traffic accidents, yearly":
        CA.render_traffic_yearly()
    elif dataset == "Appeals & petitions (High Courts)":
        AP.render_appeals()

    # ============ TOURISM & HERITAGE ============
    elif dataset == "Museum visitors 2015–2025":
        HR.render_museums()

    elif dataset == "Heritage site visitors 2015–2025":
        HR.render_heritage()

    elif dataset == "Museums & heritage, monthly (2022–2025)":
        HR.render_monthly()

    elif dataset == "Zoo statistics":
        TA.render_zoo_statistics()

    elif dataset == "Tourist arrivals by region":
        TA.render_tourist_region()

    elif dataset == "Tourist arrivals by mode":
        TA.render_tourist_mode()

    # ============ HEALTH ============
    elif dataset == "Health institutes & beds":
        HA.render_health_institutes()

    elif dataset == "Immunization, yearly":
        HA.render_immunization_yearly()

    elif dataset == "Immunization, monthly":
        HA.render_immunization_monthly()

    elif dataset == "HIV/AIDS treatment centres":
        HA.render_hiv()

    elif dataset == "Traffic accidents, monthly (Islamabad)":
        HA.render_traffic_monthly()

    elif dataset == "Veterinary registrations, monthly":
        HA.render_veterinary_monthly()

    elif dataset == "TB by province":
        HA.render_tb()

    elif dataset == "Dental doctors (registered, PMDC)":
        HX.render_dental_doctors()
    elif dataset == "Hospitals, dispensaries & beds by province":
        HA.render_hospitals_by_province()

    # ============ MEDIA & TELECOM ============
    elif dataset == "Documentary films":
        MA.render_documentary_films()

    elif dataset == "Dramas & plays":
        MA.render_dramas_plays()

    elif dataset == "TV sets by province":
        MA.render_tv_sets()

    elif dataset == "Telecom subscribers, monthly":
        MA.render_telecom_monthly()

    # ============ EDUCATION ============
    elif dataset == "Schools":
        EA.render_schools()

    elif dataset == "Colleges":
        EA.render_colleges()

    elif dataset == "Universities":
        EA.render_universities()


TOPICS = [(category, dataset) for category in CATEGORIES for dataset in CATEGORIES[category]]


def topic_label(topic):
    category, dataset = topic
    return dataset if dataset.startswith(category) else f"{category}: {dataset}"


def open_category():
    category = st.session_state["nav_category"]
    st.session_state["topic"] = (category, st.session_state.get(f"last_{category}", CATEGORIES[category][0]))


def open_dataset():
    st.session_state["topic"] = (st.session_state["topic"][0], st.session_state["nav_dataset"])


def open_topic():
    st.session_state["topic"] = st.session_state["nav_topic"]


# The same choice is offered as buttons on wide screens and as a dropdown on
# phones; the styles above show one or the other.
category, dataset = st.session_state.setdefault("topic", TOPICS[0])
st.session_state[f"last_{category}"] = dataset
st.session_state["nav_category"] = category
st.session_state["nav_dataset"] = dataset
st.session_state["nav_topic"] = (category, dataset)

with st.container(key="laptop_topics"):
    st.radio("Category", list(CATEGORIES), horizontal=True, key="nav_category", label_visibility="collapsed", on_change=open_category)
    st.radio("Topic", CATEGORIES[category], horizontal=True, key="nav_dataset", label_visibility="collapsed",
             on_change=open_dataset)
with st.container(key="phone_topics"):
    st.selectbox("Topic", TOPICS, format_func=topic_label, key="nav_topic", on_change=open_topic)

chart_page.show(dataset, lambda: render_dataset(dataset))

st.divider()
st.caption("Source: Pakistan Bureau of Statistics (pbs.gov.pk/social-statistics-2), compiled from 31 published Excel files. "
           "Some files cover a single year or use different formats; notes appear with the topics they affect.")

# On the Gallup site, tell the page how tall the dashboard is, so the page can
# show all of it and only the page scrolls. Nothing else is sent.
if st.context.is_embedded:
    st.iframe("""
<script>
  const page = window.parent.document;
  let last = 0;
  function report() {
    const content = page.querySelector('[data-testid="stMainBlockContainer"]');
    if (!content) return;
    const height = Math.ceil(content.getBoundingClientRect().height) + 4;
    if (Math.abs(height - last) < 2) return;
    last = height;
    window.top.postMessage({type: "gallup-dashboard-height", height}, "https://galluppakistandigitalanalytics.com");
  }
  // On a timer, because watching for size changes from this frame missed later ones
  setInterval(report, 250);
  report();
</script>""", height=1)
