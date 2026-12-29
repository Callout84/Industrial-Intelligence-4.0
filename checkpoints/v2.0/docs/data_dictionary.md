# Dicionário de dados — Industrial Intelligence 4.0

**Todos os registros operacionais são sintéticos.** Asterion Componentes Industriais é uma fábrica fictícia para fins didáticos. Não existem sensores conectados, empregados identificáveis, contratos reais ou monitoramento em tempo real. Os dados públicos de referência não são unidos aos registros da fábrica nem utilizados como medições dela.

## Granularidade, cobertura e camadas

- Calendário diário de 01/01/2023 a 30/11/2026 (47 meses, período anterior à transição de 42 h).
- O cenário histórico modela expediente de segunda a sábado em dois turnos fixos, 8 h por pessoa/turno de segunda a sexta e 4 h aos sábados, somando 44 h de trabalho normal por semana. Domingos sem operação. Por simplificação didática, **feriados não são modelados** e horários de entrada/saída, intervalos e escalas individuais legais não são certificados.
- 12 estações autônomas e paralelas em três grupos, com quatro estações por grupo. Cada estação contabiliza unidades completas de sua própria família de produto. Não se somam etapas seriais de uma mesma peça; a quantidade total reúne unidades acabadas heterogêneas.
- 60 trabalhadores fictícios (48 operadores, 6 de manutenção e 6 de qualidade), divididos entre dois turnos fixos. A distribuição é estável ao longo de todo o período.
- 1.225 dias de expediente; 14.700 observações máquina-dia válidas; 73.500 observações trabalhador-dia; 564 observações máquina-mês.
- **Bronze:** CSVs íntegros gerados com semente 42, incluindo cinco registros inválidos controlados.
- **Silver:** exclusão de duplicata, rejeição de campo nulo, data inválida, chave órfã e quantidade negativa, com trilha individual em `data/silver/rejected_machine_day.csv`. Apenas o histórico sintético tem essas injeções para demonstrar controles.
- **Gold:** banco relacional `data/industrial.sqlite` com chaves, índices, CHECKs, consultas e views; agregados em `data/gold`, Excel e payload estático. As linhas de sensores no dashboard compreendem os últimos 90 dias de calendário (apenas dias de operação).

## Modelo dimensional

| Tabela | Chave | Descrição |
|---|---|---|
| dim_calendar | date | calendário e duração normal por turno |
| dim_shift | shift_id | T1 e T2: turnos fixos independentes, não turnos ininterruptos de revezamento |
| dim_machine | machine_id | estação autônoma, capacidade e preços hipotéticos |
| dim_employee | employee_id | colaborador fictício sem nome/dados pessoais |
| fact_machine_day | date,machine_id | produção, capacidade, sensores e valores sintéticos por estação/dia |
| fact_workforce_day | date,employee_id | escala, presença e salário semanal equivalente distribuído por dia |
| v_machine_monthly | machine_id,month | somas aditivas e médias de sensores por mês |
| v_machine_latest | machine_id | estado calculado no dia mais recente de expediente |
| v_workforce_monthly | month,role,shift_id | horas, número de trabalhadores, folha e absenteísmo |
| v_machine_kpis | machine_id,month | razões calculadas das somas mensais |

### Dimensões

| Campo | Tipo/unidade | Semântica |
|---|---|---|
| date, month | ISO 8601 texto | data e competência YYYY-MM |
| weekday | inteiro 0–6 | segunda = 0, domingo = 6 |
| is_workday | 0/1 | expediente sintético |
| shift_hours | horas | jornada do turno no dia |
| shift_id, name | texto | identificador e rótulo |
| machine_id,name,line,product | texto | M01–M12; grupo e família de produto |
| x,z | unidades da maquete | coordenadas conceituais, não localização física |
| ideal_rate_uph | unidades/hora | limite ideal da estação (20–48) |
| operators_per_shift | pessoas | 2 operadores por estação/turno |
| unit_price_brl | BRL/unidade boa | valor de venda hipotético |
| unit_material_brl | BRL/unidade produzida | insumo consumido também por unidades rejeitadas |
| employee_id,role | texto | E001–E060; Operação, Manutenção, Qualidade |
| dim_employee.machine_id | texto/nulo | nulo para pessoal compartilhado da linha |
| weekly_salary_brl | BRL/semana | custo salarial carregado ilustrativo, R$ 720/semana por empregado, não referência de mercado |

### fact_workforce_day

| Campo | Unidade | Semântica |
|---|---|---|
| scheduled_hours | horas/pessoa | total normal programado |
| attended_hours | horas/pessoa | zero ou jornada integral; ausência aleatória sintética com sazonalidade |
| wage_brl | BRL | custo alocado por dia, proporcional a horas planejadas e preservado em caso de ausência |

### fact_machine_day

