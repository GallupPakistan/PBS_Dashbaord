import pytest


def pytest_addoption(parser):
    parser.addoption("--approve", action="store_true", help="store the numbers as they are now as the approved ones")


@pytest.fixture
def approve(request):
    return request.config.getoption("--approve")
