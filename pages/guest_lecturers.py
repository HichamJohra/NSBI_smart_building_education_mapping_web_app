"""Guest lecturers: overview of the guest lectures on smart building topics offered by individual lecturers.

Same structure and look as the Overview of education offers (KPIs, dynamic filters, map, breakdown charts, full
table), but on its own dataset (data/guest_lectures_dataset.xlsx via components/lectures_data.py) and its own
figures (components/lectures_figures.py). Clicking a bubble or a table row shows the lecture and how to contact
the lecturer. Component ids are prefixed 'gl-'. The explanations (booking, being listed, privacy, variables)
are on the About page, section #guest-lecturers.
"""

from __future__ import annotations

from typing import Any

import dash
import dash_ag_grid as dag
import numpy as np
import pandas as pd
from dash import ALL, MATCH, Input, Output, Patch, State, callback, ctx, dcc, html, no_update
from dash.development.base_component import Component

from components.lectures_data import (
    ID,
    all_columns,
    columns_for,
    dropdown_options,
    dtype,
    explode,
    fmt,
    get_lecture_data,
    get_lectures,
    has_data,
    is_multi,
    label,
    match_values,
    tooltip,
    value_options,
)
from components.lectures_figures import count_bars, map_figure
from components.ui import APP_SHORT, PERSIST, card, control, ext_link, graph, kpi

dash.register_page(
    __name__,
    path="/overview-guest-lecturers",
    redirect_from=["/guest-lecturers"],  # old address
    name="Overview guest lecturers",
    order=2,
    title=f"Overview guest lecturers · {APP_SHORT}",
)

BASEMAPS = [
    {"label": "Light (Carto Positron)", "value": "carto-positron"},
    {"label": "OpenStreetMap", "value": "open-street-map"},
    {"label": "Carto Voyager", "value": "carto-voyager"},
    {"label": "Dark", "value": "carto-darkmatter"},
]
COLORSCALES = ["Viridis", "RdYlGn", "Plasma", "Blues", "Turbo"]
DEFAULT_CAT_FILTER = "topics"
DEFAULT_NUM_FILTER = "length_minutes"
MAP_DEFAULTS = {"size": "length_minutes", "color": "delivery_mode"}
BREAKDOWN_DEFAULTS = [("topics", "delivery_mode"), ("level", "lecture_format")]  # (count by, split by)
# Details shown for a selected lecture: (column, shown label) — label None = dictionary label
DETAIL_COLS = [
    "abstract",
    "topics",
    "keywords",
    "lecture_format",
    "length_minutes",
    "level",
    "audience",
    "language",
    "prerequisites",
    "delivery_mode",
    "travel_area",
    "fee",
    "availability",
    "status",
]
HIDDEN: Any = {"display": "none"}
MAX_LANGS_LISTED = 4  # languages named under the Languages KPI

# Component settings as module constants, typed Any (Dash 3+ / dash-ag-grid declare these props as TypedDicts)
SLIDER_TOOLTIP: Any = {"placement": "bottom", "always_visible": True}
GRID_DEFAULT_COLDEF: Any = {"sortable": True, "filter": True, "floatingFilter": True, "resizable": True}
GRID_OPTIONS: Any = {
    "pagination": True,
    "paginationPageSize": 20,
    "enableCellTextSelection": True,
    "tooltipShowDelay": 300,
    # clicking a row selects it and shows its details below the table
    "rowSelection": {"mode": "singleRow", "checkboxes": False, "enableClickSelection": True},
}
GRID_ROW_ID = f"params.data.{ID}"
GRID_CSV_EXPORT: Any = {"fileName": "nsbi_guest_lectures.csv"}
GRID_STYLE: Any = {"height": "480px", "width": "100%"}

