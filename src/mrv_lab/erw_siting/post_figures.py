"""Reference figures for the F8b LinkedIn series (decision D-69).

Every figure is drawn from the cell database and ``results.json`` of analysis 01 in the project
style (``plotting``), with the screening label and source footer, and ships with a small data file
(CSV) holding every number shown. They are references: David restyles them in an image AI with a
prompt that must not change numbers or geography. Output goes to a folder outside git
(``private/linkedin_images/`` by default).

Post map (see the private series plan): P01 study area, P02 margin map, P03 break-even curve,
P04 grain size, P05 acid topsoil, P06 probability map, P07 tornado, P08 Meta single-unit
dependency, P09 ultramafic effect, P10 pilot municipalities, P11 emissions breakdown.
P12 (market and policy) waits for analysis 02.
"""

import shutil
from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as pe
import numpy as np
import pandas as pd

from mrv_lab import io, plotting
from mrv_lab.erw_siting import database as db
from mrv_lab.erw_siting import report as rp


def default_dir() -> Path:
    """``private/linkedin_images/`` (gitignored)."""
    return io.repo_root() / "private" / "linkedin_images"


def _save_data(frame: pd.DataFrame, folder: Path, name: str) -> Path:
    path = folder / "data" / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return path


def _outlines(ax, depts: gpd.GeoDataFrame) -> None:  # noqa: ANN001
    depts.boundary.plot(ax=ax, color="#333333", linewidth=0.8, rasterized=True)
    for _, row in depts.iterrows():
        p = row.geometry.representative_point()
        ax.annotate(
            row["name"],
            (p.x, p.y),
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#1A1A1A",
            path_effects=[pe.withStroke(linewidth=3, foreground="white")],
        )


def study_area_map(cells, base, sources, depts, folder: Path) -> tuple[Path, pd.DataFrame]:  # noqa: ANN001
    """P01: candidate farmland and potential rock sources."""
    gdf = cells.merge(base[["cell_id", "candidate", "department"]], on="cell_id")
    area = base[base["candidate"] == 1].groupby("department")["area_in_department_km2"].sum()
    n_candidate = base.loc[base["candidate"] == 1, "cell_id"].nunique()
    n_total = base["cell_id"].nunique()
    xmin, ymin, xmax, ymax = cells.total_bounds
    apta = sources[sources["final_class"] == "Apta"].cx[xmin:xmax, ymin:ymax]
    fig, ax = rp._new_figure(left=0.05)
    gdf[gdf["candidate"] == 0].plot(ax=ax, color="#E3E3E3", linewidth=0, rasterized=True)
    gdf[gdf["candidate"] == 1].plot(
        ax=ax, color=plotting.OKABE_ITO["bluish_green"], linewidth=0, rasterized=True
    )
    apta.plot(ax=ax, color="black", markersize=1, rasterized=True)
    _outlines(ax, depts)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_axis_off()
    plotting.add_title(
        fig,
        f"{area.sum():,.0f} km² of farmland screened, one 1 km cell at a time",
        "Candidate farmland (green) in Meta, Tolima and Valle del Cauca and potential sources of "
        f"mafic and ultramafic rock near truck roads (black dots); {n_candidate:,} candidate "
        f"cells out of {n_total:,}",
    )
    data = area.rename("candidate_area_km2").reset_index().assign(rock_sources_shown=len(apta))
    return rp._finish(fig, "P01_study_area_map", folder), data


