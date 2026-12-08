"""About page, in three sections: General (the web app, its NSBI context, pages, data, code and contact),
Education offers (what is shown, dataset variables, vocabulary, caveats, sources, updating the data) and
Guest lecturers (the list, booking, being listed, privacy, variables, updating the data).
Each section has an anchor (#general, #education-offers, #guest-lecturers) so other pages can link to it."""

import dash
import pandas as pd
from dash import dcc, html
from dash.development.base_component import Component

from components import lectures_data as gl
from components.data import explode, get_data, label, unit, vocabulary
from components.ui import APP_NAME, APP_SHORT, card, ext_link

dash.register_page(__name__, path="/about", name="About", order=99, title=f"About · {APP_SHORT}")

REPOSITORY_URL = "https://github.com/HichamJohra/NSBI_smart_building_education_mapping_web_app"
NSBI_URL = "https://www.ibpsa-nordic.org/nordic-smart-building-initiative/"
IBPSA_NORDIC_URL = "https://www.ibpsa-nordic.org/"
SINTEF_COMMUNITY_URL = "https://www.sintef.no/en/community/"
MAPPING_APP_URL = "https://github.com/HichamJohra/NSBI_smart_building_mapping_web_app"
CONTACT_NAME, CONTACT_EMAIL = "Hicham Johra", "hicham.johra@sintef.no"
CONTACT_URL = "https://www.sintef.no/en/all-employees/employee/hicham.johra/"

# Columns whose vocabulary is shown on this page (in this order); other vocabularies are listed after them
VOCAB_FIRST = ["topics", "offer_type", "level", "delivery_mode", "smart_building_relevance", "target_audience"]

WHAT_IS_SHOWN = """
The app lists **educational offers related to smart building technologies**: building automation and control,
sensors and IoT, data analytics and AI, digital twins, energy flexibility, the Smart Readiness Indicator, and
related topics (see the topic vocabulary below). An offer can be:

* a **full degree programme** (you apply to it directly and it leads to a degree) or a **specialisation within a
  programme** (a track or study line that students choose inside a degree programme after admission),
* a **course or module** of a programme (with its own credits), a **PhD course**,
* a **summer or winter school**, a **MOOC**, a **professional training** or a **micro-credential**.

Each offer is one row of the dataset. Modules of a programme that is also in the dataset are linked to it
(*Parent programme*), so they can be counted with or without the programme.

* **Overview education offers** – key figures, filters, a map of where the offers are taught, charts of what is offered (by topic,
  level, country…) and the full table, which can be searched and exported as CSV.
* **Compare education offers** – up to six offers side by side: all their characteristics, the topics (or other values) they cover,
  their size, duration and cost, and their location.
"""

# Short explanation of each variable group (keys = 'group' column of the data_dictionary sheet)
GROUP_INTROS = {
    "Identity": "What the offer is and who provides it: identifiers, title, type of offer, institution, links and "
    "joint offers.",
    "Location": "Where the offer is taught. Coordinates place it on the map; check the location precision before "
    "reading positions as exact addresses. Online-only offers are placed at the providing department.",
    "Level and format": "Study level, size (ECTS credits or workload), duration, pace, delivery mode, language and "
    "when the offer runs.",
    "Access": "Who can take the offer and on which terms: fee, openness to external participants, target audience, "
    "prerequisites and the credential obtained.",
    "Content": "What is taught and how: smart building topics (harmonised vocabulary), relevance for smart "
    "buildings, disciplines, standards and frameworks, software, teaching methods, hands-on work and "
    "industry involvement.",
    "Metadata": "Status of the offer, how and when the entry was checked, and how far its information has been "
    "validated.",
    "References": "Where the information comes from.",
}

CAVEATS = """
* The dataset is **not exhaustive**: it lists the offers documented so far, starting with the Nordic and Baltic
  countries. A missing offer does not mean that nothing exists.
* Offers change from year to year (content, fees, language, status). Each entry has a *Last checked* date;
  always confirm the details on the provider's web page before applying.
* Each entry has an *Information validation status*. Most entries were extracted from public sources by an AI
  assistant (*Extracted by AI*) and have not yet been confirmed by the provider or an external validator.
* *Topics* and *Smart building relevance* are assessed from the public course descriptions with the harmonised
  vocabulary: a topic is listed when it is a learning objective or a dedicated part of the teaching.
* Fees are given in euros for EU/EEA participants unless the notes say otherwise; converted amounts are indicative.
* Map positions are the campus or venue; online-only offers are placed at the providing department.
  Positions marked *City centre* are approximate.
* Empty cells mean *not known*, not *none* (a free offer has a tuition fee of 0).
"""