KPI_HELP = {
    "n": "Lectures shown\nNumber of guest lectures that match all active filters, and the number of lecturers "
    "giving them. The map, charts and table show these lectures only.",
    "inst": "Institutions\nNumber of different institutions of the lecturers shown, and their countries.",
    "length": "Typical length\nMedian duration of the lectures shown, in minutes, and the shortest and longest.",
    "lang": "Languages\nNumber of different languages in which the lectures shown can be given, with the most "
    "frequent ones (number of lectures in brackets). A lecture offered in several languages counts for each.",
}


def _pick(preferred: str | None, options: list[str], fallback_index: int = 0) -> str | None:
    options = [o for o in options if has_data(o)]
    if preferred in options:
        return preferred
    return options[fallback_index] if len(options) > fallback_index else (options[0] if options else None)


def _color_columns() -> list[str]:
    return [c for c in columns_for(None, include_empty=True) if not is_multi(c)]


def _column_defs() -> list[dict]:
    defs = []
    for c in all_columns():
        d: dict = {"field": c, "headerName": label(c), "headerTooltip": tooltip(c), "minWidth": 120}
        t = dtype(c)
        d["filter"] = "agNumberColumnFilter" if t == "numeric" else "agTextColumnFilter"
        if t == "url":
            d.update(cellRenderer="ExternalLink", minWidth=100, filter=False)
        if t == "email":
            d.update(cellRenderer="EmailLink", minWidth=200)  # renderer in assets/dashAgGridComponentFunctions.js
        if c == "short_name":
            d.update(pinned="left", minWidth=180)
        if c in ("title", "abstract", "expertise"):
            d.update(minWidth=280, tooltipField=c)
        defs.append(d)
    return defs


def _placeholder(col: str | None) -> str:
    return "Contains any of… (all values)" if col and is_multi(col) else "All values"


# ----------------------------------------------------------------- dynamic filter rows
def _cat_row(index: int, param: str | None = None, values: list | None = None) -> html.Div:
    cols = columns_for("categorical", include_empty=True)
    param = param if param in cols else None
    opts = value_options(param)
    allowed = {o["value"] for o in opts}
    return html.Div(
        id={"type": "gl-catf-row", "index": index},
        className="filter-row",
        children=[
            dcc.Dropdown(
                id={"type": "gl-catf-param", "index": index},
                options=dropdown_options(cols),
                value=param,
                placeholder="Choose a category parameter…",
            ),
            dcc.Dropdown(
                id={"type": "gl-catf-vals", "index": index},
                options=opts,
                value=[v for v in (values or []) if v in allowed],
                multi=True,
                placeholder=_placeholder(param),
            ),
            html.Button(
                "✕", id={"type": "gl-catf-del", "index": index}, className="btn-icon", title="Remove this filter"
            ),
        ],
    )


def _range_config(col: str | None) -> tuple[Any, ...]:
    if not col:
        return 0, 1, [0, 1], None, None, True
    s = get_lecture_data().lectures[col].dropna().astype(float) if col in get_lecture_data().lectures else None
    if s is None or s.empty:
        return 0, 1, [0, 1], None, None, True
    lo, hi = float(np.floor(s.min())), float(np.ceil(s.max()))
    if lo == hi:
        hi = lo + 1
    step = 1 if (s % 1 == 0).all() else float(10 ** np.floor(np.log10((hi - lo) / 100)))
    return lo, hi, [lo, hi], {lo: f"{lo:g}", hi: f"{hi:g}"}, step, False


def _num_row(index: int, param: str | None = None, rng: list | None = None) -> html.Div:
    cols = columns_for("numeric", include_empty=True)
    param = param if param in cols else None
    lo, hi, val, marks, step, disabled = _range_config(param)
    if param and rng and len(rng) == 2:
        val = [max(lo, min(hi, float(rng[0]))), max(lo, min(hi, float(rng[1])))]
    return html.Div(
        id={"type": "gl-numf-row", "index": index},
        className="filter-row",
        children=[
            dcc.Dropdown(
                id={"type": "gl-numf-param", "index": index},
                options=dropdown_options(cols),
                value=param,
                placeholder="Choose a numeric parameter…",
            ),
            html.Div(
                className="range-block",
                children=dcc.RangeSlider(
                    id={"type": "gl-numf-range", "index": index},
                    min=lo,
                    max=hi,
                    value=val,
                    marks=marks,
                    step=step,
                    disabled=disabled,
                    tooltip=SLIDER_TOOLTIP,
                ),
            ),
            html.Button(
                "✕", id={"type": "gl-numf-del", "index": index}, className="btn-icon", title="Remove this filter"
            ),
        ],
    )


