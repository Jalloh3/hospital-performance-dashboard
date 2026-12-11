-- =====================================================================
-- Dashboard views for a live Power BI connection to MySQL.
-- Run after loading the Hospital Management Database:
--   https://github.com/Jalloh3/hospital-management-database
-- Each view has the same columns as the matching CSV in data/model/.
-- =====================================================================
USE hospital_db;

CREATE OR REPLACE VIEW pbi_fact_admissions AS
SELECT a.admission_id,
       a.patient_id,
       a.ward_id,
       a.attending_staff_id,
       dx.icd10_code,
       a.admission_type,
       DATE(a.admitted_at)                                                    AS admit_date,
       DATE(a.discharged_at)                                                  AS discharge_date,
       a.discharge_outcome,
       ROUND(TIMESTAMPDIFF(SECOND, a.admitted_at, a.discharged_at) / 86400, 2) AS los_days,
       TIMESTAMPDIFF(YEAR, p.date_of_birth, a.admitted_at)                    AS age_years,
       CASE
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, a.admitted_at) < 5  THEN '0-4'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, a.admitted_at) < 15 THEN '5-14'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, a.admitted_at) < 45 THEN '15-44'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, a.admitted_at) < 65 THEN '45-64'
           ELSE '65+'
       END                                                                    AS age_group,
       (a.discharged_at IS NOT NULL)                                          AS is_discharged,
       (a.discharge_outcome = 'Died')                                         AS is_death,
       COALESCE(TIMESTAMPDIFF(DAY, a.discharged_at,
                LEAD(a.admitted_at) OVER (PARTITION BY a.patient_id ORDER BY a.admitted_at)) <= 30, 0) AS readmitted_30d
FROM admissions a
JOIN admission_diagnoses dx ON dx.admission_id = a.admission_id AND dx.is_primary = 1
JOIN patients p             ON p.patient_id = a.patient_id;

CREATE OR REPLACE VIEW pbi_fact_outpatient AS
SELECT v.visit_id,
       v.patient_id,
       v.visit_date,
       v.visit_type,
       v.icd10_code,
       CASE
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, v.visit_date) < 5  THEN '0-4'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, v.visit_date) < 15 THEN '5-14'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, v.visit_date) < 45 THEN '15-44'
           WHEN TIMESTAMPDIFF(YEAR, p.date_of_birth, v.visit_date) < 65 THEN '45-64'
           ELSE '65+'
       END AS age_group
FROM outpatient_visits v
JOIN patients p ON p.patient_id = v.patient_id;

-- Patients on each ward at midnight, for every day in 2024-2025 (bed occupancy).
CREATE OR REPLACE VIEW pbi_fact_ward_census AS
WITH RECURSIVE days AS (
    SELECT DATE('2024-01-01') AS d
    UNION ALL
    SELECT d + INTERVAL 1 DAY FROM days WHERE d < '2025-12-31'
)
SELECT days.d                         AS date,
       w.ward_id,
       COUNT(a.admission_id)          AS patients_at_midnight
FROM days
CROSS JOIN wards w
LEFT JOIN admissions a
       ON a.ward_id = w.ward_id
      AND a.admitted_at < TIMESTAMP(days.d + INTERVAL 1 DAY)
      AND COALESCE(a.discharged_at, TIMESTAMP('2026-01-02 00:00:00')) > TIMESTAMP(days.d + INTERVAL 1 DAY)
GROUP BY days.d, w.ward_id;

CREATE OR REPLACE VIEW pbi_dim_ward AS
SELECT w.ward_id, w.name AS ward, d.name AS department, d.department_type, w.bed_count
FROM wards w JOIN departments d ON d.department_id = w.department_id;

CREATE OR REPLACE VIEW pbi_dim_diagnosis AS
SELECT icd10_code, description, category FROM icd10_codes;

CREATE OR REPLACE VIEW pbi_dim_patient AS
SELECT patient_id, CASE sex WHEN 'M' THEN 'Male' ELSE 'Female' END AS sex, district FROM patients;

-- dim_date: use data/model/dim_date.csv, or create the calendar in Power BI
-- with:  dim_date = CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2025, 12, 31 ) )
