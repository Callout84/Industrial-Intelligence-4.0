PRAGMA foreign_keys=ON;
CREATE TABLE dim_calendar(
  date TEXT PRIMARY KEY, month TEXT NOT NULL, weekday INTEGER NOT NULL CHECK(weekday BETWEEN 0 AND 6),
  is_workday INTEGER NOT NULL CHECK(is_workday IN (0,1)), shift_hours REAL NOT NULL CHECK(shift_hours BETWEEN 0 AND 8)
);
CREATE TABLE dim_shift(shift_id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE dim_machine(
  machine_id TEXT PRIMARY KEY, name TEXT NOT NULL, line TEXT NOT NULL, product TEXT NOT NULL,
  x REAL NOT NULL,z REAL NOT NULL,ideal_rate_uph INTEGER NOT NULL CHECK(ideal_rate_uph>0),
  unit_price_brl REAL NOT NULL CHECK(unit_price_brl>0),unit_material_brl REAL NOT NULL CHECK(unit_material_brl>0),
  operators_per_shift INTEGER NOT NULL CHECK(operators_per_shift>0)
);
CREATE TABLE dim_employee(
  employee_id TEXT PRIMARY KEY, role TEXT NOT NULL CHECK(role IN ('Operação','Manutenção','Qualidade')),
  shift_id TEXT NOT NULL REFERENCES dim_shift,machine_id TEXT REFERENCES dim_machine,line TEXT NOT NULL,
  weekly_salary_brl REAL NOT NULL CHECK(weekly_salary_brl>0),
  CHECK((role='Operação' AND machine_id IS NOT NULL) OR (role!='Operação' AND machine_id IS NULL))
);
CREATE TABLE fact_workforce_day(
  date TEXT NOT NULL REFERENCES dim_calendar, employee_id TEXT NOT NULL REFERENCES dim_employee,
  scheduled_hours REAL NOT NULL CHECK(scheduled_hours>0),
  attended_hours REAL NOT NULL CHECK(attended_hours BETWEEN 0 AND scheduled_hours),
  wage_brl REAL NOT NULL CHECK(wage_brl>=0),
  PRIMARY KEY(date,employee_id)
);
CREATE TABLE fact_machine_day(
  date TEXT NOT NULL REFERENCES dim_calendar, machine_id TEXT NOT NULL REFERENCES dim_machine,
  planned_hours REAL NOT NULL CHECK(planned_hours>0), staffed_hours REAL NOT NULL CHECK(staffed_hours BETWEEN 0 AND planned_hours),
  run_hours REAL NOT NULL CHECK(run_hours BETWEEN 0 AND staffed_hours),
  downtime_hours REAL NOT NULL CHECK(downtime_hours BETWEEN 0 AND planned_hours),
  failures INTEGER NOT NULL CHECK(failures>=0),repair_hours REAL NOT NULL CHECK(repair_hours>=0 AND repair_hours<=staffed_hours),
  demand_units INTEGER NOT NULL CHECK(demand_units>=0), planned_units INTEGER NOT NULL CHECK(planned_units BETWEEN 0 AND demand_units),
  produced_units INTEGER NOT NULL CHECK(produced_units BETWEEN 0 AND planned_units),
  good_units INTEGER NOT NULL CHECK(good_units>=0),
  rejected_units INTEGER NOT NULL CHECK(rejected_units>=0 AND good_units+rejected_units=produced_units),
  ideal_hours REAL NOT NULL CHECK(ideal_hours>=0 AND ideal_hours<=run_hours+.00001),
  temperature_c REAL NOT NULL, vibration_mm_s REAL NOT NULL CHECK(vibration_mm_s>=0),power_kw REAL NOT NULL CHECK(power_kw>=0),
  labor_cost_brl REAL NOT NULL CHECK(labor_cost_brl>=0),material_cost_brl REAL NOT NULL CHECK(material_cost_brl>=0),
  energy_cost_brl REAL NOT NULL CHECK(energy_cost_brl>=0),maintenance_cost_brl REAL NOT NULL CHECK(maintenance_cost_brl>=0),
  overhead_cost_brl REAL NOT NULL CHECK(overhead_cost_brl>=0),revenue_brl REAL NOT NULL CHECK(revenue_brl>=0),
  cost_brl REAL NOT NULL CHECK(cost_brl>=0), margin_brl REAL NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('normal','attention','critical')),
  CHECK(abs(run_hours+downtime_hours-planned_hours)<.00001),
  CHECK(abs(cost_brl-labor_cost_brl-material_cost_brl-energy_cost_brl-maintenance_cost_brl-overhead_cost_brl)<.011),
  CHECK(abs(margin_brl-revenue_brl+cost_brl)<.011),
  PRIMARY KEY(date,machine_id)
);
CREATE INDEX idx_fact_machine_id_date ON fact_machine_day(machine_id,date);
CREATE INDEX idx_fact_emp_id_date ON fact_workforce_day(employee_id,date);
CREATE VIEW v_machine_monthly AS SELECT f.machine_id,c.month,
   ROUND(SUM(planned_hours),6) AS planned_hours,ROUND(SUM(staffed_hours),6) AS staffed_hours,
   ROUND(SUM(run_hours),6) AS run_hours,ROUND(SUM(downtime_hours),6) AS downtime_hours,
   SUM(failures) AS failures,ROUND(SUM(repair_hours),6) AS repair_hours,
   SUM(demand_units) AS demand_units,SUM(planned_units) AS planned_units,SUM(produced_units) AS produced_units,
   SUM(good_units) AS good_units,SUM(rejected_units) AS rejected_units,ROUND(SUM(ideal_hours),6) AS ideal_hours,
   ROUND(AVG(temperature_c),3) AS temperature_c,ROUND(AVG(vibration_mm_s),3) AS vibration_mm_s,
   ROUND(AVG(power_kw),3) AS power_kw,
   ROUND(SUM(labor_cost_brl),2) AS labor_cost_brl,ROUND(SUM(material_cost_brl),2) AS material_cost_brl,
   ROUND(SUM(energy_cost_brl),2) AS energy_cost_brl,ROUND(SUM(maintenance_cost_brl),2) AS maintenance_cost_brl,
   ROUND(SUM(overhead_cost_brl),2) AS overhead_cost_brl,ROUND(SUM(revenue_brl),2) AS revenue_brl,
   ROUND(SUM(cost_brl),2) AS cost_brl,ROUND(SUM(margin_brl),2) AS margin_brl,
   CASE WHEN SUM(run_hours)/SUM(planned_hours)<.65 THEN 'critical'
     WHEN SUM(run_hours)/SUM(planned_hours)<.83 THEN 'attention' ELSE 'normal' END AS status,
   COUNT(*) AS observations