def _breakdown_block(index: int, by: str, split: str) -> html.Div:
    by_cols = columns_for("categorical", include_empty=True)
    split_cols = columns_for("single", include_empty=True)
    return html.Div(
        [
            html.Div(
                className="grid-2",
                children=[
                    control(
                        "Count lectures by",
                        dcc.Dropdown(
                            id={"type": "gl-brk-by", "index": index},
                            options=dropdown_options(by_cols),
                            value=_pick(by, by_cols, index),
                            clearable=False,
                            **PERSIST,
                        ),
                    ),
                    control(
                        "Split by",
                        dcc.Dropdown(
                            id={"type": "gl-brk-split", "index": index},
                            options=dropdown_options(split_cols),
                            value=split if has_data(split) else None,
                            clearable=True,
                            placeholder="No split",
                            **PERSIST,
                        ),
                    ),
                ],
            ),
            graph({"type": "gl-brk-fig", "index": index}),
        ]
    )


def layout(**_):
    size_cols = columns_for("numeric", include_empty=True)
    color_cols = _color_columns()
    data = get_lecture_data()
    n_lectures, n_people = len(data.lectures), data.lectures["lecturer_name"].nunique() if len(data.lectures) else 0

    filters = card(
        [
            html.Div(
                className="grid-2 filters-grid",
                children=[
                    html.Div(
                        [
                            html.Label("Category filters", className="control-label"),
                            html.Div(id="gl-catf-list", children=[_cat_row(0, DEFAULT_CAT_FILTER)]),
                            html.Button("+ Add category filter", id="gl-catf-add", className="btn-light"),
                        ]
                    ),
                    html.Div(
                        [
                            html.Label("Numeric filters", className="control-label"),
                            html.Div(id="gl-numf-list", children=[_num_row(0, DEFAULT_NUM_FILTER)]),
                            html.Button("+ Add numeric filter", id="gl-numf-add", className="btn-light"),
                        ]
                    ),
                ],
            ),
            html.Div(
                className="filter-footer",
                children=[
                    html.Span(id="gl-filter-count", className="muted"),
                    html.Button("Reset filters", id="gl-reset", className="btn"),
                ],
            ),
        ],
        title="Filters",
        subtitle="Filters apply to the map, the charts and the table, and are combined (AND). For parameters with "
        "several values per lecture (e.g. topics, levels, languages), a lecture matches when it has any of the "
        "selected values.",
    )

    map_card = card(
        [
            html.Div(
                className="grid-4",
                children=[
                    control(
                        "Bubble size",
                        dcc.Dropdown(
                            id="gl-size",
                            options=dropdown_options(size_cols),
                            value=_pick(MAP_DEFAULTS["size"], size_cols),
                            clearable=True,
                            placeholder="Same size",
                            **PERSIST,
                        ),
                    ),
                    control(
                        "Bubble colour",
                        dcc.Dropdown(
                            id="gl-color",
                            options=dropdown_options(color_cols),
                            value=_pick(MAP_DEFAULTS["color"], color_cols),
                            clearable=True,
                            placeholder="Single colour",
                            **PERSIST,
                        ),
                    ),
                    control(
                        "Colour scale (numeric)",
                        dcc.Dropdown(id="gl-cscale", options=COLORSCALES, value="Viridis", clearable=False, **PERSIST),
                    ),
                    control(
                        "Map background",
                        dcc.Dropdown(
                            id="gl-basemap", options=BASEMAPS, value="carto-positron", clearable=False, **PERSIST
                        ),
                    ),
                ],
            ),
            graph("gl-map"),
            html.Div(
                id="gl-selected-map",
                className="selected-panel",
                children="Click a bubble to see the lecture and how to contact the lecturer.",
            ),
        ],
        title="Map of guest lecturers",
        subtitle="Each lecture is placed at the lecturer's workplace (lectures of the same lecturer are spread "
        "slightly around it). Hover for details; scroll to zoom.",
    )

    breakdown_card = card(
        html.Div(
            className="grid-2",
            children=[_breakdown_block(i, by, split) for i, (by, split) in enumerate(BREAKDOWN_DEFAULTS)],
        ),
        title="What is offered",
        subtitle="Number of lectures per value of a parameter, optionally split by a second one. For parameters with "
        "several values per lecture (e.g. topics), a lecture is counted once for each of its values.",
    )

    table_card = card(
        [
            html.Div(
                className="table-toolbar",
                children=[
                    dcc.Input(
                        id="gl-search",
                        type="search",
                        placeholder="Search all columns…",
                        debounce=False,
                        className="search",
                        **PERSIST,
                    ),
                    html.Button("Export CSV", id="gl-export", className="btn"),
                ],
            ),
            dag.AgGrid(
                id="gl-grid",
                rowData=[],
                columnDefs=_column_defs(),
                defaultColDef=GRID_DEFAULT_COLDEF,
                dashGridOptions=GRID_OPTIONS,
                getRowId=GRID_ROW_ID,
                csvExportParams=GRID_CSV_EXPORT,
                style=GRID_STYLE,
            ),
            html.Div(
                id="gl-selected-table",
                className="selected-panel",
                children="Click a row to see the lecture and how to contact the lecturer.",
            ),
        ],
        title="All guest lectures",
        subtitle="Sort and filter each column from its header, or search across all columns. Scroll sideways for all "
        "parameters. The table shows the filtered lectures only.",
    )

    head_note = (
        f"Guest lectures on smart building technologies offered by individual lecturers: topics, length, level, "
        f"delivery and contact. {n_lectures} lecture{'s' if n_lectures != 1 else ''} by {n_people} "
        f"lecturer{'s' if n_people != 1 else ''} in the list."
        if n_lectures
        else "Guest lectures on smart building technologies. The list has no lectures yet."
    )
    return html.Div(
        [
            html.Div(
                className="page-head",
                children=[
                    html.H1("Guest lecturers"),
                    html.P(head_note),
                    html.P(
                        [
                            "How to book a lecture, how to be listed, privacy and the list of variables: see ",
                            dcc.Link("About → Guest lecturers", href="/about#guest-lecturers", className="link-strong"),
                            ".",
                        ]
                    ),
                ],
            ),
            html.Div(
                className="kpi-row",
                children=[
                    kpi("Lectures shown", "gl-kpi-n", "gl-kpi-n-sub", description=KPI_HELP["n"]),
                    kpi("Institutions", "gl-kpi-inst", "gl-kpi-inst-sub", description=KPI_HELP["inst"]),
                    kpi("Typical length", "gl-kpi-length", "gl-kpi-length-sub", description=KPI_HELP["length"]),
                    kpi("Languages", "gl-kpi-lang", "gl-kpi-lang-sub", description=KPI_HELP["lang"]),
                ],
            ),
            filters,
            map_card,
            breakdown_card,
            table_card,
            dcc.Store(id="gl-ids"),
            dcc.Store(id="gl-init", data=True),  # fires once when the page is opened -> restores the filter rows
        ]
    )


