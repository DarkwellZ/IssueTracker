# Domeinregels VD-issuetracker (stap 1: FIT en service)

- Bron is de ENG-PRO Data feedback-werkmap (.xlsm), pad in `[sources] feedback` (of Instellingen / `config/local.toml`). De pipeline maakt een bytekopie in `data/feedback.xlsm` (gedeeld openen, faalt als de bron tijdens het kopiëren verandert) en leest alleen die kopie.
- Sleutel van een issue = bron + bronnummer (`FIT:F260031-6`, `Service:T240008-1`). Dubbele bronnummers krijgen een volgnummer (`#2`) en een importmelding.
- Waarden worden opgeschoond: spaties weg, `None`, `N/A` en `00-00-0000` worden leeg.
- Categorie = mapping van hoofdgroep in `config/tracker.toml`.
- FIT-issue is open als `Sfault` niet `Closed` is. Service-issue is open als `Tstatus` niet `Completed` of `Rejected` is.
- Service-ticket is engineering-relevant als eigenaar met een prefix uit de config begint, of status of hoofdgroep in de config staat (besluit B11, voorlopig).
- FIT-bevinding met subgroep die begint met `VD ` is VD-kandidaat.
- Machine wordt gekoppeld op project + serienummer (of alleen serienummer als dat uniek is). `Pname` is geen betrouwbare sleutel: klantnaam, volgnummer en typeomschrijving verschillen tussen tabbladen.
