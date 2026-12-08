"""Data access layer of the 'Guest lecturers' page (a separate dataset from the education offers).

Reads data/guest_lectures_dataset.xlsx. The workbook is re-read automatically when the file changes on disk
(edit the Excel file and refresh the browser, no restart needed).

Sheets: 'lectures' (one row per guest lecture), 'lecturers' (one row per person), 'data_dictionary' (label, unit,
group, dtype, description, hover flag and sheet of every column) and 'vocabulary' (harmonised values).
The app works on one table: every lecture joined with its lecturer. Lecturers without consent to publication
(consent_publication other than 'Yes') are left out, together with their lectures.

dtype values: numeric, categorical, multi (several values separated by ';'), text, url, email, date — as in
components/data.py, plus 'email' (shown as a mail link).
Shared, dataset-independent helpers (text cleaning, multi-value split, region) are imported from components.data.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from components.data import _as_text, _region, hover_label, split_multi

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "guest_lectures_dataset.xlsx"

ID = "lecture_id"
PERSON_ID = "lecturer_id"
CONSENT = "consent_publication"
FILTER_DTYPES = ("categorical", "multi")
VOCAB_ALIASES = {"main_topic": "topics"}  # columns that share another column's vocabulary
# Administrative columns: kept in the Excel file, never shown in the page (dropdowns, table, pop-ups)
INTERNAL = {PERSON_ID, CONSENT, "consent_date"}
DICT_COLUMNS = ["column", "label", "unit", "group", "dtype", "description", "hover", "sheet"]


@dataclass
class LectureDataset:
    lectures: pd.DataFrame  # one row per published lecture, joined with its lecturer
    dictionary: pd.DataFrame
    vocabulary: pd.DataFrame
    mtime: float


_cache: LectureDataset | None = None


def _clean(df: pd.DataFrame, d: pd.DataFrame, key: str) -> pd.DataFrame:
    """Ids and text cleaned, numbers as floats, rows without key dropped."""
    df = df.copy()
    if key not in df.columns:
        df[key] = pd.Series(dtype=object)
    dtypes = dict(zip(d["column"], d["dtype"]))
    for col in df.columns:
        if dtypes.get(col) == "numeric":
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
        else:
            df[col] = df[col].map(_as_text).astype(object)
    return df[df[key].notna()].reset_index(drop=True)


def join_published(lectures: pd.DataFrame, lecturers: pd.DataFrame) -> pd.DataFrame:
    """Lectures joined with their lecturer; lecturers without consent (and their lectures) are left out."""
    if CONSENT in lecturers.columns:
        lecturers = lecturers[lecturers[CONSENT].astype(str).str.strip().str.lower() == "yes"]
    lecturers = lecturers.drop_duplicates(PERSON_ID)
    shared = [c for c in lecturers.columns if c in lectures.columns and c != PERSON_ID]
    joined = lectures.drop(columns=shared).merge(lecturers, on=PERSON_ID, how="inner")
    if "short_name" not in joined.columns:
        joined["short_name"] = None
    joined["short_name"] = joined["short_name"].fillna(joined[ID]) if ID in joined.columns else joined["short_name"]
    if "country" in joined.columns:
        if "region" not in joined.columns:
            joined["region"] = None
        joined["region"] = joined["region"].fillna(joined["country"].map(_region))
    return joined.reset_index(drop=True)


def get_lecture_data() -> LectureDataset:
    """Return the guest-lecture dataset, reloading it if the Excel file was modified."""
    global _cache
    mtime = DATA_FILE.stat().st_mtime
    if _cache is None or _cache.mtime != mtime:
        sheets = pd.read_excel(DATA_FILE, sheet_name=None)
        d = sheets.get("data_dictionary", pd.DataFrame(columns=DICT_COLUMNS))
        d = d[d["column"].notna()].fillna("").copy()
        d["dtype"] = d["dtype"].astype(str).str.strip().str.lower()
        lectures = _clean(sheets.get("lectures", pd.DataFrame(columns=[ID, PERSON_ID])), d, ID)
        people = _clean(sheets.get("lecturers", pd.DataFrame(columns=[PERSON_ID])), d, PERSON_ID)
        joined = join_published(lectures, people)
        d = d[d["column"].isin(joined.columns)].reset_index(drop=True)
        v = sheets.get("vocabulary", pd.DataFrame(columns=["column", "value", "description"]))
        v = v[v["column"].notna() & v["value"].notna()].fillna("").copy()
        v["value"] = v["value"].map(_as_text)
        _cache = LectureDataset(lectures=joined, dictionary=d, vocabulary=v.reset_index(drop=True), mtime=mtime)
    return _cache


# ----------------------------------------------------------------- dictionary helpers
def _meta(col: str) -> dict:
    d = get_lecture_data().dictionary
    row = d[d["column"] == col]
    return row.iloc[0].to_dict() if len(row) else {"column": col, "label": col, "unit": "", "group": "", "dtype": ""}


def label(col: str, with_unit: bool = True) -> str:
    m = _meta(col)
    lab = m.get("label") or col
    u = m.get("unit") or ""
    return f"{lab} [{u}]" if with_unit and u else lab


def unit(col: str) -> str:
    return _meta(col).get("unit") or ""


def description(col: str) -> str:
    return str(_meta(col).get("description") or "").strip()


def dtype(col: str) -> str:
    t = str(_meta(col).get("dtype") or "").strip().lower()
    if t:
        return t
    c = get_lecture_data().lectures
    return "numeric" if col in c.columns and pd.api.types.is_numeric_dtype(c[col]) else "text"


def is_numeric(col: str) -> bool:
    return dtype(col) == "numeric"


def is_multi(col: str) -> bool:
    return dtype(col) == "multi"


def tooltip(col: str) -> str:
    """Hover text for a parameter: label, unit, description and data coverage."""
    lines = [label(col)]
    if description(col):
        lines.append(description(col))
    c = get_lecture_data().lectures
    if col in c.columns:
        lines.append(f"Values available for {int(c[col].notna().sum())} of {len(c)} lectures.")
    return "\n".join(lines)


def has_data(col: str) -> bool:
    c = get_lecture_data().lectures
    return col in c.columns and bool(c[col].notna().any())


def all_columns() -> list[str]:
    """Columns shown in the page: data-dictionary order first, then undocumented ones (administrative excluded)."""
    data = get_lecture_data()
    cols = [c for c in data.dictionary["column"] if c in data.lectures.columns]
    cols += [c for c in data.lectures.columns if c not in cols]
    return [c for c in cols if c not in INTERNAL]


def columns_for(kind: str | None = None, include_empty: bool = False, hover: bool = False) -> list[str]:
    """Parameters for dropdowns by dtype: kind='numeric', 'categorical' (incl. multi), 'single' (categorical
    only) or None (all three). hover=True returns the columns flagged 'Y' in the dictionary's hover column."""
    if hover:
        d = get_lecture_data().dictionary
        return [c for c in d.loc[d["hover"].astype(str).str.upper().str.strip() == "Y", "column"] if c not in INTERNAL]
    accepted = {
        "numeric": ("numeric",),
        "categorical": FILTER_DTYPES,
        "single": ("categorical",),
        None: ("numeric", *FILTER_DTYPES),
    }[kind]
    skip = {"latitude", "longitude"}  # coordinates are not meaningful filters or chart parameters
    return [c for c in all_columns() if c not in skip and dtype(c) in accepted and (include_empty or has_data(c))]


