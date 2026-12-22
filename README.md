# SNAPLINE / Fantasy Football & NFL Research Lab

A data analytics and information systems portfolio project for Rahim Qureshi, MIS student at Metropolitan State University. Explore historical fantasy player production and NFL team performance from one browser-based research desk.

**[Open the interactive dashboard](https://rahimq.github.io/snapline-nfl-analytics/)**

## The business question

How can an analyst turn a large sports dataset into a decision-support tool with transparent, reproducible metrics? SNAPLINE offers a fantasy research board and an NFL season comparison dashboard instead of a static spreadsheet.

| Module | What it demonstrates |
|---|---|
| Fantasy board | Standard, half-PPR and full-PPR scoring; player search; position and minimum-game filters; total points, points/game and 20+ point rate; weekly variation and CSV export |
| Matchup desk | Comparison of 32 NFL teams across 2022–2026, including record, points per game, point differential and close-game results |
| Season tape | Cumulative point differential, weekly game details and filtered game logs |
| League table | Conference filters, metric sorting, opponent context and CSV export |

## Technical architecture

nflverse datasets → Python extraction and validation → relational SQLite model → SQL views, aggregates and window functions → JavaScript dashboard and downloadable CSVs.

- **Python:** ETL, source-field selection, validation, reporting, automated tests.
- **SQL:** relational schema and indexes, foreign keys, UNION ALL, conditional aggregates, joins, standings and window functions.
- **Business intelligence:** KPI design, descriptive analysis, data visualization, filtering, exports.
- **Frontend:** semantic HTML, responsive CSS and plain JavaScript; no dependency or framework required.
- **Data quality:** 11 tests cover row counts, mirrored results, ties, neutral sites, SQL windows, scoring and source reconciliation.

## Data and scoring

Historical games: [nflverse/nfldata schedule and results](https://github.com/nflverse/nfldata/blob/master/data/games.csv), maintained by the nflverse community. Extracted on December 22, 2026. 1,311 completed regular-season games in the initial December 22, 2026 snapshot: 271 in 2022, 272 in each of 2023–2025, and 224 in 2026 through December 21. Playoffs, unplayed games and betting fields removed. Ties count as half a win, and close games have an absolute margin of at most eight points.

Player data: [nflverse weekly player statistics release](https://github.com/nflverse/nflverse-data/releases/tag/stats_player), 2026 regular season (initial snapshot: 5,029 player-game rows spanning 611 distinct QB/RB/WR/TE players). [Field dictionary](https://nflreadr.nflverse.com/articles/dictionary_player_stats.html). Derived and reduced for this project; attributed to the nflverse community under its data release terms. No player images or logos included.

Fantasy points are **historical custom scoring**, not forecasts or a guarantee of any platform's exact settings:

- Passing: 1 point per 25 yards, 4 per TD, −2 per interception.
- Rushing and receiving: 1 point per 10 yards, 6 per TD.
- 6 per special teams TD; −2 per sack/rush/receiving fumble lost; 2 per passing/rushing/receiving two-point conversion.
- Reception settings: standard = 0, half-PPR = 0.5, full PPR = 1.
- GP means recorded player-game rows rather than verified active games or starts. Missing weeks are omitted rather than imputed. Standard deviation is population standard deviation of recorded weekly scores. 20+ rate is the share of recorded weeks with at least 20 points, not a probability of future results.
- No projections, trades, betting metrics, kickers, team defenses or platform-specific bonuses.

## Run locally

Open `index.html` in a browser; it works from the included static datasets.

To reproduce the Python/SQL analyses (Python 3, standard library only):

```sh
python analytics.py
python tests.py
```

To refresh source data, first download the schedule CSV and latest weekly player CSV or CSV.gz from the source links above, then run the preparation scripts with those local filenames. See each script's usage. The snapshot includes completed 2022 onward game results and latest-season fantasy production.

| File | Purpose |
|---|---|
| index.html, styles.css, app.js | Interactive UI and analytics |
| games.csv / games.js, teams.csv / teams.js, players.csv / players.js | Curated historical dataset and browser-ready representation |
| prepare_data.py, prepare_players.py | Data preparation scripts |
| schema.sql, analysis.sql | Database structure, metrics and seven reproducible queries |
| analytics.py, tests.py, report.json | Pipeline, data quality tests and SQL output |

## Interview walkthrough

Describe the problem, source, cleaning and scoring assumptions. Demo the fantasy rankings by switching scoring formats, then compare a player's weekly results. Explain why total points and points/game may tell different stories and why missing games require clear treatment. Open the SQL view and ranking query to show the calculation, and run the tests. Finish by discussing limitations and what you'd improve (multi-season player data, opponent-adjusted metrics, more data sources).

This is an AI-assisted learning portfolio prototype prepared for Rahim to review, understand, validate and extend. It is independent, educational and not affiliated with the NFL or nflverse.

## Scheduled ingestion and news wire

`python refresh.py` pulls nflverse completed games and the newest season player release, validates joins and prevents regressions, recalculates reports, and fetches published ESPN and CBS Sports RSS headline feeds plus NFL.com public news index links. News links credit the original publisher and never reproduce article bodies; keyword categories are not verified player status. NFL.com official injury reports are linked directly. Separate timestamps distinguish data and news freshness. Failed feeds retain the last successful snapshot; GitHub Actions publishes a fresh site on its schedule. No minute-by-minute live scores or injury designations are implied.
