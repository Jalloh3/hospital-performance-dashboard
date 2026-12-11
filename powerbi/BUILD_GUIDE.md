# Build guide: Power BI report

Follow these steps in **Power BI Desktop** (free, Windows) to build `powerbi/Hospital_Performance_Dashboard.pbix` from the data model in this repository. The finished pages should match the design previews in [`preview/`](../preview).

Estimated time: 1–2 hours.

## 1. Load the data

1. **Home → Get data → Text/CSV**, and load all 7 files in `data/model/`.
2. In **Power Query (Transform data)**, check the column types:

| Table | Column | Type |
|---|---|---|
| fact_admissions | admit_date, discharge_date | Date |
| fact_admissions | los_days | Decimal number |
| fact_admissions | is_discharged, is_death, readmitted_30d, age_years | Whole number |
| fact_outpatient | visit_date | Date |
| fact_ward_census | date | Date |
| dim_date | date | Date |

3. **Close & Apply.**

> **Alternative: live MySQL connection.** If you loaded the [Hospital Management Database](https://github.com/Jalloh3/hospital-management-database), run [`sql/dashboard_views.sql`](../sql/dashboard_views.sql) and connect with **Get data → MySQL database** (server `localhost`, database `hospital_db`). Then pick the `pbi_*` views instead of the CSV files. The rest of the steps are the same.

## 2. Relationships (Model view)

All relationships are many-to-one (`*` → `1`), with a single filter direction:

| From (many) | To (one) |
|---|---|
| fact_admissions[admit_date] | dim_date[date] |
| fact_admissions[ward_id] | dim_ward[ward_id] |
| fact_admissions[icd10_code] | dim_diagnosis[icd10_code] |
| fact_admissions[patient_id] | dim_patient[patient_id] |
| fact_outpatient[visit_date] | dim_date[date] |
| fact_outpatient[icd10_code] | dim_diagnosis[icd10_code] |
| fact_outpatient[patient_id] | dim_patient[patient_id] |
| fact_ward_census[date] | dim_date[date] |
| fact_ward_census[ward_id] | dim_ward[ward_id] |

Then select `dim_date` → **Table tools → Mark as date table** → column `date`.
In `dim_date`, set `month_name` → **Sort by column** → `month_number`.

## 3. Theme

**View → Themes → Browse for themes** → `powerbi/theme.json` (navy and gold, matching the portfolio).

## 4. Measures

Create an empty table called `_Measures` (**Home → Enter data → Load**). Then add every measure in [`measures.dax`](measures.dax) with **New measure**, and apply the format noted beside each one.

## 5. Pages

Canvas: 16:9, page background from the theme. Add slicers for **Year**, **Department** (`dim_ward[department]`) and **Season** (`dim_date[season]`) at the top of every page, then **View → Sync slicers** so they apply everywhere.

### Page 1: Overview
- **KPI cards** (top row): Total Admissions · Outpatient Visits · Mortality Rate % · Average Length of Stay · Bed Occupancy % · Readmission Rate %
- **Line chart:** X `dim_date[year_month]`; Y Total Admissions and Outpatient Visits
- **Bar chart:** Top 10 primary diagnoses. Y `dim_diagnosis[description]`; X Total Admissions; filter Top N = 10
- **Bar chart:** Admissions by home district (`dim_patient[district]`)

### Page 2: Clinical outcomes
- **Bar chart:** Mortality Rate % by diagnosis (visual filter: Total Discharges ≥ 30), sorted descending
- **Line chart:** Mortality Rate % by `year_month`
- **Clustered bar:** Average Length of Stay by `dim_ward[department]`
- **Column chart:** Admissions by `fact_admissions[age_group]` with legend `dim_patient[sex]`

### Page 3: Capacity
- **Bar chart:** Bed Occupancy % by `dim_ward[ward]`, with a constant line at 85% (**Analytics pane → Constant line**), the usual target ceiling
- **Matrix heat map:** rows `dim_ward[ward]`, columns `dim_date[year_month]`, values Bed Occupancy %, with background colour conditional formatting (white → navy)
- **Card:** Beds

### Page 4: Maternal and child health
- **Cards:** Deliveries · Caesarean Rate % · Under-5 SAM Admissions
- **Column chart:** Malaria Admissions by `dim_date[month_name]`, legend `dim_date[season]`
- **Line chart:** Under-5 SAM Admissions by `year_month`

## 6. Finish

1. Save as `powerbi/Hospital_Performance_Dashboard.pbix`.
2. Export each page (**File → Export → Export to PDF**, or a screenshot) as PNG files into `screenshots/`: `01_overview.png`, `02_clinical.png`, `03_capacity.png`, `04_maternal_child.png`.
3. In `README.md`, replace the design previews with the real screenshots and change the status line to "Power BI report: complete".
4. Commit and push.