def dropdown_options(cols: list[str]) -> list[Any]:
    """Dropdown options 'Group · Label' with the description on hover (empty parameters disabled)."""
    opts = []
    for c in cols:
        grp = _meta(c).get("group") or ""
        text = f"{grp} · {label(c)}" if grp else label(c)
        empty = not has_data(c)
        if empty:
            text += " (no data yet)"
        opts.append({"label": hover_label(text, tooltip(c)), "value": c, "search": f"{text} {c}", "disabled": empty})
    return opts


# ----------------------------------------------------------------- vocabulary and values
def vocabulary(col: str) -> pd.DataFrame:
    v = get_lecture_data().vocabulary
    return v[v["column"] == VOCAB_ALIASES.get(col, col)][["value", "description"]].reset_index(drop=True)


def value_description(col: str, value: str) -> str:
    v = vocabulary(col)
    row = v[v["value"] == value]
    return str(row.iloc[0]["description"]) if len(row) else ""


def explode(df: pd.DataFrame, col: str) -> pd.Series:
    """One entry per (lecture, value): multi-valued cells are split; index = row index of df."""
    s = df[col].dropna()
    if is_multi(col):
        s = s.map(split_multi).explode().dropna()
    return s.astype(str)


def value_counts(df: pd.DataFrame, col: str) -> pd.Series:
    """Number of lectures per value, vocabulary order first, then by decreasing count."""
    counts = explode(df, col).value_counts()
    order = [v for v in vocabulary(col)["value"] if v in counts.index]
    return counts.reindex(order + [v for v in counts.index if v not in order])


def value_options(col: str | None) -> list[Any]:
    """Options of a category filter: values found in the data, with counts and descriptions on hover."""
    if not col:
        return []
    opts = []
    for val, n in value_counts(get_lecture_data().lectures, col).items():
        desc = value_description(col, str(val))
        opts.append(
            {"label": hover_label(f"{val} ({n})", f"{val}\n{desc}" if desc else str(val)), "value": val, "search": val}
        )
    return opts


def match_values(df: pd.DataFrame, col: str, values: list[str]) -> pd.Series:
    """Boolean mask: lectures whose value is one of `values` (multi-valued: contains any of them)."""
    if is_multi(col):
        wanted = set(values)
        return df[col].map(lambda v: bool(wanted.intersection(split_multi(v))))
    return df[col].astype(str).isin(values) & df[col].notna()


def fmt(col: str, value) -> str:
    """Human-readable value with its unit ('n/a' when missing)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    if isinstance(value, (int, float)):
        u = unit(col)
        if u == "°":
            return f"{value:.5f}°"
        num = f"{int(value)}" if float(value).is_integer() else f"{value:.2f}".rstrip("0").rstrip(".")
        return f"{num} {u}" if u else num
    if is_multi(col):
        return ", ".join(split_multi(value))
    return str(value)


def get_lectures(ids: list[str]) -> pd.DataFrame:
    """Rows of the given lectures, in the order of `ids` (unknown ids skipped)."""
    c = get_lecture_data().lectures
    known = [i for i in ids if i in set(c[ID])]
    return c.set_index(ID).loc[known].reset_index() if known else c.iloc[0:0]
