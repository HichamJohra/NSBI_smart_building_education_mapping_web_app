"""Guest-lecture dataset (data/guest_lectures_dataset.xlsx) and the 'Guest lecturers' page."""

from __future__ import annotations

import json
import re
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import pytest

from components.lectures_data import (
    CONSENT,
    DATA_FILE,
    ID,
    PERSON_ID,
    VOCAB_ALIASES,
    explode,
    get_lecture_data,
    join_published,
    split_multi,
)

SHEETS = ["README", "lectures", "lecturers", "data_dictionary", "vocabulary"]
# length, level and delivery may be unknown for a new entry (validation status "Incomplete")
REQUIRED_LECTURE = [ID, PERSON_ID, "title", "topics", "status"]
# e-mail may be missing until the lecturer gives it (the profile page is then the contact)
REQUIRED_PERSON = [PERSON_ID, "lecturer_name", "institution", "city", "country", "latitude", "longitude"]
DTYPES = {"text", "categorical", "multi", "numeric", "url", "email", "date"}
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


@pytest.fixture(scope="module")
def sheets() -> dict[str, pd.DataFrame]:
    return pd.read_excel(DATA_FILE, sheet_name=None)


@pytest.fixture(scope="module")
def lectures() -> pd.DataFrame:
    return get_lecture_data().lectures


@pytest.fixture(scope="module")
def ids(dash_app: Any) -> list[str]:
    return list(get_lecture_data().lectures[ID])


# ----------------------------------------------------------------- dataset
def test_workbook_has_all_sheets(sheets: dict[str, pd.DataFrame]) -> None:
    assert set(SHEETS) <= set(sheets)


def test_ids_unique_and_linked(sheets: dict[str, pd.DataFrame]) -> None:
    lec, ppl = sheets["lectures"], sheets["lecturers"]
    assert lec[ID].notna().all()
    assert lec[ID].is_unique
    assert ppl[PERSON_ID].notna().all()
    assert ppl[PERSON_ID].is_unique
    unknown = set(lec[PERSON_ID].dropna()) - set(ppl[PERSON_ID])
    assert not unknown, f"lectures with an unknown lecturer_id: {sorted(unknown)}"


def test_required_fields(sheets: dict[str, pd.DataFrame]) -> None:
    for sheet, cols, key in (("lectures", REQUIRED_LECTURE, ID), ("lecturers", REQUIRED_PERSON, PERSON_ID)):
        df = sheets[sheet]
        for col in cols:
            missing = df.loc[df[col].isna(), key].tolist()
            assert not missing, f"{sheet}.{col} is empty for {missing}"


def test_dictionary_covers_both_sheets(sheets: dict[str, pd.DataFrame]) -> None:
    d = sheets["data_dictionary"].dropna(subset=["column"])
    stored = (set(sheets["lectures"].columns) | set(sheets["lecturers"].columns)) - {PERSON_ID}
    described = set(d["column"])
    assert not stored - described, f"columns without a data_dictionary row: {sorted(stored - described)}"
    assert set(d["dtype"].str.strip().str.lower()) <= DTYPES
    assert d["description"].notna().all()
    for sheet in ("lectures", "lecturers"):
        listed = set(d.loc[d["sheet"] == sheet, "column"]) - {"region"}  # region is computed when empty
        missing = listed - set(sheets[sheet].columns)
        assert not missing, f"dictionary columns missing in sheet {sheet}: {sorted(missing)}"


def test_values_in_vocabulary(lectures: pd.DataFrame) -> None:
    data = get_lecture_data()
    vocab = data.vocabulary
    for col in sorted((set(vocab["column"]) | set(VOCAB_ALIASES)) & set(lectures.columns)):
        allowed = set(vocab.loc[vocab["column"] == VOCAB_ALIASES.get(col, col), "value"])
        unknown = set(explode(lectures, col)) - allowed
        assert not unknown, f"{col}: values not in the vocabulary sheet: {sorted(unknown)}"


def test_main_topic_is_one_of_the_topics(lectures: pd.DataFrame) -> None:
    for _, r in lectures.dropna(subset=["main_topic"]).iterrows():
        assert r["main_topic"] in split_multi(r["topics"]), r[ID]


def test_contacts_and_links(sheets: dict[str, pd.DataFrame]) -> None:
    ppl = sheets["lecturers"]
    bad = [e for e in ppl["email"].dropna() if not EMAIL.match(str(e).strip())]
    assert not bad, f"invalid e-mail addresses: {bad}"
    for sheet, col in (("lecturers", "profile_url"), ("lectures", "materials_url")):
        values = sheets[sheet][col].dropna().astype(str)
        assert values.str.match(r"https?://").all(), f"{sheet}.{col}: not a web link"


