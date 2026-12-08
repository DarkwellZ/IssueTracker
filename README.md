# IssueTracker (VD-issuetracker, prototype)

Lokaal, read-only prototype volgens het dashboardpatroon: parsers → `data/data.json` → één `dist/index.html`.

    pip install openpyxl pytest
    python make_sample_data.py            # fictieve voorbeelddata
    python -m pipeline.build --bron sample/feedback_sample.xlsx   # bouwt op fictieve data
    python -m pytest tests

Open daarna `dist/index.html` in de browser. Echte data (work/, data/, dist/) nooit committen.

## Starten op Windows

    powershell.exe -ExecutionPolicy Bypass -File "C:\Users\<gebruiker>\repos\IssueTracker\serve.ps1"

Zelfde opzet als het engineeringdashboard: `serve.ps1` start `python -m pipeline.serve` (de `.venv` als die er is).
Die ververst de data, serveert de pagina op http://localhost:8766/ (alleen deze computer) en opent de browser.

## Bronpad instellen

Het pad naar de ENG-PRO Data feedback-werkmap staat in `config/tracker.toml` onder `[sources] feedback`
(standaard de OneDrive-synchronisatie van de Quality-bibliotheek, `~/Hencon B.V/G3. Quality - General/...`).
Overschrijven kan op twee manieren, die voorrang hebben in deze volgorde:

1. Op de pagina onder **Instellingen** (opgeslagen in `data/settings.json`, sleutel `vdi-paths`).
2. In `config/local.toml` (git-ignored), bijvoorbeeld:

        [sources]
        feedback = "//server/share/Hencon ENG-PRO Data feedback-Hencon-4006.xlsm"

Een pad in je gebruikersmap wordt bewaard als `~/...`, zodat het voor elke gebruiker werkt. De bron wordt alleen
als bytekopie naar `data/feedback.xlsm` gelezen, nooit in Excel geopend of beschreven.
