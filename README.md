# IssueTracker (VD-issuetracker, prototype)

Lokaal, read-only prototype volgens het dashboardpatroon: parsers → `data/data.json` → één `dist/index.html`.

    pip install openpyxl pytest
    python make_sample_data.py            # fictieve voorbeelddata
    python -m pipeline.build              # bouwt op sample/feedback_sample.xlsx
    python -m pipeline.build --bron "\\\\server\\share\\Hencon ENG-PRO Data feedback.xlsm"
    python -m pytest tests

Open daarna `dist/index.html` in de browser. Echte data (work/, data/, dist/) nooit committen.

## Starten op Windows

    powershell.exe -ExecutionPolicy Bypass -File "C:\Users\<gebruiker>\repos\IssueTracker\serve.ps1" -Bron "\\server\share\Hencon ENG-PRO Data feedback.xlsm"

Ververst de data, serveert de pagina op http://localhost:8766/ en opent de browser. De knop "Data verversen" draait de pipeline opnieuw.
Het bronpad kan ook in de omgevingsvariabele `ISSUETRACKER_BRON` of in `config/tracker.toml`. Andere poort: `-Port 8770`.
