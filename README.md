# Hospital Performance Dashboard (MySQL → Power BI)

> **Showcase repository.** This page presents the project and its results. The source code is kept private and is **available on request**: email [jallohmohamedlamarana3@gmail.com](mailto:jallohmohamedlamarana3@gmail.com).

![Power BI](https://img.shields.io/badge/Power%20BI-DAX-F2C811?logo=powerbi&logoColor=black)
![MySQL 8](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![Data: synthetic](https://img.shields.io/badge/data-synthetic-B7860B)

A four-page management dashboard for a general hospital: **patient volume, clinical outcomes, bed capacity, and maternal and child health**. It is built on a star-schema data model taken from my [Hospital Management Database](https://github.com/Jalloh3/hospital-management-database).

> **Status.** Data model, SQL views, DAX measures and theme are complete and tested. **Power BI report (.pbix): in progress.** The page images below are **design previews drawn in Python** from the same model, and will be replaced by Power BI screenshots.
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

| Table | Grain | Key fields |
|---|---|---|
| `fact_admissions` | one admission | ward, diagnosis, dates, LOS, outcome, age group, 30-day readmission flag |
| `fact_outpatient` | one OPD visit | date, diagnosis, visit type, age group |
| `fact_ward_census` | one ward per day | patients on the ward at midnight (for bed occupancy) |
| `dim_date` | one day | month, quarter, rainy or dry season |
| `dim_ward`, `dim_diagnosis`, `dim_patient` | — | ward and bed count, ICD-10 category, sex and district |

**25 DAX measures** cover volume, mortality, length of stay, readmissions, occupancy and maternal indicators. Occupancy is calculated from a daily midnight census rather than total bed-days, so it stays correct for any date range, ward or department selected in the slicers.

## Author

**Mohamed Lamarana Jalloh**, Public Health & Data Analyst
[Portfolio](https://jalloh-m-l-portfolio.web.app) · [LinkedIn](https://www.linkedin.com/in/jalloh-mohamed-l-97b1bb1a6/) · [Email](mailto:jallohmohamedlamarana3@gmail.com)

## Source code

The full source code is in a private repository. If you are a recruiter, lecturer or reviewer and would like to see it, email [jallohmohamedlamarana3@gmail.com](mailto:jallohmohamedlamarana3@gmail.com) and I will share it with you.

## Copyright

© 2026 Mohamed Lamarana Jalloh. All rights reserved. See [LICENSE](LICENSE).