# ----------------------------------------------------------------- callbacks: filter rows
def _edit_rows(row_ids, make_row):
    """Shared add/remove logic for the two filter lists (keeps at least one row)."""
    trig = ctx.triggered_id
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return no_update
    indices = [r["index"] for r in row_ids]
    p = Patch()
    if isinstance(trig, str):
        p.append(make_row(max(indices, default=-1) + 1))
        return p
    if len(indices) <= 1 or trig["index"] not in indices:
        return no_update
    del p[indices.index(trig["index"])]
    return p


@callback(
    Output("gl-catf-list", "children"),
    Input("gl-catf-add", "n_clicks"),
    Input({"type": "gl-catf-del", "index": ALL}, "n_clicks"),
    State({"type": "gl-catf-row", "index": ALL}, "id"),
    prevent_initial_call=True,
)
def _edit_cat_filters(_add, _dels, row_ids):
    return _edit_rows(row_ids, _cat_row)


@callback(
    Output("gl-numf-list", "children"),
    Input("gl-numf-add", "n_clicks"),
    Input({"type": "gl-numf-del", "index": ALL}, "n_clicks"),
    State({"type": "gl-numf-row", "index": ALL}, "id"),
    prevent_initial_call=True,
)
def _edit_num_filters(_add, _dels, row_ids):
    return _edit_rows(row_ids, _num_row)


