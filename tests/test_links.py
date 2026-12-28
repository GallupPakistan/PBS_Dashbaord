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


# The addresses the website's pages use. If a topic is renamed, change its page too.
@pytest.mark.parametrize("link", ["cyber-crime"])
def test_links_used_by_the_website(link):
    assert opened(link).session_state["topic"] != FIRST


def test_visitor_can_leave_the_topic_in_the_link():
    app = opened("cyber-crime")
    app.radio(key="nav_category").set_value("Health").run()
    assert not app.exception
    assert app.session_state["topic"][0] == "Health"
    app.radio(key="nav_category").set_value("Crime").run()
    assert app.session_state["topic"] == ("Crime", "Cyber crime")
