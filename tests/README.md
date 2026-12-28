# Tests for the dashboard

GitHub runs these on every update that is pushed, and shows a green tick or a red cross beside it.
An update goes to `main`, which is the live dashboard, only after a green tick.

| File | What it checks |
| --- | --- |
| `test_charts.py` | Every chart in every topic opens on a laptop and on a phone, and has something in it. |
| `test_filters.py` | Every choice of every filter works (up to 60 for each), and so do charts, filters and topics changed in a random order. |
| `test_numbers.py` | The numbers are the same as the approved ones in `approved_numbers`, and the national TB totals equal the provinces. |
| `test_links.py` | A link such as `?topic=cyber-crime` opens the dashboard on that topic, and any other link on the first one. |

They do not check how the page looks.

To run them on a computer:

    pip install -r requirements.txt -r tests/requirements.txt
    python -m pytest -n auto

When new data is added, the numbers test fails and lists what changed. If the list is right,
approve the new numbers and include the changed files in the update:

    python -m pytest tests/test_numbers.py -n auto --approve