@callback(Output({"type": "gl-catf-del", "index": ALL}, "style"), Input({"type": "gl-catf-row", "index": ALL}, "id"))
def _cat_del_visibility(row_ids):
    return [HIDDEN if len(row_ids) <= 1 else {} for _ in row_ids]


@callback(Output({"type": "gl-numf-del", "index": ALL}, "style"), Input({"type": "gl-numf-row", "index": ALL}, "id"))
def _num_del_visibility(row_ids):
    return [HIDDEN if len(row_ids) <= 1 else {} for _ in row_ids]


@callback(
    Output({"type": "gl-catf-vals", "index": MATCH}, "options"),
    Output({"type": "gl-catf-vals", "index": MATCH}, "value"),
    Output({"type": "gl-catf-vals", "index": MATCH}, "placeholder"),
    Input({"type": "gl-catf-param", "index": MATCH}, "value"),
    prevent_initial_call=True,
)
def _cat_options(col):
    return value_options(col), [], _placeholder(col)


@callback(
    Output({"type": "gl-numf-range", "index": MATCH}, "min"),
    Output({"type": "gl-numf-range", "index": MATCH}, "max"),
    Output({"type": "gl-numf-range", "index": MATCH}, "value"),
    Output({"type": "gl-numf-range", "index": MATCH}, "marks"),
    Output({"type": "gl-numf-range", "index": MATCH}, "step"),
    Output({"type": "gl-numf-range", "index": MATCH}, "disabled"),
    Input({"type": "gl-numf-param", "index": MATCH}, "value"),
    prevent_initial_call=True,
)
def _cfg_range(col):
    return _range_config(col)


@callback(
    Output("gl-catf-list", "children", allow_duplicate=True),
    Output("gl-numf-list", "children", allow_duplicate=True),
    Output("gl-search", "value"),
    Input("gl-reset", "n_clicks"),
    prevent_initial_call=True,
)
def _reset(n):
    base = (n or 0) * 1000  # fresh ids so no stale component state is reused
    return [_cat_row(base, DEFAULT_CAT_FILTER)], [_num_row(base, DEFAULT_NUM_FILTER)], ""


# ----------------------------------------------------------------- callbacks: filter memory (per browser tab)
RESTORED_BASE = 100


@callback(
    Output("gl-catf-list", "children", allow_duplicate=True),
    Output("gl-numf-list", "children", allow_duplicate=True),
    Input("gl-init", "data"),
    State("mem-gl-filters", "data"),
    prevent_initial_call="initial_duplicate",
)
def _restore_filters(_, memory):
    """When the page opens, rebuild the filter rows saved in this tab's session memory (store in app.py)."""
    if not memory:
        return no_update, no_update
    cat_rows = [_cat_row(RESTORED_BASE + i, p, v) for i, (p, v) in enumerate(memory.get("cat") or [])]
    num_rows = [_num_row(RESTORED_BASE + i, p, r) for i, (p, r) in enumerate(memory.get("num") or [])]
    return (cat_rows or [_cat_row(RESTORED_BASE, DEFAULT_CAT_FILTER)]), (
        num_rows or [_num_row(RESTORED_BASE, DEFAULT_NUM_FILTER)]
    )