FROM fact_machine_day f JOIN dim_calendar c ON f.date=c.date GROUP BY f.machine_id,c.month;
CREATE VIEW v_machine_latest AS WITH numbered AS(
   SELECT f.*,ROW_NUMBER() OVER(PARTITION BY machine_id ORDER BY date DESC) AS rn FROM fact_machine_day f
) SELECT * FROM numbered WHERE rn=1;
CREATE VIEW v_workforce_monthly AS
 SELECT c.month,e.role,e.shift_id,COUNT(DISTINCT f.employee_id) AS employees,
        SUM(f.scheduled_hours) AS scheduled_hours,SUM(f.attended_hours) AS attended_hours,
        ROUND(SUM(f.wage_brl),2) AS wage_brl,
        1-SUM(f.attended_hours)/NULLIF(SUM(f.scheduled_hours),0) AS absenteeism
 FROM fact_workforce_day f JOIN dim_employee e USING(employee_id) JOIN dim_calendar c USING(date)
 GROUP BY c.month,e.role,e.shift_id;
-- Aggregate numerators/denominators before deriving ratios; never average percentages.
CREATE VIEW v_machine_kpis AS
 SELECT machine_id,month,produced_units,good_units,planned_units,demand_units,
   run_hours/NULLIF(planned_hours,0) AS availability,
   staffed_hours/NULLIF(planned_hours,0) AS coverage,
   ideal_hours/NULLIF(run_hours,0) AS performance,
   1.0*good_units/NULLIF(produced_units,0) AS quality,
   run_hours/NULLIF(planned_hours,0)*ideal_hours/NULLIF(run_hours,0)*good_units/NULLIF(produced_units,0) AS oee,
   run_hours/NULLIF(failures,0) AS mtbf_hours,
   repair_hours/NULLIF(failures,0) AS mttr_hours,
   1.0*rejected_units/NULLIF(produced_units,0) AS rejection_rate,
   cost_brl/NULLIF(good_units,0) AS unit_cost_brl,
   margin_brl/NULLIF(revenue_brl,0) AS operating_margin,
   margin_brl
 FROM v_machine_monthly;