def test_numbers_and_dates(sheets: dict[str, pd.DataFrame]) -> None:
    lec, ppl = sheets["lectures"], sheets["lecturers"]
    assert lec["length_minutes"].dropna().between(5, 24 * 60).all()
    assert ppl["latitude"].between(-90, 90).all()
    assert ppl["longitude"].between(-180, 180).all()
    for df, col in ((lec, "last_updated"), (ppl, "consent_date")):
        values = df[col].dropna()
        assert pd.to_datetime(values.astype(str), errors="coerce", format="%Y-%m-%d").notna().all(), col


def test_every_published_lecturer_gave_consent(sheets: dict[str, pd.DataFrame], lectures: pd.DataFrame) -> None:
    ppl = sheets["lecturers"].set_index(PERSON_ID)
    for pid in lectures[PERSON_ID].unique():
        assert str(ppl.loc[pid, CONSENT]).strip() == "Yes"
        assert pd.notna(ppl.loc[pid, "consent_date"]), f"{pid}: consent date missing"


def test_lecturers_without_consent_are_hidden() -> None:
    lec = pd.DataFrame({ID: ["GL-1", "GL-2"], PERSON_ID: ["P1", "P2"], "title": ["a", "b"]})
    ppl = pd.DataFrame({PERSON_ID: ["P1", "P2"], "lecturer_name": ["A", "B"], CONSENT: ["Yes", "No"]})
    assert join_published(lec, ppl)[ID].tolist() == ["GL-1"]


# ----------------------------------------------------------------- page
def test_layout_builds(dash_app: Any) -> None:
    from pages import guest_lecturers

    assert guest_lecturers.layout() is not None


def test_filter_without_filters_returns_all(ids: list[str]) -> None:
    from pages import guest_lecturers as gl

    selected, text = gl._filter([], [], [], [])
    assert selected == ids
    assert text.startswith(f"{len(ids)} of {len(ids)}")


def test_multi_valued_filter(ids: list[str], lectures: pd.DataFrame) -> None:
    from pages import guest_lecturers as gl

    topic = explode(lectures, "topics").mode()[0]
    selected, _ = gl._filter(["topics"], [[topic]], [], [])
    assert selected
    assert all(topic in lectures.set_index(ID).loc[i, "topics"] for i in selected)


def test_numeric_filter(ids: list[str], lectures: pd.DataFrame) -> None:
    from pages import guest_lecturers as gl

    shortest = float(lectures["length_minutes"].min())
    selected, _ = gl._filter([], [], ["length_minutes"], [[shortest, shortest]])
    assert selected == lectures.loc[lectures["length_minutes"] == shortest, ID].tolist()


def test_table_rows_are_json_without_personal_admin_columns(ids: list[str]) -> None:
    from pages import guest_lecturers as gl

    rows = gl._table(ids)
    assert len(rows) == len(ids)
    json.dumps(rows, allow_nan=False)
    assert all(CONSENT not in r and "consent_date" not in r for r in rows)


def test_kpis(ids: list[str]) -> None:
    from pages import guest_lecturers as gl

    n, *_, n_lang, lang_sub = gl._kpis(ids)
    assert n == str(len(ids))
    counts = explode(get_lecture_data().lectures, "language").value_counts()
    assert n_lang == str(len(counts))
    assert all(lang in lang_sub for lang in counts.index[: gl.MAX_LANGS_LISTED])


def test_map_and_charts(ids: list[str]) -> None:
    from pages import guest_lecturers as gl

    fig = gl._map(ids, gl.MAP_DEFAULTS["size"], gl.MAP_DEFAULTS["color"], "carto-positron", "Viridis")
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0
    for by, split in gl.BREAKDOWN_DEFAULTS:
        assert isinstance(gl._breakdown(by, split, ids), go.Figure)
    assert isinstance(gl._map([], None, None, "carto-positron", "Viridis"), go.Figure)


def test_details_show_contact(ids: list[str]) -> None:
    from pages import guest_lecturers as gl

    with_mail = get_lecture_data().lectures.dropna(subset=["email"])[ID].tolist()
    details = str(gl.lecture_details(with_mail[:1]))
    assert "mailto:" in details
    without_mail = get_lecture_data().lectures[lambda d: d["email"].isna()][ID].tolist()
    if without_mail:
        assert "No lecture selected" not in str(gl.lecture_details(without_mail[:1]))
    assert "No lecture selected" in str(gl.lecture_details([]))


def test_about_page_has_three_sections(dash_app: Any) -> None:
    from pages import about, guest_lecturers

    text = str(about.layout())
    for anchor in ("general", "education-offers", "guest-lecturers"):
        assert anchor in text
    assert "/about#guest-lecturers" in str(guest_lecturers.layout())