def grain_bars(table: pd.DataFrame, folder: Path) -> tuple[Path, pd.DataFrame]:
    """P04: share of candidate cells with net removal > 0 by grain size and department."""
    cand = table[(table["candidate"] == 1) & table["scenario_id"].isin(rp.GRAINS)]
    share = (
        cand.assign(
            grain=cand["scenario_id"].map(rp.GRAINS), pos=cand["net_tco2_per_t"] > 0
        ).pivot_table(index="department", columns="grain", values="pos", aggfunc="mean")[
            ["coarse", "medium", "fine"]
        ]
        * 100
    )
    fig, ax = rp._new_figure()
    x = np.arange(len(share.index))
    for i, (grain, color) in enumerate(zip(share.columns, plotting.CYCLE, strict=False)):
        bars = ax.bar(
            x + (i - 1) * 0.27, share[grain], width=0.27, color=color, label=f"{grain} grain"
        )
        ax.bar_label(bars, fmt="%.0f%%", fontsize=9, padding=2)
    ax.set_xticks(x, share.index)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Candidate cells with net removal > 0, %")
    ax.legend(frameon=False, loc="upper left", ncols=3)
    plotting.add_title(
        fig,
        "Coarse rock never pays back; finely ground rock pays back almost everywhere",
        "Share of candidate 1 km cells with positive net CO2 removal, by grain size (P80 1 mm, "
        "100 µm, 10 µm), 10 years",
    )
    return rp._finish(fig, "P04_grain_size", folder), share.round(1).reset_index()


def acid_soil_map(cells, base, ph: pd.Series, depts, folder: Path) -> tuple[Path, pd.DataFrame]:  # noqa: ANN001
    """P05: topsoil pH of candidate cells (threshold 5.5)."""
    gdf = cells.merge(base[["cell_id", "candidate", "department"]], on="cell_id")
    gdf["ph"] = gdf["cell_id"].map(ph)
    cand = gdf[gdf["candidate"] == 1]
    share = (cand["ph"] < 5.5).groupby(cand["department"]).mean() * 100
    fig, ax = rp._new_figure(left=0.05)
    gdf[gdf["candidate"] == 0].plot(ax=ax, color="#E3E3E3", linewidth=0, rasterized=True)
    cand.plot(
        ax=ax,
        column="ph",
        cmap="cividis",
        vmin=4.5,
        vmax=7.0,
        linewidth=0,
        legend=True,
        rasterized=True,
        legend_kwds={
            "label": "Topsoil pH (0–30 cm)",
            "shrink": 0.6,
            "orientation": "horizontal",
            "pad": 0.02,
        },
    )
    _outlines(ax, depts)
    ax.set_axis_off()
    plotting.add_title(
        fig,
        f"All of Meta's candidate farmland has acid topsoil ({share.get('Meta', 0):.0f}% below pH "
        f"5.5), against {share.get('Valle del Cauca', 0):.0f}% in Valle",
        "Modelled topsoil pH (SoilGrids, 0–30 cm) of candidate 1 km cells; below pH 5.5 most "
        "released alkalinity neutralises acidity instead of storing CO2",
    )
    data = share.round(1).rename("share_acid_topsoil_pct").reset_index()
    return rp._finish(fig, "P05_acid_topsoil", folder), data


def _scenario_stats(table: pd.DataFrame, scenario: str, dept: str) -> dict:
    t = table[
        (table["scenario_id"] == scenario)
        & (table["candidate"] == 1)
        & (table["department"] == dept)
    ]
    return {
        "scenario": scenario,
        "share_net_positive_pct": float((t["net_tco2_per_t"] > 0).mean() * 100),
        "median_net_kgco2_per_t": float(t["net_tco2_per_t"].median() * 1000),
        "median_road_km": float(t["road_km"].median()),
        "median_breakeven_km": float(t["breakeven_km"].median()),
    }


