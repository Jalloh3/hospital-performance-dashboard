"""
Build the dashboard's star-schema data model from the hospital database.

Input : the CSV export of the Hospital Management Database
        (https://github.com/Jalloh3/hospital-management-database, folder data/csv)
Output: data/model/*.csv, ready to load into Power BI (Get data > Text/CSV)

Tables produced
    fact_admissions   one row per inpatient admission (with LOS, outcome, readmission flag)
    fact_outpatient   one row per outpatient visit
    fact_ward_census  one row per ward per day: patients on the ward at midnight (for occupancy)
    dim_date          calendar with month, quarter and rainy/dry season
    dim_ward          ward, department and bed count
    dim_diagnosis     ICD-10 code, description and category
    dim_patient       sex and home district

Usage
    python scripts/build_model.py --source ../hospital-management-database/data/csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START, END = "2024-01-01", "2025-12-31"
SNAPSHOT = pd.Timestamp("2025-12-31 23:59")


def age_group(years: pd.Series) -> pd.Series:
    return pd.cut(years, [-1, 4, 14, 44, 64, 200], labels=["0-4", "5-14", "15-44", "45-64", "65+"]).astype(str)


def full_years(born: pd.Series, at: pd.Series) -> pd.Series:
    before_birthday = (at.dt.month < born.dt.month) | ((at.dt.month == born.dt.month) & (at.dt.day < born.dt.day))
    return at.dt.year - born.dt.year - before_birthday.astype(int)


def main(source: Path) -> None:
    out = ROOT / "data" / "model"
    out.mkdir(parents=True, exist_ok=True)
    read = lambda name: pd.read_csv(source / f"{name}.csv")

    patients = read("patients").assign(date_of_birth=lambda d: pd.to_datetime(d.date_of_birth))
    wards = read("wards").merge(read("departments"), on="department_id")
    codes = read("icd10_codes")
    adm = read("admissions").assign(admitted_at=lambda d: pd.to_datetime(d.admitted_at),
                                    discharged_at=lambda d: pd.to_datetime(d.discharged_at))
    dx = read("admission_diagnoses")
    opd = read("outpatient_visits").assign(visit_date=lambda d: pd.to_datetime(d.visit_date))

    # ---- fact_admissions -------------------------------------------------
    f = (adm.merge(dx[dx.is_primary == 1][["admission_id", "icd10_code"]], on="admission_id")
            .merge(patients[["patient_id", "date_of_birth"]], on="patient_id"))
    f["admit_date"] = f.admitted_at.dt.normalize()
    f["discharge_date"] = f.discharged_at.dt.normalize()
    f["los_days"] = ((f.discharged_at - f.admitted_at).dt.total_seconds() / 86400).round(2)
    f["age_years"] = full_years(f.date_of_birth, f.admitted_at)
    f["age_group"] = age_group(f.age_years)
    f["is_discharged"] = f.discharged_at.notna().astype(int)
    f["is_death"] = (f.discharge_outcome == "Died").astype(int)
    f = f.sort_values(["patient_id", "admitted_at"])
    nxt = f.groupby("patient_id").admitted_at.shift(-1)
    # same rule as the SQL query: next admission within 30 whole days of discharge (TIMESTAMPDIFF(DAY, ...) <= 30)
    gap_days = ((nxt - f.discharged_at).dt.total_seconds() // 86400)
    f["readmitted_30d"] = gap_days.between(0, 30).astype(int)
    fact_adm = f[["admission_id", "patient_id", "ward_id", "attending_staff_id", "icd10_code", "admission_type",
                  "admit_date", "discharge_date", "discharge_outcome", "los_days", "age_years", "age_group",
                  "is_discharged", "is_death", "readmitted_30d"]].sort_values("admission_id")

    # ---- fact_outpatient -------------------------------------------------
    o = opd.merge(patients[["patient_id", "date_of_birth"]], on="patient_id")
    o["age_group"] = age_group(full_years(o.date_of_birth, o.visit_date))
    fact_opd = o[["visit_id", "patient_id", "visit_date", "visit_type", "icd10_code", "age_group"]]

    # ---- fact_ward_census: patients on each ward at midnight -------------
    days = pd.date_range(START, END, freq="D")
    rows = []
    for w_id, g in adm.groupby("ward_id"):
        a = g.admitted_at.values
        d = g.discharged_at.fillna(SNAPSHOT + pd.Timedelta(days=1)).values
        for day in days:
            midnight = (day + pd.Timedelta(days=1)).to_datetime64()
            rows.append((day, w_id, int(((a < midnight) & (d > midnight)).sum())))
    census = pd.DataFrame(rows, columns=["date", "ward_id", "patients_at_midnight"])

    # ---- dimensions --------------------------------------------------------
    dim_date = pd.DataFrame({"date": days})
    dim_date["year"] = dim_date.date.dt.year
    dim_date["quarter"] = "Q" + dim_date.date.dt.quarter.astype(str)
    dim_date["month_number"] = dim_date.date.dt.month
    dim_date["month_name"] = dim_date.date.dt.strftime("%b")
    dim_date["year_month"] = dim_date.date.dt.strftime("%Y-%m")
    dim_date["weekday"] = dim_date.date.dt.strftime("%a")
    dim_date["season"] = dim_date.month_number.between(6, 9).map({True: "Rainy", False: "Dry"})
    dim_ward = wards[["ward_id", "name_x", "name_y", "department_type", "bed_count"]].rename(
        columns={"name_x": "ward", "name_y": "department"})
    dim_patient = patients[["patient_id", "sex", "district"]].assign(sex=lambda d: d.sex.map({"M": "Male", "F": "Female"}))

    tables = {"fact_admissions": fact_adm, "fact_outpatient": fact_opd, "fact_ward_census": census,
              "dim_date": dim_date, "dim_ward": dim_ward, "dim_diagnosis": codes, "dim_patient": dim_patient}
    for name, df in tables.items():
        for c in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[c]):
                df[c] = df[c].dt.strftime("%Y-%m-%d")
        df.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{name:<18}{len(df):>8,} rows")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=ROOT.parent / "hospital-management-database" / "data" / "csv")
    main(ap.parse_args().source)
