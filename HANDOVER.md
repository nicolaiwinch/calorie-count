# Handover — Calorie Counter

Dette dokument er til en ny Claude-session (privat konto), så den kan fortsætte projektet
uden tidligere kontekst. Læs også `CLAUDE.md` og `CHANGELOG.md`.

Projektet er et **privat læringsprojekt** (Python/FastAPI + vanilla JS). Brugeren skriver dansk.

## Principper
- Projektet skal køre **helt uafhængigt af arbejdsgiverens infrastruktur** — kun egne konti
  (GitHub, Railway, Apple, Google, egen Claude/ChatGPT).
- Storage er abstraheret (`api/storage/base.py`) så JSON-filer senere kan skiftes til SQLite/Postgres.
- Del af en større vision: flere personlige apps (næste: stock tracker) på fælles infrastruktur.

## Arkitektur & data-flow
```
Apple Watch → iPhone HealthKit (automatisk, Apple)
           → iOS Shortcut "Sync Calories" (POST, header X-Pin)
           → FastAPI backend på Railway (JSON-filer på persistent volume, DATA_DIR=/data)
           → PWA frontend (GitHub Pages) læser via API
```
- Frontend: https://nicolaiwinch.github.io/calorie-count/
- Backend: https://calorie-counter-api-production.up.railway.app (OpenAPI: `/openapi.json`)
- HealthKit er ikke tilgængelig fra web — Shortcut'en er broen.

## Deployment
- **Frontend:** push til `main` → GitHub Pages deployer automatisk.
  - Bump `SW_VERSION` i `sw.js` ved hver deploy.
  - Bump `?v=` query strings ved CSS-ændringer.
  - JS er inline-bundlet i `index.html` (ikke ES modules i produktion).
- **Backend:** Railway deployer IKKE fra git. Kør `railway up` fra projektroden
  (evt. `railway login` først). `railway redeploy` genbruger det gamle image.
- Nye profilfelter skal tilføjes både i frontend og i `api/models.py` `UserProfile`,
  ellers fjerner Pydantic dem stille ved save.

## Apple Health sync (live)
- Shortcut: Current Date → Format Date (`yyyy-MM-dd`) → Find Health Samples (Active Calories, i dag)
  → Sum → var `active` → Find Health Samples (Resting Calories, i dag) → Sum → var `resting`
  → Get Contents of URL: `POST /api/health/{user_id}`, JSON `{date, resting, active}`, header `X-Pin`.
- Kører via flere daglige "Time of Day"-automations (~hver 3. time) + genvej på hjemmeskærm.
  Anbefalet sidste kørsel ~23:45 (ikke tæt på midnat — ellers lander den på næste dag).
- Kræver Settings → Shortcuts → Advanced → "Allow Sharing Large Amounts of Data".
- Summerede resting-samples afviger ~1-2 % fra Health-appens total — normalt.
- Bruges kun i display mode `manual`; frontend viser "via Health <tid>".

## Features (kort)
- 3 display modes: live / countdown (until midnight) / manual (resting + activity).
- Vægt-view: All / 30d / 90d / Month, serier Daily / 7d avg / 28d avg / Calculated, sticky toggles.
- Måltidspåmindelser (dansk tekst), refresh-knap (rydder SW-cache), gulerods-ikon.

## Åbne punkter / næste skridt
1. **Sikkerhed:** GET-endpoints har ingen auth, og `GET /api/users/{id}` returnerer hele profilen
   inkl. `pin`. Fjern `pin` fra svaret og tilføj en read-only API-nøgle (header) til læse-endpoints.
2. **ChatGPT-integration (plan):** Health-data → Google Sheet → ChatGPT læser sheetet
   (Google Drive-connector, eller Custom GPT Action mod Apps Script `doGet`).
   - Shortcut sender også til en Apps Script Web App (`doPost`) der **upserter** én række pr. dag
     (date, resting, active, total).
   - Alternativ: backend skriver videre til sheetet (så madlog + vægt også kommer med).
   - Web App-URL'en er en hemmelighed — commit den ikke.
3. **Åben beslutning:** behold resting fra Health (vokser over dagen) ELLER brug fast
   `resting_calories` fra profilen og sync kun active (stabilt dagsbudget).
4. Senere: evt. database i stedet for JSON-filer, fælles auth på tværs af apps.
