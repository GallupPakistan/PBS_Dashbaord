import importlib
import os
import sys
import threading

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import warnings
import xlrd  # noqa: F401  Loaded here once, because pandas fails if two first visitors make it load at the same moment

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


@st.cache_resource(show_spinner=False)
def loading_lock():
    return threading.Lock()  # shared by all visitors


def load_layout():
    """When this repository is updated, the server that is already running re-reads
    app.py but keeps the other files as they were. The layout files change together
    with app.py, so load them again whenever one of them is newer than its copy in memory."""
    names = ("wording", "chart_colours", "chart_page")
    files = {name: os.stat(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")).st_mtime_ns for name in names}
    with loading_lock():
        if any(name in sys.modules and getattr(sys.modules[name], "file_time", None) != files[name] for name in names):
            for name in names:
                sys.modules.pop(name, None)
        for name in names:
            importlib.import_module(name).file_time = files[name]
        return sys.modules["chart_page"]


chart_page = load_layout()

CH.reset_counter()
chart_page.install(CA, TA, HR, HA, HX, AP, MA, EA, CH)
HA.L = chart_page.wording.DoseNames(L)

st.set_page_config(page_title="PBS Social Statistics Dashboard", layout="wide")

# Colours and typeface follow galluppakistandigitalanalytics.com: navy, white and
# one amber accent that marks what is selected. Chart styling is not touched here.
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

  :root {--navy: #0B1F3A; --ink: #1B2A41; --muted: #526079; --line: #D9DFEA; --wash: #F3F6FA; --amber: #F2A900;}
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
  .st-key-topics {gap: 0.6rem;}
  .st-key-topics [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 14px;}
  .st-key-nav_category, .st-key-nav_category [data-testid="stRadio"] {width: 100% !important;}
  .st-key-nav_category [role="radiogroup"] {gap: 26px !important; border-bottom: 1px solid var(--line); width: 100%;}
  .st-key-nav_category [role="radiogroup"] label {border: 0 !important; border-bottom: 3px solid transparent !important; border-radius: 0 !important;
      background: none !important; padding: 6px 0 8px 0 !important;}
  .st-key-nav_category [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 16px; font-weight: 600; color: var(--muted);}
  .st-key-nav_category [role="radiogroup"] label:has(input:checked) {border-bottom-color: var(--amber) !important;}
  .st-key-nav_category [role="radiogroup"] label:has(input:checked) p {color: var(--navy) !important;}

  /* List of charts beside the chart */
  .st-key-laptop_charts {transition: transform 0.12s ease-out; gap: 18px;}
  @media (prefers-reduced-motion: reduce) {.st-key-laptop_charts {transition: none;}}
  .st-key-chart_list, .st-key-chart_list [data-testid="stElementContainer"], .st-key-chart_list [data-testid="stRadio"] {width: 100% !important;}
  .st-key-chart_list [role="radiogroup"] {flex-direction: column; align-items: stretch; gap: 2px !important; width: 100% !important;}
  .st-key-chart_list [data-testid="stRadio"] [role="radiogroup"] label {border: 0 !important; border-left: 3px solid transparent !important;
      border-radius: 0 !important; background: none !important; padding: 8px 12px !important; width: 100% !important; max-width: none !important; box-sizing: border-box;}
  .st-key-chart_list [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 14px; line-height: 1.4; color: var(--muted);}
  .st-key-chart_list [role="radiogroup"] label:hover p {color: var(--navy);}
  .st-key-chart_list [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {border-left-color: var(--amber) !important;}
  .st-key-chart_list [role="radiogroup"] label:has(input:checked) p {font-weight: 600; color: var(--navy);}

  /* Topic and chart choosers: a labelled box with an arrow, like the other dropdowns */
  .st-key-topic_menu [data-testid="stPopover"], .st-key-topic_menu [data-testid="stPopover"] > div,
  .st-key-phone_charts [data-testid="stPopover"], .st-key-phone_charts [data-testid="stPopover"] > div {width: 100%;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button {position: relative; width: 100%; min-height: 56px; height: auto; padding: 24px 44px 8px 12px !important; overflow: hidden;
      background: #fff !important; border: 1px solid #A9B4C8 !important; border-radius: 8px !important; box-shadow: none !important; justify-content: flex-start; text-align: left;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button::before {position: absolute; left: 12px; top: 7px; font-size: 12px; line-height: 16px; font-weight: 500; color: var(--muted);}
  .st-key-topic_menu button::before {content: "Topic";}
  .st-key-phone_charts button::before {content: "Choose a chart";}
  :is(.st-key-topic_menu, .st-key-phone_charts) button div {justify-content: flex-start; text-align: left; margin-left: 0;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button > div {width: 100%;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button [data-testid="stMarkdownContainer"] {flex: 1 1 auto; width: auto;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button p {font-size: 15px !important; line-height: 1.3 !important; font-weight: 600 !important; color: var(--navy); white-space: normal !important; text-align: left;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button [data-testid="stIconMaterial"] {position: absolute; right: 9px; top: 50%; margin-top: -12px; z-index: 1; color: var(--navy); font-size: 24px;}
  :is(.st-key-topic_menu, .st-key-phone_charts) button:is(:hover, [aria-expanded="true"]) {border-color: var(--navy) !important;}
  :is(.st-key-topic_menu, .st-key-phone_charts, .st-key-filter_bar) button:focus-visible {outline: 3px solid var(--amber) !important; outline-offset: 1px;}

  /* The lists those boxes open */
  :is(.st-key-topic_options, .st-key-chart_options) [data-testid="stRadio"], :is(.st-key-topic_options, .st-key-chart_options) [data-testid="stElementContainer"] {width: 100% !important;}
  :is(.st-key-topic_options, .st-key-chart_options) [role="radiogroup"] {flex-direction: column; align-items: stretch; gap: 0 !important; width: 100% !important;}
  :is(.st-key-topic_options, .st-key-chart_options) [data-testid="stRadio"] [role="radiogroup"] label {border: 0 !important; border-left: 3px solid transparent !important;
      border-radius: 0 !important; min-height: 44px; padding: 10px 14px !important; align-items: center; max-width: none !important; width: 100% !important;}
  :is(.st-key-topic_options, .st-key-chart_options) [role="radiogroup"] label p {font-size: 15px;}
  :is(.st-key-topic_options, .st-key-chart_options) [data-testid="stRadio"] [role="radiogroup"] label:is(:hover, :has(input:checked)) {background: var(--wash) !important;}
  :is(.st-key-topic_options, .st-key-chart_options) [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {border-left-color: var(--amber) !important;}
  [data-testid="stPopoverBody"]:has(.st-key-topic_options) {padding: 6px 0 !important; width: 340px !important; border-radius: 10px !important;}

  /* Filters: a box for each, with its name above what is chosen, like the topic box */
  .st-key-filter_bar {gap: 10px; flex-flow: row wrap; align-items: stretch;}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] {position: relative;}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] label {position: absolute; left: 13px; top: 6px; z-index: 1; min-height: 0; margin: 0; pointer-events: none;}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] label p, .st-key-filter_bar [data-testid="stPopover"] button em {font-size: 12px !important; line-height: 16px; font-weight: 500; font-style: normal; color: var(--muted);}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] [role="group"] {height: 52px; background: #fff; border: 1px solid #A9B4C8; border-radius: 8px; cursor: pointer;}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] [role="group"]:hover, :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] [role="group"]:has([aria-expanded="true"]) {border-color: var(--navy);}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] input {height: 100%; padding: 20px 0 4px 12px; font-size: 15px !important; font-weight: 600; color: var(--navy); cursor: pointer; text-overflow: ellipsis; box-sizing: border-box;}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] button {color: var(--navy);}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stSelectbox"] [role="group"]:has(input:focus-visible) {outline: 3px solid var(--amber); outline-offset: 1px;}
  .st-key-filter_bar [data-testid="stPopover"] button {position: relative; width: 100%; height: 52px; padding: 5px 36px 5px 12px !important; background: #fff; border: 1px solid #A9B4C8 !important; border-radius: 8px !important; justify-content: flex-start; text-align: left;}
  .st-key-filter_bar [data-testid="stPopover"] button:is(:hover, [aria-expanded="true"]) {border-color: var(--navy) !important;}
  .st-key-filter_bar [data-testid="stPopover"] button div {justify-content: flex-start; text-align: left; margin-left: 0;}
  .st-key-filter_bar [data-testid="stPopover"] button :is(em, strong) {display: block; white-space: nowrap;}
  .st-key-filter_bar [data-testid="stPopover"] button strong {font-size: 15px; line-height: 21px; font-weight: 600; color: var(--navy);}
  .st-key-filter_bar [data-testid="stPopover"] button [data-testid="stIconMaterial"] {position: absolute; right: 9px; top: 50%; margin-top: -10px; color: var(--navy);}
  :is(.st-key-filter_bar, .st-key-filter_sheet) [data-testid="stCheckbox"] p {font-size: 14px;}

  /* The list of names to tick */
  [data-testid="stPopoverBody"]:has(.st-key-tick_list) {padding: 12px !important; width: 300px; border-radius: 10px !important;}
  .st-key-tick_list {gap: 8px;}
  .st-key-tick_buttons button {min-height: 32px; padding: 0 10px; border: 0; background: none;}
  .st-key-tick_buttons button p {font-size: 14px !important; font-weight: 600; color: #1D4F91; text-decoration: underline; text-underline-offset: 3px;}
  .st-key-tick_names {gap: 0; max-height: 290px; overflow-y: auto; flex-wrap: nowrap;}
  .st-key-tick_names > * {flex: none;}
  .st-key-tick_names [data-testid="stCheckbox"], .st-key-tick_names [data-testid="stElementContainer"] {width: 100% !important;}
  .st-key-tick_names label {width: 100%; min-height: 38px; padding: 0 10px; align-items: center; border-radius: 6px;}
  .st-key-tick_names label:hover {background: var(--wash);}
  .st-key-tick_names label p {font-size: 15px;}
  .st-key-tick_list [data-testid="stBaseButton-primary"], .st-key-tick_list [data-testid="stBaseButton-primary"]:is(:hover, :focus, :active) {background: var(--navy); border-color: var(--navy);}

  /* Notes: quiet text under the key numbers, not a coloured block */
  .st-key-notes {margin-top: 10px; gap: 0.5rem;}
  .st-key-notes [data-testid="stAlert"], .st-key-notes [data-testid="stAlertContainer"] {background: none !important; padding: 0 !important; border: 0; min-height: 0;}
  .st-key-notes [data-testid="stAlert"] :is(p, li, strong, em) {color: var(--muted) !important; font-size: 13px; line-height: 1.6;}

  .st-key-phone_charts, .st-key-phone_buttons {display: none;}

  @media (min-width: 768px) and (max-width: 1050px) {
    /* Tablets: three key numbers to a row, so that no figure breaks in two */
    .st-key-numbers [data-testid="stHorizontalBlock"] {flex-flow: row wrap; gap: 14px 10px;}
    .st-key-numbers [data-testid="stColumn"] {min-width: calc(33% - 7px); flex: 0 0 calc(33% - 7px); width: auto;}
  }

  @media (min-width: 768px) {
    /* The topics are in the box above the list of charts */
    .st-key-topics > [data-testid="stLayoutWrapper"]:has(.st-key-nav_dataset) {display: none;}
    .st-key-chart_page {margin-top: 14px;}
    .st-key-chart_page > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {gap: 44px;}
    .st-key-chart_main {gap: 0.6rem;}
    .st-key-chart_main [data-testid="stLayoutWrapper"]:not(:has([data-testid="stElementContainer"], [data-testid="stPopover"])) {display: none;}

    /* One line above the chart: its heading, the Filters button and Count / % */
    .st-key-chart_head {gap: 10px; flex-wrap: nowrap; min-height: 40px;}
    .st-key-chart_head h4 {font-size: 24px !important; letter-spacing: -0.01em;}
    .st-key-chart_head > [data-testid="stLayoutWrapper"]:has(.st-key-heading) {flex: 1 1 auto; min-width: 0;}
    .st-key-chart_head > [data-testid="stLayoutWrapper"]:not(:has(.st-key-heading)) {flex: none; width: auto;}
    .st-key-choices [data-testid="stCaptionContainer"] {margin: -4px 0 0 !important;}
    .st-key-choices [data-testid="stCaptionContainer"] p {font-size: 14px; margin: 0;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] {gap: 0 !important; background: var(--wash); border-radius: 8px; padding: 3px; flex-wrap: nowrap;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] label {border: 0 !important; padding: 5px 12px; border-radius: 6px; background: none;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {background: #fff !important; box-shadow: 0 1px 3px rgba(11, 31, 58, 0.2);}
    .st-key-view_as [role="radiogroup"] label p {font-size: 14px; white-space: nowrap;}

    /* Key numbers, below the chart */
    .st-key-numbers {border-top: 1px solid var(--line); padding-top: 22px; margin-top: 14px;}
    .st-key-numbers [data-testid="stMetric"] {border: 0; padding: 0;}
    .st-key-numbers [data-testid="stCaptionContainer"] {padding: 0; margin: 0 !important;}
    .st-key-numbers [data-testid="stCaptionContainer"] p {font-size: 13px; line-height: 1.35; margin: 0;}
    .st-key-numbers [data-testid="stMetricLabel"] p {line-height: 1.35;}
    .st-key-numbers [class*="st-key-long_"] [data-testid="stMetricValue"] * {font-size: 16px; line-height: 1.55;}
  }

  @media (min-width: 1051px) {
    /* Each key number is as wide as its name needs, so that no name breaks in two */
    .st-key-numbers [data-testid="stHorizontalBlock"] {gap: 18px; flex-wrap: nowrap;}
    .st-key-numbers [data-testid="stColumn"] {flex: 1 1 auto; width: auto; min-width: min-content;}
    .st-key-numbers [data-testid="stMetricLabel"], .st-key-numbers [data-testid="stMetricLabel"] * {white-space: nowrap !important;}
  }
  @media (min-width: 1051px) and (max-width: 1240px) {
    .st-key-numbers [data-testid="stMetricLabel"] p {font-size: 12px;}
  }

  @media (max-width: 767px) {
    .pbs-header, .st-key-laptop_charts, .st-key-chart_head {display: none;}
    [data-testid="stColumn"]:has(.st-key-laptop_charts), [data-testid="stElementContainer"]:has(h4) {display: none;}
    .st-key-phone_charts, .st-key-phone_buttons {display: flex;}
    .stMainBlockContainer {padding: 0.25rem 0.75rem 1.5rem 0.75rem !important;}
    .stMainBlockContainer > [data-testid="stVerticalBlock"], .st-key-chart_page, .st-key-chart_main, .st-key-chart_body {gap: 0.5rem;}
    [data-testid="stLayoutWrapper"]:empty, [data-testid="stElementContainer"]:has(.pbs-header), [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {display: none;}

    /* Categories and topics: two rows that swipe sideways */
    .st-key-topics {position: relative; z-index: 50; background: #fff;}
    .st-key-topics.stuck {padding: 6px 0 8px; margin-bottom: -14px !important; box-shadow: 0 6px 12px -8px rgba(11, 31, 58, 0.35);}
    .st-key-topics {overflow: clip; gap: 0.5rem; margin: 0 -0.75rem; width: calc(100% + 1.5rem) !important; max-width: none !important;}
    .st-key-topics [data-testid="stElementContainer"], .st-key-topics [data-testid="stRadio"] {width: 100% !important; min-width: 0;}
    .st-key-topics [data-testid="stRadio"] [role="radiogroup"] {position: relative; flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none;
        padding: 0 0.75rem; box-sizing: border-box; width: 100%; scroll-padding: 0 40px;}
    .st-key-topics [role="radiogroup"]::-webkit-scrollbar {display: none;}
    .st-key-topics [role="radiogroup"] label {flex: none; min-height: 40px; align-items: center;}
    .st-key-topics [role="radiogroup"] label p {white-space: nowrap;}
    .st-key-topics [data-testid="stRadio"] [role="radiogroup"] label:has(input:focus-visible) {outline-offset: -3px;}
    .st-key-nav_category [role="radiogroup"] {gap: 20px !important;}
    .st-key-nav_category [role="radiogroup"] label [data-testid="stMarkdownContainer"] p {font-size: 15px;}
    .st-key-nav_dataset [role="radiogroup"] label {border-radius: 20px !important; min-height: 38px; padding: 6px 15px !important;}

    .st-key-phone_charts button {padding-right: 52px !important;}
    .st-key-phone_charts button::after {content: ""; position: absolute; right: 0; top: 0; bottom: 0; width: 42px; background: var(--wash); border-left: 1px solid var(--line);}
    .st-key-phone_charts button {min-height: 50px; padding-top: 22px !important; padding-bottom: 7px !important;}
    .st-key-phone_charts button::before {font-size: 11px; top: 6px;}
    .st-key-phone_charts button p {font-size: 14px !important;}
    .st-key-chart_options [role="radiogroup"] label p {font-size: 14px;}

    /* Filters: one button, with what is chosen written beside it. Its panel holds the boxes, two to a row */
    .st-key-filter_bar {flex-flow: row nowrap; align-items: center;}
    .st-key-filter_bar [data-testid="stPopover"] button {height: auto; min-height: 40px; padding: 0 12px !important;}
    .st-key-filter_bar [data-testid="stPopover"] button [data-testid="stIconMaterial"] {position: static; margin: 0;}
    .st-key-filter_bar [data-testid="stPopover"] button p {font-size: 14px !important; font-weight: 600 !important; color: var(--navy);}
    .st-key-filter_bar > * {width: auto !important; flex: 1 1 auto; min-width: 0;}
    .st-key-filter_bar > :has([data-testid="stPopover"]) {flex: none;}
    /* Highlighted, with a number, once any filter has been changed */
    .st-key-filter_bar:has([class*="st-key-filters_on_"]:not(.st-key-filters_on_0)) [data-testid="stPopover"] button {background: var(--navy) !important; border-color: var(--navy) !important;}
    .st-key-filter_bar:has([class*="st-key-filters_on_"]:not(.st-key-filters_on_0)) [data-testid="stPopover"] button :is(p, [data-testid="stIconMaterial"]) {color: #FFFFFF !important;}
    .st-key-filter_bar:has([class*="st-key-filters_on_"]:not(.st-key-filters_on_0)) [data-testid="stPopover"] button p::after {display: inline-block; min-width: 18px; margin-left: 7px; border-radius: 9px; background: var(--amber); color: var(--navy); font-size: 12px; line-height: 18px; font-weight: 700; text-align: center;}
    .st-key-filter_bar:has(.st-key-filters_on_1) [data-testid="stPopover"] button p::after {content: "1";}
    .st-key-filter_bar:has(.st-key-filters_on_2) [data-testid="stPopover"] button p::after {content: "2";}
    .st-key-filter_bar:has(.st-key-filters_on_3) [data-testid="stPopover"] button p::after {content: "3";}
    .st-key-filter_bar:has(.st-key-filters_on_4) [data-testid="stPopover"] button p::after {content: "4";}
    .st-key-filter_bar:has(.st-key-filters_on_5) [data-testid="stPopover"] button p::after {content: "5";}
    .st-key-filter_bar:has(.st-key-filters_on_6) [data-testid="stPopover"] button p::after {content: "6";}
    .st-key-filter_bar:has(.st-key-filters_on_7) [data-testid="stPopover"] button p::after {content: "7";}
    .st-key-filter_bar:has(.st-key-filters_on_8) [data-testid="stPopover"] button p::after {content: "8";}
    .st-key-filter_bar:has(.st-key-filters_on_9) [data-testid="stPopover"] button p::after {content: "9";}
    .st-key-filter_bar [data-testid="stCaptionContainer"] {margin: 0 !important;}
    .st-key-filter_bar [data-testid="stCaptionContainer"] p {font-size: 14px; line-height: 1.3; margin: 0; color: var(--ink);}
    [data-testid="stPopoverBody"]:has(.st-key-filter_sheet) {padding: 14px !important; width: calc(100vw - 1.5rem) !important;}
    .st-key-filter_sheet {gap: 12px;}
    .st-key-sheet_boxes {gap: 8px; flex-flow: row wrap;}
    .st-key-sheet_boxes > * {flex: 1 1 calc(50% - 4px) !important; width: auto !important; min-width: calc(50% - 4px); max-width: none !important;}
    .st-key-sheet_boxes > :has(> :is(.st-key-tick_list, [class*="st-key-whole_row_"])), .st-key-sheet_boxes > :has([data-testid="stCheckbox"]) {flex-basis: 100% !important;}
    .st-key-sheet_boxes :is([data-testid="stSelectbox"], [data-testid="stElementContainer"]) {width: 100% !important;}
    .st-key-filter_sheet [data-testid="stSelectbox"] label p {font-size: 11px !important;}
    .st-key-filter_sheet [data-testid="stSelectbox"] input {font-size: 14px !important;}
    .st-key-filter_sheet .st-key-tick_list {border: 1px solid #A9B4C8; border-radius: 8px; padding: 10px 6px 6px; gap: 2px;}
    .st-key-filter_sheet .st-key-tick_list > [data-testid="stElementContainer"] {padding: 0 10px; box-sizing: border-box;}
    .st-key-filter_sheet .st-key-tick_list em {display: block; font-style: normal; font-size: 11px; line-height: 14px; color: var(--muted);}
    .st-key-filter_sheet .st-key-tick_list strong {font-size: 14px; font-weight: 600; color: var(--navy);}
    .st-key-filter_sheet .st-key-tick_names {max-height: 230px;}
    .st-key-filter_sheet .st-key-tick_buttons [data-testid="stElementContainer"] {width: auto !important;}
    .st-key-filter_sheet .st-key-show_chart button {min-height: 46px;}
    [data-testid="stLayoutWrapper"]:has(> :is(.st-key-filter_bar, .st-key-choices)):not(:has([data-testid="stElementContainer"], [data-testid="stPopover"])) {display: none;}

    .st-key-chart_body :is([data-testid="stLayoutWrapper"], [data-testid="stHorizontalBlock"]):not(:has([data-testid="stElementContainer"])) {display: none;}

    /* Both open over the page, which dims behind them */
    [data-testid="stPopoverBody"] {width: calc(100vw - 1.5rem) !important; max-width: none !important; padding: 6px 0 !important; border-radius: 10px !important;
        box-shadow: 0 0 0 300vmax rgba(11, 31, 58, 0.45) !important;}

    [data-testid="stWidgetLabel"] {min-height: 0; margin-bottom: 2px;}
    [data-testid="stWidgetLabel"] p {font-size: 13px; color: var(--muted);}
    [data-testid="stSelectbox"] input {font-size: 16px !important; font-weight: 600;}
    .st-key-chart_main [data-testid="stRadio"] [role="radiogroup"] label {min-height: 36px; padding: 5px 13px; align-items: center;}

    .st-key-chart_main :not(.st-key-view_as) > [data-testid="stElementContainer"]:has(> [data-testid="stRadio"]), .st-key-chart_main :not(.st-key-view_as) > [data-testid="stElementContainer"] > [data-testid="stRadio"] {width: 100% !important;}

    .st-key-chart_main [data-testid="stBaseButton-primary"]:is(:hover, :focus, :active) {background: var(--navy); border-color: var(--navy);}

    /* Count / %: one small switch at the right, level with the chart's unit */
    .st-key-view_as {align-items: flex-end; position: relative; z-index: 2;}
    .st-key-chart_main .st-key-view_as [data-testid="stElementContainer"], .st-key-chart_main .st-key-view_as [data-testid="stRadio"] {width: auto !important;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] {gap: 0 !important; background: var(--wash); border: 1px solid var(--line); border-radius: 8px; padding: 2px; flex-wrap: nowrap;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] label {border: 0 !important; min-height: 32px; padding: 3px 13px; border-radius: 6px; background: none;}
    .st-key-view_as [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {background: var(--navy) !important;}
    .st-key-view_as [role="radiogroup"] label p {font-size: 14px; white-space: nowrap;}
    .st-key-view_as [role="radiogroup"] label:has(input:checked) p {color: #FFFFFF !important;}
    .st-key-chart_beside_switch {margin-top: calc(-38px - 0.5rem);}

    /* The chart toolbar would cover the chart's title on a narrow screen */
    [data-testid="stPlotlyChart"] .modebar-container, [data-testid="stPlotlyChart"] .modebar {display: none !important;}
    [data-testid="stCaptionContainer"] p, .st-key-notes [data-testid="stAlert"] :is(p, li, strong, em) {font-size: 14px;}

    /* Previous, place in the list, next */
    .st-key-phone_buttons [data-testid="stHorizontalBlock"] {flex-flow: row nowrap; align-items: center; gap: 10px;}
    .st-key-phone_buttons [data-testid="stColumn"] {min-width: 0; flex: 1 1 0; width: auto;}
    .st-key-phone_buttons [data-testid="stColumn"]:nth-child(2) {flex: 0 0 62px;}
    .st-key-phone_buttons button {padding: 0 8px; min-height: 44px;}
    .st-key-phone_buttons button p {font-size: 15px !important; font-weight: 600;}
    .st-key-phone_buttons [data-testid="stCaptionContainer"] p {text-align: center; font-size: 14px; margin: 0; line-height: 44px;}
    .st-key-phone_buttons [data-testid="stCaptionContainer"] {margin: 0 !important;}

    /* Key numbers, two to a row */
    .st-key-numbers [data-testid="stMetric"] {border: 0; padding: 0;}
    .st-key-numbers [data-testid="stCaptionContainer"] {padding: 0; margin: 0 !important;}
    [data-testid="stLayoutWrapper"]:has(> .st-key-numbers) {margin-top: 6px;}
    .st-key-numbers [data-testid="stHorizontalBlock"] {flex-flow: row wrap; gap: 12px 10px;}
    .st-key-numbers [data-testid="stColumn"] {min-width: calc(50% - 5px); flex: 1 1 calc(50% - 5px); width: auto;}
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


def open_category():
    category = st.session_state["nav_category"]
    st.session_state["topic"] = (category, st.session_state.get(f"last_{category}", CATEGORIES[category][0]))


def open_dataset(widget, category):
    # Ignore a topic list that belongs to a category the visitor has already left
    if category == st.session_state["topic"][0] and st.session_state[widget] in CATEGORIES[category]:
        st.session_state["topic"] = (category, st.session_state[widget])


def topic_radio(area, name):
    """A list of the topics in this category. Each category has its own list: with one
    shared list, the topic last picked came back after changing to another category."""
    widget = f"{name}|{category}"
    st.session_state[widget] = dataset
    area.radio("Topic", CATEGORIES[category], horizontal=True, key=widget, label_visibility="collapsed",
               on_change=open_dataset, args=(widget, category))


category, dataset = st.session_state.setdefault("topic", ("Crime", CATEGORIES["Crime"][0]))
st.session_state[f"last_{category}"] = dataset
st.session_state["nav_category"] = category

with st.container(key="topics"):
    st.radio("Category", list(CATEGORIES), horizontal=True, key="nav_category", label_visibility="collapsed", on_change=open_category)
    topic_radio(st.container(key="nav_dataset"), "topic_tabs")


def topic_menu():
    # A new key for each topic, so the list closes once one is picked
    menu = st.container(key="topic_menu").popover(dataset, key=f"topics|{dataset}", width="stretch").container(key="topic_options")
    topic_radio(menu, "topic_list")


chart_page.show(dataset, lambda: render_dataset(dataset), topic_menu)
chart_page.watch_screen()

st.divider()
st.caption("Source: Pakistan Bureau of Statistics (pbs.gov.pk/social-statistics-2), compiled from 31 published Excel files. "
           "Some files cover a single year or use different formats; notes appear with the topics they affect.")

# On the Gallup site, tell the page how tall the dashboard is, so the page can
# show all of it and only the page scrolls. The page answers with how far it has
# been scrolled, so the "Choose a chart" list (laptops and tablets) or the tabs
# (phones) can stay in view.
# Nothing else is sent.
if st.context.is_embedded:
    st.iframe("""
<script>
  const page = window.parent.document;
  let last = 0;
  // Streamlit's hosting page shrinks the dashboard to a 150px strip on screens
  // 768 to 1024 wide (tablets). This gives it the full height it has elsewhere.
  function fillTablet() {
    try {
      const host = window.parent.frameElement;
      const holder = host && host.closest('[class*="_streamlitAppContainer_"]');
      if (holder && !holder.style.minHeight) holder.style.minHeight = "100svh";
    } catch (e) {}
  }
  // On phones the tabs swipe sideways: when the choice changes, bring it into view
  const shown = {};
  function showChosenTabs() {
    page.querySelectorAll('.st-key-topics [role="radiogroup"]').forEach((row, i) => {
      const chosen = row.querySelector("label:has(input:checked)");
      if (!chosen || shown[i] === chosen.innerText) return;
      // A new topic tapped further down the page: show it from its start
      if (shown[i] && scrolled && scrolled.top > 0 && window.parent.innerWidth < 768)
        window.top.postMessage({type: "gallup-show-top"}, site);
      shown[i] = chosen.innerText;
      const a = row.getBoundingClientRect(), b = chosen.getBoundingClientRect();
      if (b.left < a.left + 12) row.scrollLeft += b.left - a.left - 12;
      else if (b.right > a.right - 12) row.scrollLeft += Math.min(b.right - a.right + 12, b.left - a.left - 12);
    });
  }
  const site = "https://galluppakistandigitalanalytics.com";
  let scrolled = null;  // {top: how much of the dashboard is hidden above, height: how much shows}
  function keepListInView() {
    const list = page.querySelector(".st-key-laptop_charts");
    const column = list && list.closest('[data-testid="stColumn"]');
    if (!scrolled || !column) return;
    const area = column.getBoundingClientRect();
    const size = list.offsetHeight;
    const gap = 16;
    const fits = size + 2 * gap <= scrolled.height;
    const wanted = scrolled.top + gap - area.top;
    const move = fits ? Math.round(Math.max(0, Math.min(wanted, area.height - size))) : 0;
    const value = move ? "translateY(" + move + "px)" : "";
    if (list.style.transform !== value) list.style.transform = value;
  }
  // The same for both rows of tabs on phones, where they stay under the site's own bar
  let bar = 0;
  function keepTabsInView() {
    const tabs = page.querySelector(".st-key-topics");
    const content = page.querySelector('[data-testid="stMainBlockContainer"]');
    if (!scrolled || !tabs || !content) return;
    const start = tabs.parentElement.getBoundingClientRect().top + tabs.offsetTop - tabs.parentElement.offsetTop;
    const room = content.getBoundingClientRect().bottom - start - tabs.offsetHeight;
    const phone = window.parent.innerWidth < 768;
    const move = phone ? Math.round(Math.max(0, Math.min(scrolled.top - start, room))) : 0;
    if (bar !== scrolled.bar) {  // the site's bar slides in or out: slide along with it
      bar = scrolled.bar;
      tabs.style.transition = "transform 0.25s ease, box-shadow 0.25s ease";
      setTimeout(() => { tabs.style.transition = ""; }, 260);
    }
    const value = move ? "translateY(" + move + "px)" : "";
    if (tabs.style.transform !== value) tabs.style.transform = value;
    tabs.classList.toggle("stuck", move > 0);
  }
  function onMessage(event) {
    const data = event.data || {};
    if (event.origin !== site || data.type !== "gallup-page-scroll") return;
    scrolled = {top: Number(data.top) || 0, height: Number(data.height) || 0, bar: Number(data.bar) || 0};
    keepListInView();
    keepTabsInView();
  }
  const app = window.parent;
  if (app.gallupOnMessage) app.removeEventListener("message", app.gallupOnMessage);
  app.gallupOnMessage = onMessage;
  app.addEventListener("message", onMessage);
  function report() {
    fillTablet();
    showChosenTabs();
    keepListInView();
    keepTabsInView();
    const content = page.querySelector('[data-testid="stMainBlockContainer"]');
    if (!content) return;
    const height = Math.ceil(content.getBoundingClientRect().height) + 4;
    if (Math.abs(height - last) < 2) return;
    last = height;
    window.top.postMessage({type: "gallup-dashboard-height", height}, site);
  }
  // On a timer, because watching for size changes from this frame missed later ones
  setInterval(report, 250);
  report();
</script>""", height=1)
