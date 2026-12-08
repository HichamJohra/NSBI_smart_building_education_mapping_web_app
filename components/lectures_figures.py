"""Plotly figures of the 'Guest lecturers' page (pure functions: DataFrame in -> go.Figure out).

Same look as components/figures.py (colours, bubble spreading, auto zoom, bar charts), but driven by the
guest-lecture dataset (components/lectures_data.py). The dataset-independent helpers are imported from
components.figures, which stays unchanged.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from components.figures import (
    ACCENT,
    GRID,
    NA_GREY,
    PALETTE,
    _auto_view,
    _scaled_sizes,
    _shorten,
    _spread,
    empty_figure,
)
from components.lectures_data import (
    ID,
    columns_for,
    explode,
    fmt,
    get_lecture_data,
    is_numeric,
    label,
    value_counts,
    vocabulary,
)


def category_colors(col: str) -> dict[str, str]:
    """Stable colour per value (vocabulary order, then other values of the whole dataset)."""
    values = list(vocabulary(col)["value"])
    c = get_lecture_data().lectures
    if col in c.columns:
        values += sorted(v for v in explode(c, col).unique() if v not in values)
    colors = {v: PALETTE[i % len(PALETTE)] for i, v in enumerate(values)}
    colors["n/a"] = NA_GREY
    return colors


def hover_text(df: pd.DataFrame, extra_cols: list[str | None]) -> list[str]:
    """Hover text of each lecture: short name, title, the 'hover' columns of the dictionary and extra columns."""
    cols: list[str] = []
    for c in [*columns_for(hover=True), *(c for c in extra_cols if c)]:
        if c not in cols and c not in ("short_name", "title") and c in df.columns:
            cols.append(c)
    texts = []
    for r in df.to_dict("records"):
        lines = [f"<b>{r['short_name']}</b>"]
        if r.get("title"):
            lines.append(f"<i>{_shorten(r['title'])}</i>")
        lines += [f"{label(c, with_unit=False)}: {fmt(c, r.get(c))}" for c in cols]
        texts.append("<br>".join(lines))
    return texts


def map_figure(
    df: pd.DataFrame,
    size_col: str | None,
    color_col: str | None,
    basemap: str = "carto-positron",
    colorscale: str = "Viridis",
    height: int = 560,
) -> go.Figure:
    """One bubble per lecture at the lecturer's workplace (lectures at the same place are spread slightly
    around it). customdata holds the lecture id."""
    df = df.dropna(subset=["latitude", "longitude"]) if {"latitude", "longitude"} <= set(df.columns) else df.iloc[0:0]
    if df.empty:
        return empty_figure(
            "No lectures to show: no lecture matches the filters."
            if len(get_lecture_data().lectures)
            else "The dataset has no lectures yet.",
            height,
        )
    lat, lon = _spread(df["latitude"].to_numpy(), df["longitude"].to_numpy())
    sizes = _scaled_sizes(df[size_col]) if size_col else np.full(len(df), 15.0)
    texts = np.array(hover_text(df, [size_col, color_col]), dtype=object)
    custom = df[ID].to_numpy(object)
    fig = go.Figure()

    def add(mask, marker, name, showlegend=True):
        fig.add_trace(
            go.Scattermap(
                lat=lat[mask],
                lon=lon[mask],
                customdata=custom[mask],
                hovertext=texts[mask],
                hovertemplate="%{hovertext}<extra></extra>",
                mode="markers",
                marker=marker,
                name=name,
                showlegend=showlegend,
            )
        )

    if color_col and is_numeric(color_col):
        vals = pd.to_numeric(df[color_col], errors="coerce").to_numpy(float)
        has = ~np.isnan(vals)
        if has.any():
            colorbar = dict(title=dict(text=f"<b>{label(color_col)}</b>", side="right"), thickness=14)
            marker = dict(size=sizes[has], color=vals[has], colorscale=colorscale, opacity=0.85, colorbar=colorbar)
            add(has, marker, label(color_col, with_unit=False), showlegend=False)
        if (~has).any():
            add(~has, dict(size=sizes[~has], color=NA_GREY, opacity=0.8), "n/a")
    elif color_col:
        groups = df[color_col].fillna("n/a").astype(str).to_numpy()
        palette = category_colors(color_col)
        for g in [v for v in palette if v in set(groups)] + sorted(set(groups) - set(palette)):
            m = groups == g
            add(m, dict(size=sizes[m], color=palette.get(g, NA_GREY), opacity=0.85), g)
    else:
        add(np.ones(len(lat), bool), dict(size=sizes, color=ACCENT, opacity=0.8), "Lectures", showlegend=False)
    center, zoom = _auto_view(lat, lon)
    fig.update_layout(
        map=dict(style=basemap, center=center, zoom=min(zoom, 9)),
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        legend=dict(
            title=dict(text=label(color_col, with_unit=False) if color_col else ""),
            bgcolor="rgba(255,255,255,0.85)",
            x=0.01,
            y=0.99,
            xanchor="left",
            yanchor="top",
        ),
        uirevision=f"{size_col}-{color_col}",  # keep zoom when only the filters change
    )
    return fig


def count_bars(df: pd.DataFrame, by: str | None, split: str | None = None) -> go.Figure:
    """Horizontal bars: number of lectures per value of `by` (multi-valued: once per value), optionally stacked
    by a single-valued column `split`."""
    if not by:
        return empty_figure("Choose a parameter", 300)
    long = explode(df, by) if by in df.columns else pd.Series(dtype=str)
    if long.empty:
        return empty_figure("No values for the lectures shown", 300)
    order = list(value_counts(df, by).index)
    height = max(260, 30 * len(order) + 110)
    fig = go.Figure()
    if split and split != by and split in df.columns:
        groups = df[split].reindex(long.index).fillna("n/a").astype(str)
        table = pd.crosstab(long.to_numpy(), groups.to_numpy())
        palette = category_colors(split)
        for g in [v for v in palette if v in table.columns] + [v for v in table.columns if v not in palette]:
            fig.add_trace(
                go.Bar(
                    y=order,
                    x=table[g].reindex(order).fillna(0),
                    name=g,
                    orientation="h",
                    marker_color=palette.get(g, NA_GREY),
                    hovertemplate=f"%{{y}}<br>{g}: %{{x}} lectures<extra></extra>",
                )
            )
        fig.update_layout(
            barmode="stack",
            legend=dict(title=dict(text=label(split, with_unit=False)), orientation="h", y=-0.12 - 60 / height, x=0),
        )
        height += 60
    else:
        counts = long.value_counts().reindex(order)
        fig.add_trace(
            go.Bar(
                y=order,
                x=counts,
                orientation="h",
                marker_color=ACCENT,
                text=counts,
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: %{x} lectures<extra></extra>",
            )
        )
    fig.update_layout(
        height=height,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=10, r=30, t=10, b=40),
        xaxis=dict(title=dict(text="Number of lectures"), **GRID),
        yaxis=dict(autorange="reversed", automargin=True),
    )
    return fig