def _pair_bars(
    data: pd.DataFrame, labels: list[str], title: str, subtitle: str, name: str, folder: Path
) -> Path:
    metrics = [
        ("share_net_positive_pct", "Cells with net > 0, %"),
        ("median_net_kgco2_per_t", "Median net removal, kg CO2/t rock"),
        ("median_road_km", "Median road km to rock"),
    ]
    fig, ax = rp._new_figure(left=0.34)
    box = ax.get_position()
    ax.remove()
    vals = data.set_index("scenario")
    colors = [plotting.GREY, plotting.HIGHLIGHT]
    gap = 0.07
    height = (box.height - gap * (len(metrics) - 1)) / len(metrics)
    for k, (metric, label) in enumerate(metrics):
        bottom = box.y1 - (k + 1) * height - k * gap
        sub = fig.add_axes((box.x0, bottom, box.width, height))
        v = [vals.loc[s, metric] for s in vals.index]
        bars = sub.barh([0, 1], v, height=0.7, color=colors)
        sub.bar_label(bars, fmt="%.0f", fontsize=10, padding=4)
        sub.set_yticks([0, 1], labels)
        sub.invert_yaxis()
        sub.axvline(0, color="#333333", linewidth=0.8)
        sub.set_title(label, loc="left", fontsize=11, fontweight="bold")
        sub.set_xlim(min(0, min(v)) * 1.3, max(v) * 1.2)
        sub.tick_params(axis="x", labelsize=9)
    plotting.add_title(fig, title, subtitle)
    return rp._finish(fig, name, folder)


def meta_dependency(table: pd.DataFrame, folder: Path) -> tuple[Path, pd.DataFrame]:
    """P08: Meta base vs. without its main rock unit (scenario s5)."""
    data = pd.DataFrame(
        [_scenario_stats(table, s, "Meta") for s in ("base", "s5_meta_without_main_unit")]
    )
    b, s = data.iloc[0], data.iloc[1]
    path = _pair_bars(
        data,
        ["Base", "Without its main rock unit"],
        f"Remove one rock unit and Meta's viable farmland falls from "
        f"{b['share_net_positive_pct']:.0f}% to {s['share_net_positive_pct']:.0f}%",
        "Meta candidate cells, medium grain, 10 years: base vs. scenario without the gabbro unit "
        "that supplies most of them (cells re-routed to the next source)",
        "P08_meta_single_unit",
        folder,
    )
    return path, data.round(1)


def ultramafic_effect(table: pd.DataFrame, folder: Path) -> tuple[Path, pd.DataFrame]:
    """P09: Tolima base vs. no ultramafic sources (scenario s6)."""
    data = pd.DataFrame([_scenario_stats(table, s, "Tolima") for s in ("base", "s6_no_ultramafic")])
    b, s = data.iloc[0], data.iloc[1]
    path = _pair_bars(
        data,
        ["With ultramafic rock", "Without ultramafic rock"],
        f"Ultramafic rock lifts Tolima's median net removal from {s['median_net_kgco2_per_t']:.0f} "
        f"to {b['median_net_kgco2_per_t']:.0f} kg CO2 per tonne",
        "Tolima candidate cells, medium grain, 10 years: base vs. scenario without ultramafic "
        "sources; health checks (asbestos, Ni, Cr) still pending",
        "P09_ultramafic_effect",
        folder,
    )
    return path, data.round(1)


def municipal_top(munis: pd.DataFrame, folder: Path, top: int = 10) -> tuple[Path, pd.DataFrame]:
    """P10: municipalities with most candidate land where P(net > 0) > 0.8."""
    t = munis.sort_values("area_p_net_positive_gt_0_8_km2", ascending=False).head(top)
    t = t[t["area_p_net_positive_gt_0_8_km2"] > 0]
    fig, ax = rp._new_figure(left=0.38)
    labels = [
        f"{m} ({d.split()[0]})" for m, d in zip(t["municipality"], t["department"], strict=True)
    ]
    bars = ax.barh(labels, t["area_p_net_positive_gt_0_8_km2"], color=plotting.HIGHLIGHT)
    ax.bar_label(bars, fmt="%.0f km²", fontsize=9, padding=3)
    ax.invert_yaxis()
    ax.set_xlabel("Candidate land with P(net removal > 0) > 0.8, km²")
    n = (munis["area_p_net_positive_gt_0_8_km2"] > 0).sum()
    plotting.add_title(
        fig,
        f"{n} municipalities hold farmland where net removal is more than 80% likely",
        f"Top {len(t)} municipalities by candidate land with P(net > 0) > 0.8, medium grain, "
        "10 years; boundaries DANE MGN 2020 via OCHA/HDX",
    )
    cols = [
        "municipality",
        "department",
        "area_p_net_positive_gt_0_8_km2",
        "candidate_area_km2",
        "median_road_km_to_rock",
    ]
    return rp._finish(fig, "P10_pilot_municipalities", folder), t[cols]


