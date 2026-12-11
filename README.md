# Hospital Performance Dashboard (MySQL → Power BI)

[![checks](https://github.com/Jalloh3/hospital-performance-dashboard/actions/workflows/checks.yml/badge.svg)](https://github.com/Jalloh3/hospital-performance-dashboard/actions/workflows/checks.yml)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX-F2C811?logo=powerbi&logoColor=black)
![MySQL 8](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![Data: synthetic](https://img.shields.io/badge/data-synthetic-B7860B)

A four-page management dashboard for a general hospital: **patient volume, clinical outcomes, bed capacity, and maternal and child health**. It is built on a star-schema data model taken from my [Hospital Management Database](https://github.com/Jalloh3/hospital-management-database).

> **Status.** Data model, SQL views, DAX measures and theme are complete and tested. **Power BI report (.pbix): in progress.** It is being built from [`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md). The page images below are **design previews drawn in Python** from the same model, and will be replaced by Power BI screenshots.
>
> **About the data.** Synthetic, generated for the database project. No real patients. The figures describe the synthetic hospital, not official statistics.

## Pages

### 1. Overview
![Overview](preview/01_overview.png)

### 2. Clinical outcomes
![Clinical outcomes](preview/02_clinical.png)

### 3. Capacity and bed occupancy
![Capacity](preview/03_capacity.png)

### 4. Maternal and child health
![Maternal and child health](preview/04_maternal_child.png)

## What the dashboard shows (2024–2025, synthetic hospital)

| Indicator | Value |
|---|---|
| Admissions / outpatient visits | 13,120 / 28,549 |
| In-hospital mortality | 2.6% of discharges |
| Average length of stay | 4.4 days |
| Overall bed occupancy | 70%. **Nutrition ward 113%**, female medical ward 98% |
| 30-day readmission | 7.3% |
| Deliveries / caesarean-section rate | 2,094 / 23.4% |
| Under-5 severe acute malnutrition (SAM) | 458 admissions, 8.6% case fatality |

**Management takeaways**
1. **Capacity is uneven.** Two wards are above the 85% occupancy ceiling while maternity (39%) and surgery (33%) have room. That makes a case for flexible bed allocation in the rainy season.
2. **Malaria drives the peaks.** Rainy-season (June to September) malaria admissions are about 65% higher than in the dry months, so stock and staffing should be planned for June.
3. **Malnutrition is high-risk.** SAM has the longest stay (about 14 days) and one of the highest fatality rates, which justifies dedicated nutrition-ward capacity and earlier community screening.

## How it is built

```
Hospital Management Database (MySQL)
        │  sql/dashboard_views.sql   (live connection)   or   scripts/build_model.py   (CSV export)
        ▼
Star schema: 3 fact tables + 4 dimensions        →        Power BI: relationships, DAX measures, 4 pages
```

| Table | Grain | Key fields |
|---|---|---|
| `fact_admissions` | one admission | ward, diagnosis, dates, LOS, outcome, age group, 30-day readmission flag |
| `fact_outpatient` | one OPD visit | date, diagnosis, visit type, age group |
| `fact_ward_census` | one ward per day | patients on the ward at midnight (for bed occupancy) |
| `dim_date` | one day | month, quarter, rainy or dry season |
| `dim_ward`, `dim_diagnosis`, `dim_patient` | — | ward and bed count, ICD-10 category, sex and district |

**Selected DAX** (all 25 measures are in [`powerbi/measures.dax`](powerbi/measures.dax)):

```dax
Bed Occupancy % =
DIVIDE (
    SUM ( fact_ward_census[patients_at_midnight] ),
    SUMX (
        SUMMARIZE ( fact_ward_census, fact_ward_census[date], dim_ward[ward_id], dim_ward[bed_count] ),
        dim_ward[bed_count]
    )
)

Admissions YoY % =
DIVIDE ( [Total Admissions] - [Admissions Same Period Last Year], [Admissions Same Period Last Year] )
```

Occupancy is calculated from a daily midnight census rather than total bed-days, so it stays correct for any date range, ward or department selected in the slicers.

## Quality checks

On every push, GitHub Actions:
1. rebuilds the model from the database repository and fails if any number changed, and
2. loads the database into **MySQL 8**, creates the live-connection views, and checks that they produce exactly the same totals (admissions, deaths, readmissions, outpatient visits, census) as the CSV model.

## Repository structure

```
data/model/            star-schema CSVs (load these into Power BI)
sql/dashboard_views.sql  the same model as MySQL views, for a live connection
powerbi/measures.dax   25 DAX measures
powerbi/theme.json     report theme (navy and gold)
powerbi/BUILD_GUIDE.md step-by-step build of the .pbix
preview/               design previews (Python)
screenshots/           Power BI screenshots (to be added)
scripts/               build_model.py, render_preview.py
```

## Reproduce

```bash
git clone https://github.com/Jalloh3/hospital-management-database
git clone https://github.com/Jalloh3/hospital-performance-dashboard
cd hospital-performance-dashboard
pip install -r requirements.txt
python scripts/build_model.py      # reads ../hospital-management-database/data/csv
python scripts/render_preview.py
```

Then follow [`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md) in Power BI Desktop.

## Author

**Mohamed Lamarana Jalloh**, Public Health & Data Analyst
[Portfolio](https://jalloh-m-l-portfolio.web.app) · [LinkedIn](https://www.linkedin.com/in/jalloh-mohamed-l-97b1bb1a6/) · [Email](mailto:jallohmohamedlamarana3@gmail.com)

## License

Code: [MIT](LICENSE). Synthetic data may be reused freely.
