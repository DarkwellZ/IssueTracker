# IssueTracker (VD-issuetracker, prototype)

Lokaal, read-only prototype volgens het dashboardpatroon: parsers → `data/data.json` → één `dist/index.html`.

    pip install openpyxl pytest
    python make_sample_data.py            # fictieve voorbeelddata
    python -m pipeline.build              # bouwt op sample/feedback_sample.xlsx
    python -m pipeline.build --bron "\\\\server\\share\\Hencon ENG-PRO Data feedback.xlsm"
    python -m pytest tests

Open daarna `dist/index.html` in de browser. Echte data (work/, data/, dist/) nooit committen.
