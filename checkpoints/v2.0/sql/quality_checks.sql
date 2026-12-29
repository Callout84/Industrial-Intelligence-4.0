-- Each row should return zero violations.
SELECT 'foreign_keys' AS check_name,COUNT(*) AS violations FROM pragma_foreign_key_check
UNION ALL SELECT 'production_balance',COUNT(*) FROM fact_machine_day WHERE produced_units!=good_units+rejected_units
UNION ALL SELECT 'hours_balance',COUNT(*) FROM fact_machine_day WHERE abs(planned_hours-run_hours-downtime_hours)>0.00001
UNION ALL SELECT 'staffed_vs_attendance',COUNT(*) FROM (
  SELECT f.date,f.machine_id,f.staffed_hours, SUM(w.attended_hours)*1.0/m.operators_per_shift AS implied_staffed
  FROM fact_machine_day f JOIN dim_machine m USING(machine_id) JOIN dim_employee e USING(machine_id)
  JOIN fact_workforce_day w ON w.employee_id=e.employee_id AND w.date=f.date
  GROUP BY f.date,f.machine_id HAVING abs(f.staffed_hours-implied_staffed)>0.00001
)
UNION ALL SELECT 'scheduled_hours',COUNT(*) FROM fact_machine_day f JOIN dim_calendar c USING(date)
  WHERE c.is_workday!=1 OR abs(f.planned_hours-c.shift_hours*2)>0.00001
UNION ALL SELECT 'cost_balance',COUNT(*) FROM fact_machine_day WHERE abs(cost_brl-labor_cost_brl-material_cost_brl-energy_cost_brl-maintenance_cost_brl-overhead_cost_brl)>0.011
UNION ALL SELECT 'margin_balance',COUNT(*) FROM fact_machine_day WHERE abs(margin_brl-revenue_brl+cost_brl)>0.011
UNION ALL SELECT 'unit_material_revenue',COUNT(*) FROM fact_machine_day f JOIN dim_machine m USING(machine_id)
  WHERE abs(material_cost_brl-produced_units*unit_material_brl)>0.011 OR abs(revenue_brl-good_units*unit_price_brl)>0.011
UNION ALL SELECT 'performance_capacity',COUNT(*) FROM fact_machine_day f JOIN dim_machine m USING(machine_id)
  WHERE f.ideal_hours > f.run_hours+.00001 OR abs(f.ideal_hours-f.produced_units*1.0/m.ideal_rate_uph)>0.00001
UNION ALL SELECT 'payroll_reconciliation',COUNT(*) FROM (
  SELECT f.date,f.total,w.total AS expected FROM
    (SELECT date,ROUND(SUM(labor_cost_brl),2) total FROM fact_machine_day GROUP BY date) f
    JOIN (SELECT date,ROUND(SUM(wage_brl),2) total FROM fact_workforce_day GROUP BY date) w USING(date)
   WHERE abs(f.total-w.total)>.011
)
UNION ALL SELECT 'employee_roles',COUNT(*) FROM dim_employee e JOIN dim_machine m USING(machine_id) WHERE e.role='Operação' AND e.line!=m.line
UNION ALL SELECT 'wrong_workday',COUNT(*) FROM fact_workforce_day f JOIN dim_calendar c USING(date) WHERE c.is_workday!=1 OR c.shift_hours!=f.scheduled_hours
UNION ALL SELECT 'machine_day_coverage',COUNT(*) FROM (
 SELECT c.date, COUNT(f.machine_id) n FROM dim_calendar c LEFT JOIN fact_machine_day f USING(date)
 WHERE c.is_workday=1 GROUP BY c.date HAVING n!=(SELECT COUNT(*) FROM dim_machine)
)
UNION ALL SELECT 'employee_day_coverage',COUNT(*) FROM (
 SELECT c.date,COUNT(f.employee_id) n FROM dim_calendar c LEFT JOIN fact_workforce_day f USING(date)
 WHERE c.is_workday=1 GROUP BY c.date HAVING n!=(SELECT COUNT(*) FROM dim_employee)
);