| Campo | Unidade | Semântica |
|---|---|---|
| planned_hours | h-máquina | soma dos dois turnos fixos |
| staffed_hours | h-máquina equivalentes | horas de operadores presentes divididas por dois postos por estação/turno; aproximação, não escala nominal |
| run_hours | h-máquina | tempo efetivo sintético, limitado por equipe, reparo, setup e demanda |
| downtime_hours | h-máquina | planejadas menos efetivas: inclui falta de demanda, ausência, setup e falhas; **não somente paradas por avaria** |
| failures | contagem | incidentes aleatórios sintéticos em dia com equipe disponível |
| repair_hours | horas | duração da manutenção corretiva gerada, limitada por horas de equipe |
| demand_units | unidades | pedidos hipotéticos do dia |
| planned_units | unidades | mínimo entre demanda e capacidade ideal programada |
| produced_units | unidades | produção bruta, incluindo rejeitadas |
| good_units | unidades | produção aprovada |
| rejected_units | unidades | itens rejeitados |
| ideal_hours | h-máquina | produzido ÷ taxa ideal da estação |
| temperature_c | °C | sensor sintético influenciado por regime e condição do dia |
| vibration_mm_s | mm/s | indicador sintético de vibração; não norma de segurança |
| power_kw | kW | potência média sintética durante operação |
| labor_cost_brl | BRL | operadores próprios + parcela de suporte da linha; soma reconciliada com folha |
| material_cost_brl | BRL | produção bruta × custo de material unitário |
| energy_cost_brl | BRL | potência × horas de operação × tarifa fictícia R$ 0,89/kWh |
| maintenance_cost_brl | BRL | custo diário de base mais custo por incidente e duração |
| overhead_cost_brl | BRL | taxa horária fictícia de custo fixo × tempo planejado |
| revenue_brl | BRL | produção boa × preço hipotético, assume venda integral sem tempo de estoque |
| cost_brl | BRL | soma de mão de obra, materiais, energia, manutenção e overhead |
| margin_brl | BRL | receita menos custos operacionais modelados, não lucro contábil |
| status | enum | critical se operação <65% do planejado ou reparo de falha ≥1,8 h; attention se <83%, incidente, temperatura ≥67 °C ou vibração ≥3,1 mm/s; normal caso contrário. Limiares educacionais, não alertas de segurança. |

## Indicadores e ressalvas

Os denominadores são agregados antes de calcular razões. Denominadores iguais a zero geram NULL no SQL.

- Cobertura equivalente = Σ horas cobertas / Σ horas planejadas.
- Horas produtivas = Σ horas em operação; ociosidade de tempo = Σ planejadas − Σ efetivas. Capacidade teórica em unidades = Σ(planned_hours × ideal_rate_uph), capacidade ociosa em unidades frente à produção = Σ(planned_hours × ideal_rate_uph) − Σ(produced_units); essa diferença inclui demanda não solicitada, perdas de velocidade e tempo.
- Disponibilidade operacional = Σ run_hours / Σ planned_hours; engloba ausência e falta de demanda, além de falhas; portanto não equivale exclusivamente à disponibilidade técnica.
- Desempenho = Σ ideal_hours / Σ run_hours; qualidade = Σ good_units / Σ produced_units.
- OEE = disponibilidade × desempenho × qualidade. Quando há produtos com taxas ideais diferentes, o valor agrupado corresponde a um índice composto ponderado pelas razões acima, não à média dos OEE individuais nem a um cálculo de tempo ideal das unidades boas.
- Taxa de rejeição = Σ rejected_units / Σ produced_units.
- MTBF aproximado = Σ run_hours / Σ failures (sem censura formal de intervalos entre eventos).
- MTTR = Σ repair_hours / Σ failures. Falhas não são contadas quando não há equipe. Não há dados de trajetória de desgaste individual validados para estimar RUL ou probabilidade real de falha da fábrica.
- Custo unitário = Σ cost_brl / Σ good_units; margem operacional % = Σ margem / Σ receita.
- Ausências na dimensão de pessoal = 1 − Σ horas presentes / Σ horas escaladas.
- Sensores mensais são médias aritméticas por dia observado, não médias ponderadas pela duração. Os valores de potência em kW não são energia; para custo usa-se kW × h.
- Estado mensal: limiares calculados apenas pela disponibilidade da agregação (`critical` <65%; `attention` <83%); não representa o estado do último dia nem risco.

## Reprodutibilidade e integração

O arquivo `src/data_engine.py` permite gerar as camadas com `python src/data_engine.py`. SQLite mantém todas as chaves e integridade referencial. CSV UTF-8 com decimal ponto; valores monetários por registro arredondados a centavos. O arquivo Excel contém tabelas e controles consumíveis por BI, com os mesmos agregados Gold. A API estática é `data/dashboard_data.json`, alimentada por consultas SQLite, não por valores demonstrativos da interface.

`data/data_manifest.json` registra SHA-256 dos artefatos e `data/quality_audit.json` registra contagens e 14 controles SQL. O hash do contêiner XLSX pode variar por carimbo de horário; os dados lógicos permanecem reproduzíveis.
