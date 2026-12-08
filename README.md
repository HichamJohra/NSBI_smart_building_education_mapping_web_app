# NSBI_smart_building_education_mapping_web_app
Web app to map and explore education programs and courses related to smart building technologies [NSBI project]

Multi-page [Dash](https://dash.plotly.com/) web app to map, filter and compare educational offers (degree
programmes, courses and modules, PhD courses, summer schools, MOOCs, professional trainings) on smart building
technologies, from an embedded Excel dataset. Companion of the
[NSBI Smart Building Mapping](https://github.com/HichamJohra/NSBI_smart_building_mapping_web_app) web app
(same structure and style).

**Live app:** <https://nsbi-smart-building-education-mapping.cloud.run> (Google Cloud Run, redeployed automatically
from the `main` branch; see `docs/deployment.md`).

[![CI](https://github.com/HichamJohra/NSBI_smart_building_education_mapping_web_app/actions/workflows/ci.yml/badge.svg)](https://github.com/HichamJohra/NSBI_smart_building_education_mapping_web_app/actions/workflows/ci.yml)

## Run locally

With [uv](https://docs.astral.sh/uv/) (Python 3.11–3.14):

```bash
uv sync                       # create .venv with the exact versions of uv.lock
uv run python app.py          # -> http://127.0.0.1:8050
uv run pytest                 # tests
uv run pre-commit run -a      # code checks (Ruff, mypy, ...)
```

See [docs/development.md](docs/development.md) for the full setup, the tests and the CI workflow.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | App entry point, navigation bar, page container, per-tab memory (filters, comparison) |
| `pages/index.py` | The root address `/`: same page as `/overview-education-offers`, hidden from the navigation bar |
| `pages/home.py` | Overview education offers: KPIs, add/remove filters, bubble map (per offer or per place), breakdown charts, full table with selection for comparison |
| `pages/compare.py` | Compare education offers (2–6): key facts side by side, content coverage matrix, numeric bars, location map |
| `pages/guest_lecturers.py` | Overview guest lecturers: guest lectures offered by individual lecturers (own dataset): KPIs, filters, map, breakdown charts, table, lecture details with contact (explanations on the About page) |
| `pages/about.py` | About, in three sections: General (the app, NSBI context, pages, code, contact), Education offers (variables, vocabulary, caveats, sources) and Guest lecturers (booking, being listed, privacy, variables) |
| `components/data.py` | Excel loading (auto-reload on file change), data-dictionary and vocabulary helpers |
| `components/figures.py` | Plotly figure builders |
| `components/lectures_data.py`, `components/lectures_figures.py` | Data layer and figures of the Overview guest lecturers page (separate dataset) |
| `components/ui.py` | Layout helpers and shared settings |
| `assets/style.css` | Styling (auto-loaded by Dash) |
| `assets/dashAgGridComponentFunctions.js` | Table cell renderers for web links and e-mail addresses |
| `assets/favicon.ico`, `assets/logos/` | SINTEF browser-tab icon; SINTEF and IBPSA Nordic logos (top right of every page); NSBI logo (About page) |
| `data/smart_building_education_dataset.xlsx` | The dataset of education offers |
| `data/guest_lectures_dataset.xlsx` | The separate dataset of the Overview guest lecturers page |
| `tests/` | pytest suite: dataset integrity (ids, coordinates, dictionary, vocabulary, links, dates) and app pages and callbacks |
| `pyproject.toml`, `uv.lock`, `.python-version` | Dependencies (exact versions in `uv.lock`) and settings of Ruff, mypy, pytest |
| `.pre-commit-config.yaml`, `.github/workflows/ci.yml` | Code checks before each commit; CI on GitHub (checks + tests on Python 3.11–3.14 and Windows) |
| `Dockerfile`, `.dockerignore` | Container image for Docker / Google Cloud Run, built with uv (see `docs/deployment.md`) |
| `docs/` | Documentation: architecture, data model, development, deployment |
| `docs/project_graph_explorer/` | Interactive HTML map of the code + script to regenerate it |

## Documentation

See [docs/README.md](docs/README.md). For an interactive overview of files, imports, function calls and
callback inputs/outputs, open `docs/project_graph_explorer/NSBI_education_project_explorer.html` in a browser.
Regenerate it after code changes:

```bash
uv run python docs/project_graph_explorer/build_project_explorer.py
```

## Datasets

`data/smart_building_education_dataset.xlsx` (education offers) contains:

- `courses` – one row per offer (identity, location, level and format, access, content, metadata, references)
- `data_dictionary` – label, unit, group, dtype and description of each column. Every column appears in the
  dropdowns that fit its dtype (`numeric`, `categorical`, `multi` = several values separated by `;`);
  `hover` = `Y` shows it in all map pop-ups
- `vocabulary` – harmonised values of the categorical and multi-valued columns (e.g. the 14 smart building topics)
- `sources` – references

`data/guest_lectures_dataset.xlsx` (Overview guest lecturers page, separate) contains `lectures` (one row per guest
lecture), `lecturers` (one row per person: name, position, institution, professional e-mail, location, consent to
publication), `data_dictionary` and `vocabulary` (same topic list as the education offers). Lecturers give their
contact details themselves and agree to publication; lecturers without `consent_publication = Yes` are not shown.
See `docs/data_model.md`.

To add an offer, add a row to `courses`. To add a parameter, add a column to `courses` and a row to
`data_dictionary`. Refresh the browser: the file is re-read automatically when it changes.

Current content: 33 offers in Denmark (DTU, Aalborg University, University of Southern Denmark), Norway
(SINTEF, NemiTek, Nordland fagskole, NTNU), Sweden (KTH, Mälardalen University), Finland (Aalto University) and Estonia (TalTech); see
`docs/data_model.md`.
