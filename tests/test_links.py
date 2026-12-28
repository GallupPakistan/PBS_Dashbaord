"""A link can open the dashboard on a topic, for the topic pages of the website."""
import re

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import ROOT, topics

FIRST = topics()[0]


def link_name(topic):
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


def opened(link=None):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    if link is not None:
        app.query_params["topic"] = link
    app.run()
    assert not app.exception
    return app


def test_link_names_are_all_different():
    names = [link_name(topic) for _, topic in topics()]
    assert len(set(names)) == len(names)


@pytest.mark.parametrize("category, topic", topics(), ids=lambda name: name)
def test_link_opens_its_topic(category, topic):
    assert opened(link_name(topic)).session_state["topic"] == (category, topic)


@pytest.mark.parametrize("link", [None, "", "no-such-topic", "<script>"])
def test_any_other_link_opens_the_first_topic(link):
    assert opened(link).session_state["topic"] == FIRST


# The names the website's pages know, to open the dashboard on a topic and to change the
# page when a visitor picks another one. If a topic is renamed or added, change the pages too.
USED_BY_THE_WEBSITE = {
    "crime-by-type-annual-trend", "crime-by-type-province", "month-wise-crime", "cyber-crime",
    "district-wise-crime", "traffic-accidents-yearly", "traffic-accidents-monthly-islamabad",
    "appeals-petitions-high-courts", "museum-visitors-2015-2025", "museums-heritage-monthly-2022-2025",
    "heritage-site-visitors-2015-2025", "zoo-statistics", "tourist-arrivals-by-region",
    "tourist-arrivals-by-mode", "health-institutes-beds", "hospitals-dispensaries-beds-by-province",
    "immunization-yearly", "immunization-monthly", "hiv-aids-treatment-centres",
    "veterinary-registrations-monthly", "tb-by-province", "dental-doctors-registered-pmdc",
    "documentary-films", "dramas-plays", "tv-sets-by-province", "telecom-subscribers-monthly", "schools",
    "colleges", "universities"
}


def test_links_used_by_the_website():
    assert {link_name(topic) for _, topic in topics()} == USED_BY_THE_WEBSITE


def test_visitor_can_leave_the_topic_in_the_link():
    app = opened("cyber-crime")
    app.radio(key="nav_category").set_value("Health").run()
    assert not app.exception
    assert app.session_state["topic"][0] == "Health"
    app.radio(key="nav_category").set_value("Crime").run()
    assert app.session_state["topic"] == ("Crime", "Cyber crime")