@callback(
    Output("mem-gl-filters", "data"),
    Input({"type": "gl-catf-param", "index": ALL}, "value"),
    Input({"type": "gl-catf-vals", "index": ALL}, "value"),
    Input({"type": "gl-numf-param", "index": ALL}, "value"),
    Input({"type": "gl-numf-range", "index": ALL}, "value"),
    Input("gl-catf-list", "children"),
    Input("gl-numf-list", "children"),
    prevent_initial_call=True,
)
def _save_filters(cat_params, cat_vals, num_params, num_ranges, _cat_children, _num_children):
    return {
        "cat": [[p, v or []] for p, v in zip(cat_params, cat_vals)],
        "num": [[p, r if p else None] for p, r in zip(num_params, num_ranges)],
    }


@callback(
    Output("gl-ids", "data"),
    Output("gl-filter-count", "children"),
    Input({"type": "gl-catf-param", "index": ALL}, "value"),
    Input({"type": "gl-catf-vals", "index": ALL}, "value"),
    Input({"type": "gl-numf-param", "index": ALL}, "value"),
    Input({"type": "gl-numf-range", "index": ALL}, "value"),
)
def _filter(cat_params, cat_vals, num_params, num_ranges):
    c = get_lecture_data().lectures
    m = pd.Series(True, index=c.index)
    n_active = 0
    for col, vals in zip(cat_params, cat_vals):
        if col and vals and col in c.columns:
            m &= match_values(c, col, vals)
            n_active += 1
    for col, rng in zip(num_params, num_ranges):
        if col and rng and col in c.columns:
            lo, hi = _range_config(col)[:2]
            if rng[0] <= lo and rng[1] >= hi:
                continue  # full range: lectures without a value stay visible
            m &= c[col].astype(float).between(rng[0] - 1e-9, rng[1] + 1e-9)
            n_active += 1
    ids = c.loc[m, ID].tolist() if ID in c.columns else []
    return ids, f"{len(ids)} of {len(c)} lectures match · {n_active} active filter(s)"


# ----------------------------------------------------------------- callbacks: views
def _subset(ids) -> pd.DataFrame:
    c = get_lecture_data().lectures
    return c if ids is None else c[c[ID].isin(ids)]


def _nunique(d: pd.DataFrame, col: str) -> int:
    return int(d[col].nunique()) if col in d.columns else 0


@callback(
    Output("gl-kpi-n", "children"),
    Output("gl-kpi-n-sub", "children"),
    Output("gl-kpi-inst", "children"),
    Output("gl-kpi-inst-sub", "children"),
    Output("gl-kpi-length", "children"),
    Output("gl-kpi-length-sub", "children"),
    Output("gl-kpi-lang", "children"),
    Output("gl-kpi-lang-sub", "children"),
    Input("gl-ids", "data"),
)
def _kpis(ids):
    d = _subset(ids)
    people = _nunique(d, "lecturer_name")
    countries = ", ".join(sorted(d["country"].dropna().unique())) if "country" in d.columns else ""
    length = d["length_minutes"].dropna() if "length_minutes" in d.columns else pd.Series(dtype=float)
    if len(length):
        length_val = f"{length.median():.0f} min"
        length_sub = f"from {length.min():.0f} to {length.max():.0f} min"
    else:
        length_val, length_sub = "–", "no length data for these lectures"
    langs = explode(d, "language").value_counts() if "language" in d.columns else pd.Series(dtype=int)
    if len(langs):
        shown = ", ".join(f"{lang} ({n})" for lang, n in langs.head(MAX_LANGS_LISTED).items())
        more = len(langs) - MAX_LANGS_LISTED
        lang_val, lang_sub = f"{len(langs)}", shown + (f" + {more} more" if more > 0 else "")
    else:
        lang_val, lang_sub = "–", "no language data for these lectures"
    return (
        f"{len(d)}",
        f"by {people} lecturer{'s' if people != 1 else ''}",
        f"{_nunique(d, 'institution')}",
        countries or "–",
        length_val,
        length_sub,
        lang_val,
        lang_sub,
    )