PAGES_TEXT = """
* **Overview education offers** – key figures, filters, map, charts by topic, level or country, and the full
  table (search, CSV export).
* **Compare education offers** – up to six education offers side by side.
* **Overview guest lecturers** – guest lectures on smart building topics offered by individual lecturers: filters, map,
  charts, table and the lecturer's contact.
* **About** – this page.
"""

GUEST_WHAT = """
The **Overview guest lecturers** page lists **guest lectures on smart building topics** that individual lecturers offer to
universities, schools, companies and public bodies: what the lecture covers (with the same topic list as the
education offers, plus free keywords), its format, length and level, its languages, how it can be given (on site,
online or either), how far the lecturer can travel, the cost for the host, and how to contact the lecturer.
The lectures are placed on the map at the lecturer's workplace.

**How to book a lecture:** contact the lecturer directly by e-mail (click a bubble or a table row on the page).
Check the availability, the travel area and the fee (free, travel costs only, or on request) before asking.

**How to be listed:** lecturers who want to offer a guest lecture can send the title, abstract, topics, length,
level, languages, delivery options and their professional contact details to the contact below.
"""

GUEST_PRIVACY = """
The names, e-mail addresses and professional details shown on the Guest lecturers page are **given by the
lecturers themselves**, who agreed to their publication on this page; the date of consent is recorded. Only public
professional information is listed (no private address or phone number). Lecturers can ask at any time for their
information to be changed or removed, and are then removed from the page. Please use the contact details only for
enquiries about the lectures.
"""

GUEST_CAVEATS = """
* The list is **not exhaustive**: it contains the lecturers who asked to be listed.
* Lengths, availability and conditions are **indicative**: agree on the details with the lecturer.
* Each lecture has a *Last updated* date and an *Information validation status*.
* Entries with the status **Example** are dummy entries that illustrate the page; they are not real offers.
"""


def _table(header, rows, className: str = "info-table") -> html.Table:
    return html.Table(
        [html.Tr([html.Th(h) for h in header])] + [html.Tr([html.Td(c) for c in r]) for r in rows], className=className
    )


def _variables_section() -> html.Div:
    """All dataset variables, grouped as in the data dictionary, with unit, description and coverage."""
    data = get_data()
    c, d = data.courses, data.dictionary
    n = len(c)
    groups = list(dict.fromkeys(g for g in d["group"] if g))
    blocks: list[Component] = [
        html.P(
            f"The dataset currently contains {n} offer{'s' if n != 1 else ''} described by {len(d)} variables, "
            f"organised in {len(groups)} groups. Hover a variable in any dropdown or table header of the app to see the "
            "same description. The column name is the name used in the Excel file. Variables marked 'several values' "
            "can hold more than one value per offer, separated by semicolons."
        )
    ]
    for g in groups:
        rows = d[d["group"] == g]
        table = html.Table(
            [
                html.Tr(
                    [
                        html.Th("Variable"),
                        html.Th("Unit"),
                        html.Th("Description"),
                        html.Th("Available"),
                        html.Th("Column name"),
                    ]
                )
            ]
            + [
                html.Tr(
                    [
                        html.Td(label(col, with_unit=False) + (" (several values)" if t == "multi" else "")),
                        html.Td(unit(col) or "–"),
                        html.Td(desc),
                        html.Td(f"{int(c[col].notna().sum())} / {n}" if col in c.columns else "–"),
                        html.Td(html.Code(col)),
                    ]
                )
                for col, desc, t in zip(rows["column"], rows["description"], rows["dtype"])
            ],
            className="info-table vars-table",
        )
        children: list[Component] = [html.Summary(f"{g} ({len(rows)} variable{'s' if len(rows) != 1 else ''})")]
        if GROUP_INTROS.get(g):
            children.append(html.P(GROUP_INTROS[g], className="muted"))
        children.append(table)
        blocks.append(html.Details(open=False, className="var-group", children=children))
    return html.Div(blocks)


def _vocabulary_section() -> html.Div:
    """Harmonised values of the categorical and multi-valued variables, with description and number of offers."""
    data = get_data()
    v, c = data.vocabulary, data.courses
    cols = [x for x in VOCAB_FIRST if x in set(v["column"])]
    cols += [x for x in dict.fromkeys(v["column"]) if x not in cols]
    blocks: list[Component] = [
        html.P(
            "Categorical variables use harmonised values so that offers from different countries can be filtered and "
            "compared. The number of offers using each value is given in the last column."
        )
    ]
    for col in cols:
        voc = vocabulary(col)
        counts = explode(c, col).value_counts() if col in c.columns else pd.Series(dtype=int)
        rows = [[val, desc or "–", f"{int(counts.get(val, 0))}"] for val, desc in zip(voc["value"], voc["description"])]
        title = label(col, with_unit=False)
        blocks.append(
            html.Details(
                open=col == "topics",
                className="var-group",
                children=[
                    html.Summary(f"{title} ({len(rows)} values)"),
                    _table(["Value", "Description", "Offers"], rows, "info-table vars-table"),
                ],
            )
        )
    return html.Div(blocks)


