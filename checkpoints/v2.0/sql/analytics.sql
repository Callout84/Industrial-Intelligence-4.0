-- Industrial Intelligence 4.0 — consulta executiva mensal para BI; taxas ponderadas.
-- Sem parâmetros externos; ajuste limites de mês no primeiro CTE.
WITH recorte AS(
  SELECT * FROM v_machine_monthly WHERE month BETWEEN '2023-01' AND '2026-11'
), resumo AS (
  SELECT month,SUM(demand_units) demand_units,SUM(planned_units) planned_units,SUM(produced_units) produced_units,
         SUM(good_units) good_units,SUM(rejected_units) rejected_units,
         SUM(planned_hours) planned_hours,SUM(staffed_hours) staffed_hours,SUM(run_hours) run_hours,
         SUM(ideal_hours) ideal_hours,SUM(failures) failures,SUM(repair_hours) repair_hours,
         SUM(cost_brl) cost_brl,SUM(revenue_brl) revenue_brl,SUM(margin_brl) margin_brl
  FROM recorte GROUP BY month
)
SELECT *,
  run_hours/NULLIF(planned_hours,0) availability,
  staffed_hours/NULLIF(planned_hours,0) coverage,
  ideal_hours/NULLIF(run_hours,0) performance,
  1.0*good_units/NULLIF(produced_units,0) quality,
  run_hours/NULLIF(planned_hours,0)*ideal_hours/NULLIF(run_hours,0)*good_units/NULLIF(produced_units,0) oee,
  run_hours/NULLIF(failures,0) mtbf,
  repair_hours/NULLIF(failures,0) mttr,
  1.0*rejected_units/NULLIF(produced_units,0) rejection_rate,
  cost_brl/NULLIF(good_units,0) unit_cost_brl,
  margin_brl/NULLIF(revenue_brl,0) operating_margin,
  LAG(good_units) OVER(ORDER BY month) previous_month_good_units
FROM resumo ORDER BY month;