def emissions_breakdown(table: pd.DataFrame, folder: Path) -> tuple[Path, pd.DataFrame]:
    """P11: median supply-chain emissions per tonne of rock, by part and department."""
    parts = {
        "e_grind_tco2_per_t": "Grinding",
        "e_transport_tco2_per_t": "Transport",
        "e_spread_tco2_per_t": "Spreading",
    }
    base = table[(table["scenario_id"] == db.BASE_SCENARIO) & (table["candidate"] == 1)]
    med = base.groupby("department")[list(parts)].median() * 1000
    fig, ax = rp._new_figure(left=0.25)
    left = np.zeros(len(med))
    for (col, label), color in zip(
        parts.items(), (plotting.GREY, plotting.ACCENT, plotting.OKABE_ITO["sky_blue"]), strict=True
    ):
        ax.barh(med.index, med[col], left=left, color=color, label=label)
        left += med[col].to_numpy()
    for y, total in enumerate(left):
        ax.text(total + 0.3, y, f"{total:.0f} kg", va="center", fontsize=9)
    ax.set_xlabel("Median emissions, kg CO2 per tonne of rock")
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=3)
    plotting.add_title(
        fig,
        "Trucking doubles the carbon cost of rock in Meta and Tolima",
        "Median supply-chain emissions of candidate cells: grinding to 100 µm, road transport "
        "with empty return, spreading; kg CO2 per tonne of rock",
    )
    data = med.round(2).rename(columns=parts).assign(total=left.round(2)).reset_index()
    return rp._finish(fig, "P11_emissions_breakdown", folder), data


def run(folder: Path | None = None, path: Path | None = None) -> dict[str, Path]:
    """Build every reference figure and its data file; copy the five published F8 figures."""
    folder = folder or default_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = path or db.database_path()
    table = rp.load_results(path)
    base = table[table["scenario_id"] == db.BASE_SCENARIO]
    cells = gpd.read_file(path, layer="cells")[["cell_id", "geometry"]]
    sources = gpd.read_file(path, layer="rock_sources")
    depts = gpd.read_file(io.interim_dir() / "erw_siting" / "pilot_departments.gpkg").to_crs(
        cells.crs
    )
    with db.connect(path) as con:
        ph = pd.read_sql(
            "SELECT cell_id, value FROM cell_values WHERE variable = 'phh2o' "
            "AND statistic = 'mean'",
            con,
        ).set_index("cell_id")["value"]
    munis = pd.read_csv(io.analysis_dir(rp.SLUG) / "tables" / "municipalities.csv")

    out: dict[str, Path] = {}
    published = io.analysis_dir(rp.SLUG) / "figures"
    for post, name in (
        ("P02", "margin_map"),
        ("P03", "breakeven_curve"),
        ("P06", "probability_map"),
        ("P07", "tornado"),
        ("P08b", "scenarios"),
    ):
        for ext in ("png", "svg"):
            shutil.copy2(published / f"{name}.{ext}", folder / f"{post}_{name}.{ext}")
        out[post] = folder / f"{post}_{name}.png"
    builders = {
        "P01": lambda: study_area_map(cells, base, sources, depts, folder),
        "P04": lambda: grain_bars(table, folder),
        "P05": lambda: acid_soil_map(cells, base, ph, depts, folder),
        "P08": lambda: meta_dependency(table, folder),
        "P09": lambda: ultramafic_effect(table, folder),
        "P10": lambda: municipal_top(munis, folder),
        "P11": lambda: emissions_breakdown(table, folder),
    }
    for post, build in builders.items():
        fig_path, data = build()
        out[post] = fig_path
        _save_data(data, folder, fig_path.stem)
    shutil.copy2(io.analysis_dir(rp.SLUG) / "results.json", folder / "data" / "results.json")
    return out