def _guest_variables_section() -> html.Div:
    """Variables of the guest-lecture dataset, grouped as in its dictionary, with description and coverage."""
    data = gl.get_lecture_data()
    c, d = data.lectures, data.dictionary
    d = d[d["column"].isin(gl.all_columns())]
    groups = list(dict.fromkeys(g for g in d["group"] if g))
    blocks: list[Component] = [
        html.P(
            f"The guest-lecture dataset currently contains {len(c)} lecture{'s' if len(c) != 1 else ''} described by "
            f"{len(d)} variables in {len(groups)} groups (the lecture and its lecturer). The consent to publication is "
            "recorded in the dataset but not shown."
        )
    ]
    for g in groups:
        rows = d[d["group"] == g]
        table_rows = [
            [
                gl.label(col, with_unit=False) + (" (several values)" if t == "multi" else ""),
                u or "–",
                desc,
                f"{int(c[col].notna().sum())} / {len(c)}",
                html.Code(col),
            ]
            for col, u, desc, t in zip(rows["column"], rows["unit"], rows["description"], rows["dtype"])
        ]
        blocks.append(
            html.Details(
                className="var-group",
                children=[
                    html.Summary(f"{g} ({len(rows)} variable{'s' if len(rows) != 1 else ''})"),
                    _table(
                        ["Variable", "Unit", "Description", "Available", "Column name"],
                        table_rows,
                        "info-table vars-table",
                    ),
                ],
            )
        )
    return html.Div(blocks)


def _section(title: str, anchor: str, intro: str, cards: list[Component]) -> html.Section:
    """One of the three parts of the page, with an anchor for direct links (e.g. /about#guest-lecturers)."""
    return html.Section(
        [html.H2(title, id=anchor, className="about-section-title"), html.P(intro, className="muted"), *cards],
        className="about-section",
    )


def _ext_img(path: str, name: str, url: str) -> html.A:
    return html.A(
        html.Img(src=dash.get_asset_url(path), alt=name),
        href=url,
        target="_blank",
        rel="noopener noreferrer",
        title=f"{name} – {url}",
    )


def _about_app_section() -> list[Component]:
    """First About card: what the app is, its goal, and the NSBI / IBPSA Nordic / SINTEF context."""
    c = get_data().courses
    n = len(c)
    n_countries = c["country"].nunique() if "country" in c.columns else 0
    n_inst = c["institution"].nunique() if "institution" in c.columns else 0
    content = (
        f"The dataset currently contains {n} offer{'s' if n != 1 else ''} from {n_inst} "
        f"institution{'s' if n_inst != 1 else ''} in {n_countries} countr{'y' if n_countries == 1 else 'ies'} "
        "and is meant to grow as new offers are documented."
        if n
        else "The dataset is being compiled: offers will be added as they are documented."
    )
    return [
        html.P(
            [
                html.B(APP_NAME),
                " is an open, interactive map and database of educational programmes and courses "
                "related to smart building technologies. For each documented offer – from a full master programme to a "
                "single module or a short PhD course – it records where and how it is taught, for whom, and which smart "
                "building topics it covers. Users can locate the offers on a map, filter them, see what is offered by "
                "topic, level or country, and compare offers side by side. A second part lists guest lectures on smart "
                "building topics offered by individual lecturers, with their contact.",
            ]
        ),
        html.P(
            [
                html.B("Goal: "),
                "to give students, PhD candidates, professionals, teachers and education planners a "
                "shared overview of where smart building competences can be acquired, starting with the Nordic and "
                "Baltic countries. The app helps learners find relevant offers, helps institutions find partners and "
                "identify gaps in the offer, and supports the discussion on the skills needed for smart buildings. "
                + content,
            ]
        ),
        html.P(
            [
                "The web app is developed within the ",
                ext_link("Nordic Smart Building Initiative (NSBI)", NSBI_URL),
                ", under the umbrella of ",
                ext_link("IBPSA Nordic", IBPSA_NORDIC_URL),
                " (the International Building Performance Simulation Association in the Nordic countries), and is "
                "supported by ",
                ext_link("SINTEF Community", SINTEF_COMMUNITY_URL),
                " (Norway). NSBI is a collaborative "
                "forum gathering researchers, academics, engineers, consultants and other stakeholders of the smart "
                "building industry in the Nordic and Baltic countries. It is the companion of the ",
                ext_link("NSBI Smart Building Mapping", MAPPING_APP_URL),
                " web app, which maps real smart buildings.",
            ]
        ),
        html.Div(
            _ext_img("logos/nsbi_logo.png", "Nordic Smart Building Initiative (NSBI)", NSBI_URL), className="about-logo"
        ),
    ]


