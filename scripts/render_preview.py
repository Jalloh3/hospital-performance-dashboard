"""
Render design previews of the four dashboard pages from data/model/*.csv.

These PNGs show the planned layout and the real numbers from the model.
They are drawn with matplotlib, not exported from Power BI; screenshots of the
finished Power BI report go in screenshots/.

Usage:  python scripts/render_preview.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
NAVY, GOLD, BLUE, LIGHT, GREY, BG = "#0B2A5B", "#E6A817", "#2E6FBA", "#7FA7D9", "#4A5568", "#F4F6FA"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#C9D2E0", "axes.labelcolor": GREY,
                     "xtick.color": GREY, "ytick.color": GREY, "axes.titleweight": "bold",
                     "axes.titlecolor": NAVY, "axes.titlesize": 12, "axes.titlelocation": "left"})


def load() -> dict[str, pd.DataFrame]:
    m = {p.stem: pd.read_csv(p) for p in (ROOT / "data" / "model").glob("*.csv")}
    m["fact_admissions"]["year_month"] = m["fact_admissions"].admit_date.str[:7]
    m["fact_outpatient"]["year_month"] = m["fact_outpatient"].visit_date.str[:7]
    m["fact_ward_census"]["year_month"] = m["fact_ward_census"].date.str[:7]
    return m


def page(title: str, subtitle: str):
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    fig.text(0.03, 0.945, title, fontsize=22, fontweight="bold", color=NAVY)
    fig.text(0.03, 0.912, subtitle, fontsize=11, color=GREY)
    for i, s in enumerate(["Year: All", "Department: All", "Season: All"]):
        fig.patches.append(FancyBboxPatch((0.62 + i * 0.122, 0.915), 0.112, 0.04, boxstyle="round,pad=0.004,rounding_size=0.008",
                                          transform=fig.transFigure, fc="white", ec="#C9D2E0"))
        fig.text(0.626 + i * 0.122, 0.931, s + "  ▾", fontsize=10, color=NAVY)
    fig.text(0.5, 0.012, "Design preview generated in Python from data/model (synthetic data). Not a Power BI screenshot.",
             ha="center", fontsize=9, color="#8A94A6", style="italic")
    return fig


def card(fig, x, y, w, h, value, label, note=""):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.002,rounding_size=0.012",
                                      transform=fig.transFigure, fc="white", ec="#E3E8F0"))
    fig.patches.append(FancyBboxPatch((x, y + h - 0.006), w, 0.006, boxstyle="square,pad=0", transform=fig.transFigure,
                                      fc=GOLD, ec="none"))
    fig.text(x + 0.012, y + h * 0.48, value, fontsize=24, fontweight="bold", color=NAVY)
    fig.text(x + 0.012, y + h * 0.2, label, fontsize=10, color=GREY)
    if note:
        fig.text(x + w - 0.01, y + h * 0.2, note, fontsize=8.5, color="#8A94A6", ha="right")


def panel(fig, rect, label_space: float = 0.0, bottom_space: float = 0.0):
    """White rounded panel with a chart inside; label_space widens the panel to the left for long axis labels."""
    x, y, w, h = rect
    fig.patches.append(FancyBboxPatch((x - 0.012 - label_space, y - 0.045 - bottom_space), w + 0.024 + label_space, h + 0.085 + bottom_space,
                                      boxstyle="round,pad=0,rounding_size=0.012",
                                      transform=fig.transFigure, fc="white", ec="#E3E8F0", zorder=0))
    ax = fig.add_axes(rect)
    ax.set_zorder(2)
    ax._title_x = x - label_space  # where the panel title starts
    ax.set_facecolor("white")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#EEF1F6")
    ax.set_axisbelow(True)
    return ax


def ptitle(ax, text: str) -> None:
    """Panel title aligned with the left edge of the white panel, not the plot area."""
    fig = ax.figure
    pos = ax.get_position()
    fig.text(ax._title_x, pos.y1 + 0.012, text, fontsize=12, fontweight="bold", color=NAVY, zorder=3)


def month_ticks(ax, labels):
    idx = list(range(0, len(labels), 3))
    ax.set_xticks(idx)
    ax.set_xticklabels([pd.Timestamp(labels[i] + "-01").strftime("%b %y") for i in idx], fontsize=9)


def main() -> None:
    m = load()
    fa, fo, cen = m["fact_admissions"], m["fact_outpatient"], m["fact_ward_census"]
    ward, dx, pat = m["dim_ward"], m["dim_diagnosis"], m["dim_patient"]
    fa = fa.merge(ward, on="ward_id").merge(dx, on="icd10_code").merge(pat, on="patient_id")
    disc = fa[fa.is_discharged == 1]
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    occ = (cen.merge(ward, on="ward_id").groupby("ward")
              .apply(lambda g: 100 * g.patients_at_midnight.sum() / (g.bed_count * 1).sum(), include_groups=False)
              .sort_values())

    # ---------------- Page 1: Overview ----------------
    fig = page("Hospital Performance: Overview", "Synthetic general hospital, Freetown  ·  1 Jan 2024 – 31 Dec 2025")
    kpis = [(f"{len(fa):,}", "Admissions"), (f"{len(fo):,}", "Outpatient visits"),
            (f"{100 * disc.is_death.sum() / len(disc):.1f}%", "Mortality rate"),
            (f"{disc.los_days.mean():.1f} days", "Average length of stay"),
            (f"{100 * cen.patients_at_midnight.sum() / (len(cen.date.unique()) * ward.bed_count.sum()):.0f}%", "Bed occupancy"),
            (f"{100 * fa.readmitted_30d.sum() / len(disc):.1f}%", "30-day readmission")]
    for i, (v, l) in enumerate(kpis):
        card(fig, 0.03 + i * 0.158, 0.74, 0.148, 0.13, v, l)
    ax = panel(fig, (0.075, 0.40, 0.50, 0.25), label_space=0.03)
    a_m, o_m = fa.groupby("year_month").size(), fo.groupby("year_month").size()
    ax.plot(range(len(a_m)), a_m.values, color=NAVY, lw=2.5, marker="o", ms=3, label="Admissions")
    ax.plot(range(len(o_m)), o_m.values, color=GOLD, lw=2.5, marker="o", ms=3, label="Outpatient visits")
    month_ticks(ax, list(a_m.index))
    ptitle(ax, "Monthly patient volume")
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2)
    ax = panel(fig, (0.83, 0.40, 0.14, 0.25), label_space=0.185)
    top = fa.groupby("description").size().nlargest(8).sort_values()
    ax.barh([d[:34] + ("…" if len(d) > 34 else "") for d in top.index], top.values, color=NAVY)
    ptitle(ax, "Top diagnoses (admissions)")
    ax.tick_params(axis="y", labelsize=8.5)
    ax.grid(axis="x", color="#EEF1F6"); ax.grid(axis="y", visible=False)
    ax = panel(fig, (0.075, 0.15, 0.895, 0.15), label_space=0.03, bottom_space=0.04)
    dist = fa.groupby("district").size().sort_values(ascending=False)
    ax.bar(dist.index, dist.values, color=[NAVY if i < 3 else LIGHT for i in range(len(dist))])
    ptitle(ax, "Admissions by home district")
    ax.tick_params(axis="x", labelsize=8.5, rotation=20)
    fig.savefig(out / "01_overview.png", facecolor=BG)
    plt.close(fig)

    # ---------------- Page 2: Clinical outcomes ----------------
    fig = page("Clinical Outcomes", "Mortality, length of stay and patient mix")
    card(fig, 0.03, 0.74, 0.22, 0.13, f"{disc.is_death.sum():,}", "Deaths", f"of {len(disc):,} discharges")
    card(fig, 0.27, 0.74, 0.22, 0.13, f"{100 * disc.is_death.mean():.2f}%", "Mortality rate")
    card(fig, 0.51, 0.74, 0.22, 0.13, f"{disc.los_days.mean():.1f} days", "Average length of stay")
    lama = 100 * (disc.discharge_outcome == "Left against advice").mean()
    card(fig, 0.75, 0.74, 0.22, 0.13, f"{lama:.1f}%", "Left against medical advice")
    ax = panel(fig, (0.23, 0.40, 0.27, 0.25), label_space=0.19)
    cfr = disc.groupby("description").agg(n=("is_death", "size"), d=("is_death", "sum"))
    cfr = (100 * cfr[cfr.n >= 30].d / cfr[cfr.n >= 30].n).nlargest(8).sort_values()
    ax.barh([d[:30] + ("…" if len(d) > 30 else "") for d in cfr.index], cfr.values, color=[GOLD if v > 8 else NAVY for v in cfr.values])
    ptitle(ax, "Case fatality rate by diagnosis (%)")
    ax.tick_params(axis="y", labelsize=8.5)
    ax.grid(axis="x", color="#EEF1F6"); ax.grid(axis="y", visible=False)
    ax = panel(fig, (0.60, 0.40, 0.37, 0.25), label_space=0.025)
    mr = disc.groupby("year_month").is_death.mean() * 100
    ax.plot(range(len(mr)), mr.values, color=NAVY, lw=2.5)
    ax.axhline(mr.mean(), color=GOLD, ls="--", lw=1.5, label=f"Average {mr.mean():.1f}%")
    month_ticks(ax, list(mr.index))
    ptitle(ax, "Monthly mortality rate (%)")
    ax.legend(frameon=False, fontsize=9)
    ax = panel(fig, (0.19, 0.085, 0.29, 0.21), label_space=0.15)
    los = disc.groupby("department").los_days.mean().sort_values()
    ax.barh(los.index, los.values, color=NAVY)
    for i, v in enumerate(los.values):
        ax.text(v + 0.1, i, f"{v:.1f}", va="center", fontsize=9, color=GREY)
    ptitle(ax, "Average length of stay by department (days)")
    ax.grid(axis="x", color="#EEF1F6"); ax.grid(axis="y", visible=False)
    ax = panel(fig, (0.60, 0.085, 0.37, 0.21), label_space=0.025)
    order = ["0-4", "5-14", "15-44", "45-64", "65+"]
    ag = fa.groupby(["age_group", "sex"]).size().unstack().reindex(order)
    xs = range(len(order))
    ax.bar([x - 0.2 for x in xs], ag["Female"], width=0.4, color=GOLD, label="Female")
    ax.bar([x + 0.2 for x in xs], ag["Male"], width=0.4, color=NAVY, label="Male")
    ax.set_xticks(list(xs)); ax.set_xticklabels(order)
    ptitle(ax, "Admissions by age group and sex")
    ax.legend(frameon=False, fontsize=9)
    fig.savefig(out / "02_clinical.png", facecolor=BG)
    plt.close(fig)

    # ---------------- Page 3: Capacity ----------------
    fig = page("Capacity and Bed Occupancy", "Patients on the ward at midnight ÷ beds")
    card(fig, 0.03, 0.74, 0.22, 0.13, f"{ward.bed_count.sum()}", "Beds")
    card(fig, 0.27, 0.74, 0.22, 0.13, f"{100 * cen.patients_at_midnight.sum() / (731 * ward.bed_count.sum()):.0f}%", "Overall occupancy")
    over = (occ > 85).sum()
    card(fig, 0.51, 0.74, 0.22, 0.13, f"{over} of {len(occ)}", "Wards above 85% target")
    card(fig, 0.75, 0.74, 0.22, 0.13, f"{occ.max():.0f}%", "Highest: " + occ.idxmax())
    ax = panel(fig, (0.18, 0.40, 0.31, 0.25), label_space=0.14)
    ax.barh(occ.index, occ.values, color=[GOLD if v > 85 else NAVY for v in occ.values])
    ax.axvline(85, color="#C0392B", ls="--", lw=1.5)
    ax.text(86, -0.6, "85% target", color="#C0392B", fontsize=8.5)
    for i, v in enumerate(occ.values):
        ax.text(v + 1, i, f"{v:.0f}%", va="center", fontsize=9, color=GREY)
    ptitle(ax, "Bed occupancy by ward")
    ax.grid(axis="x", color="#EEF1F6"); ax.grid(axis="y", visible=False)
    ax = panel(fig, (0.60, 0.40, 0.37, 0.25), label_space=0.025)
    tr = cen.merge(ward, on="ward_id").groupby(["year_month", "ward"]).apply(
        lambda g: 100 * g.patients_at_midnight.mean() / g.bed_count.iloc[0], include_groups=False).unstack()
    for w, c in zip(["Nutrition Ward", "Female Medical Ward", "Paediatric Ward", "Maternity Ward"], [GOLD, NAVY, BLUE, LIGHT]):
        ax.plot(range(len(tr)), tr[w].values, lw=2.2, color=c, label=w)
    month_ticks(ax, list(tr.index))
    ptitle(ax, "Monthly occupancy, selected wards (%)")
    ax.set_ylim(0, 230)
    ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="upper left")
    ax = panel(fig, (0.18, 0.085, 0.76, 0.21), label_space=0.14)
    hm = tr[occ.index[::-1]].T
    im = ax.imshow(hm.values, aspect="auto", cmap="Blues", vmin=0, vmax=130)
    ax.set_yticks(range(len(hm.index))); ax.set_yticklabels(hm.index, fontsize=8.5)
    month_ticks(ax, list(hm.columns))
    ax.grid(False)
    ptitle(ax, "Occupancy heat map: ward × month (darker = fuller)")
    fig.savefig(out / "03_capacity.png", facecolor=BG)
    plt.close(fig)

    # ---------------- Page 4: Maternal and child health ----------------
    fig = page("Maternal and Child Health", "Deliveries, malaria seasonality and severe acute malnutrition (SAM)")
    deliveries = fa[fa.icd10_code.isin(["O80", "O82"])]
    sam = fa[(fa.icd10_code == "E43") & (fa.age_group == "0-4")]
    sam_d = sam[sam.is_discharged == 1]
    card(fig, 0.03, 0.74, 0.22, 0.13, f"{len(deliveries):,}", "Deliveries")
    card(fig, 0.27, 0.74, 0.22, 0.13, f"{100 * (deliveries.icd10_code == 'O82').mean():.1f}%", "Caesarean-section rate")
    card(fig, 0.51, 0.74, 0.22, 0.13, f"{len(sam):,}", "Under-5 SAM admissions")
    card(fig, 0.75, 0.74, 0.22, 0.13, f"{100 * sam_d.is_death.mean():.1f}%", "SAM case fatality rate")
    ax = panel(fig, (0.075, 0.40, 0.41, 0.25), label_space=0.03)
    mal = fa[fa.icd10_code.isin(["B50.9", "B54"])].copy()
    mal["month"] = pd.to_datetime(mal.admit_date).dt.month
    mm = mal.groupby("month").size() / 2
    ax.bar(mm.index, mm.values, color=[GOLD if 6 <= i <= 9 else NAVY for i in mm.index])
    ax.set_xticks(range(1, 13)); ax.set_xticklabels(["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    ptitle(ax, "Malaria admissions per month (gold = rainy season)")
    ax = panel(fig, (0.60, 0.40, 0.37, 0.25), label_space=0.025)
    sm = sam.groupby("year_month").size()
    ax.plot(range(len(sm)), sm.values, color=GOLD, lw=2.5, marker="o", ms=3)
    ax.yaxis.get_major_locator().set_params(integer=True)
    month_ticks(ax, list(sm.index))
    ptitle(ax, "Under-5 SAM admissions per month")
    ax = panel(fig, (0.075, 0.085, 0.895, 0.21), label_space=0.03)
    short = {"O80": "Normal delivery", "O82": "Caesarean delivery", "O14.1": "Severe pre-eclampsia",
             "O72.1": "Postpartum haemorrhage"}
    mat = (fa[fa.icd10_code.isin(list(short))].assign(kind=lambda d: d.icd10_code.map(short))
             .groupby(["year_month", "kind"]).size().unstack(fill_value=0)[list(short.values())])
    bottom = None
    for col, c in zip(mat.columns, [NAVY, LIGHT, GOLD, "#C0504D"]):
        ax.bar(range(len(mat)), mat[col].values, bottom=bottom, color=c, label=col)
        bottom = mat[col].values if bottom is None else bottom + mat[col].values
    month_ticks(ax, list(mat.index))
    ptitle(ax, "Maternity admissions by type")
    ax.set_ylim(0, mat.sum(axis=1).max() * 1.3)
    ax.legend(frameon=False, fontsize=9, ncol=4, loc="upper left")
    fig.savefig(out / "04_maternal_child.png", facecolor=BG)
    plt.close(fig)
    print("previews written to", out)


if __name__ == "__main__":
    main()