@callback(
    Output("gl-map", "figure"),
    Input("gl-ids", "data"),
    Input("gl-size", "value"),
    Input("gl-color", "value"),
    Input("gl-basemap", "value"),
    Input("gl-cscale", "value"),
)
def _map(ids, size_col, color_col, basemap, cscale):
    return map_figure(_subset(ids), size_col, color_col, basemap=basemap, colorscale=cscale)


@callback(
    Output({"type": "gl-brk-fig", "index": MATCH}, "figure"),
    Input({"type": "gl-brk-by", "index": MATCH}, "value"),
    Input({"type": "gl-brk-split", "index": MATCH}, "value"),
    Input("gl-ids", "data"),
)
def _breakdown(by, split, ids):
    return count_bars(_subset(ids), by, split)


@callback(Output("gl-grid", "rowData"), Input("gl-ids", "data"))
def _table(ids):
    d = _subset(ids)
    d = d[[c for c in all_columns() if c in d.columns]]  # administrative columns (consent) are not sent
    return d.astype(object).where(d.notna(), None).to_dict("records")


@callback(Output("gl-grid", "dashGridOptions"), Input("gl-search", "value"))
def _search(text):
    p = Patch()
    p["quickFilterText"] = text or ""
    return p


@callback(Output("gl-grid", "exportDataAsCsv"), Input("gl-export", "n_clicks"), prevent_initial_call=True)
def _export(_):
    return True


# ----------------------------------------------------------------- callbacks: details of a lecture
def lecture_details(ids: list[str]) -> html.Div | str:
    """Cards with the lecture(s) and the lecturer's contact."""
    d = get_lectures(ids)
    if d.empty:
        return "No lecture selected."
    items: list[Component] = []
    for r in d.to_dict("records"):
        who: list[Component] = [html.B(r.get("lecturer_name") or "Unknown lecturer")]
        role = ", ".join(r[k] for k in ("position", "institution", "city", "country") if isinstance(r.get(k), str))
        if role:
            who.append(html.Span(f" — {role}", className="muted"))
        parts: list[Any] = []  # missing values are NaN (not str), so test the type
        if isinstance(r.get("email"), str):
            parts.append(["E-mail: ", html.A(r["email"], href=f"mailto:{r['email']}", className="link-strong")])
        if isinstance(r.get("profile_url"), str):
            parts.append([ext_link("Profile page ↗", r["profile_url"], "link-strong")])
        if isinstance(r.get("materials_url"), str):
            parts.append([ext_link("Lecture page ↗", r["materials_url"], "link-strong")])
        contact: list[Any] = [x for i, p in enumerate(parts) for x in ([" · "] if i else []) + p]
        rows = [
            html.Tr([html.Th(label(c, with_unit=False)), html.Td(fmt(c, r.get(c)))])
            for c in DETAIL_COLS
            if c in r and r.get(c) is not None and not (isinstance(r.get(c), float) and np.isnan(r.get(c)))
        ]
        items.append(
            html.Div(
                [
                    html.H4(r.get("title") or r[ID]),
                    html.P(who),
                    html.P(contact) if contact else None,
                    html.Table(rows, className="info-table"),
                ],
                className="lecture-detail",
            )
        )
    return html.Div(items)


@callback(Output("gl-selected-map", "children"), Input("gl-map", "clickData"), prevent_initial_call=True)
def _select_map(click):
    try:
        custom = click["points"][0]["customdata"]
    except (TypeError, KeyError, IndexError):
        return no_update
    if isinstance(custom, list):
        custom = custom[0]
    return lecture_details([str(custom)])


@callback(Output("gl-selected-table", "children"), Input("gl-grid", "selectedRows"), prevent_initial_call=True)
def _select_table(rows):
    ids = [r[ID] for r in (rows or []) if isinstance(r, dict) and r.get(ID)]
    return lecture_details(ids) if ids else "Click a row to see the lecture and how to contact the lecturer."