def layout(**_):
    src = get_data().sources
    src_rows = []
    for _, r in src.iterrows():
        src_rows.append([r.get("source_id", ""), ext_link(r.get("reference", ""), r.get("url")), r.get("used_for", "")])
    sources = (
        _table(["ID", "Reference", "Used for"], src_rows)
        if src_rows
        else html.P("No sources registered yet.", className="muted")
    )
    contents = html.P(
        [
            "Contents: ",
            html.A("General", href="#general"),
            " · ",
            html.A("Education offers", href="#education-offers"),
            " · ",
            html.A("Guest lecturers", href="#guest-lecturers"),
        ]
    )
    general = _section(
        "General",
        "general",
        "The web app, its context, its pages, and where to find the data and the code.",
        [
            card(_about_app_section(), title="About this web app"),
            card(dcc.Markdown(PAGES_TEXT), title="Pages"),
            card(
                [
                    html.P(
                        [
                            "To suggest an education offer, a guest lecture or a correction, contact ",
                            ext_link(CONTACT_NAME, CONTACT_URL),
                            " (",
                            html.A(CONTACT_EMAIL, href=f"mailto:{CONTACT_EMAIL}"),
                            ").",
                        ]
                    ),
                    html.P(
                        [
                            "The data and the code of this web app can be found on GitHub: ",
                            ext_link(REPOSITORY_URL, REPOSITORY_URL),
                            ".",
                        ]
                    ),
                ],
                title="Data, code and contact",
            ),
        ],
    )
    education = _section(
        "Education offers",
        "education-offers",
        "The dataset behind the Overview and Compare education offers pages: programmes, courses and other offers.",
        [
            card(dcc.Markdown(WHAT_IS_SHOWN), title="What is shown"),
            card(_variables_section(), title="Dataset variables"),
            card(_vocabulary_section(), title="Harmonised vocabulary"),
            card(dcc.Markdown(CAVEATS), title="Data notes and caveats"),
            card(sources, title="Sources"),
            card(
                dcc.Markdown(
                    "The dataset is the Excel file `data/smart_building_education_dataset.xlsx`. Add offers as new rows in the "
                    "`courses` sheet (one row per offer, unique `course_id`) and new parameters as new columns, registered in "
                    "the `data_dictionary` sheet (label, unit, group, type and description). Harmonised values are listed in "
                    "the `vocabulary` sheet. Every parameter then appears automatically in the dropdowns that fit its type. "
                    "Refresh the browser to see the changes."
                ),
                title="Updating the data",
            ),
        ],
    )
    guests = _section(
        "Guest lecturers",
        "guest-lecturers",
        "The separate dataset behind the Overview guest lecturers page: guest lectures and the lecturers who offer them.",
        [
            card(dcc.Markdown(GUEST_WHAT), title="What is shown"),
            card(dcc.Markdown(GUEST_PRIVACY), title="Privacy"),
            card(_guest_variables_section(), title="Dataset variables"),
            card(dcc.Markdown(GUEST_CAVEATS), title="Notes and caveats"),
            card(
                dcc.Markdown(
                    "The dataset is the Excel file `data/guest_lectures_dataset.xlsx`, separate from the education offers. "
                    "Add a lecture as a new row in the `lectures` sheet (unique `lecture_id`, e.g. GL-004) linked to its "
                    "lecturer by `lecturer_id`; add a new lecturer as a row in the `lecturers` sheet with "
                    "`consent_publication` = Yes and the `consent_date`. Lecturers without consent are not shown. "
                    "Columns are described in the `data_dictionary` sheet and harmonised values in the `vocabulary` sheet "
                    "(same topic list as the education offers). Refresh the browser to see the changes."
                ),
                title="Updating the data",
            ),
        ],
    )
    return html.Div(
        [
            html.Div(
                className="page-head",
                children=[
                    html.H1("About"),
                    html.P(
                        "The web app and its context, the education-offer dataset and the guest-lecture dataset: "
                        "variables, vocabulary, caveats, sources and contact."
                    ),
                    contents,
                ],
            ),
            general,
            education,
            guests,
        ]
    )
