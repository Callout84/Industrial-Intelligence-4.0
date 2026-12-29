# Como interpretar a plataforma

O problema central é comparar a mesma fábrica sob hipóteses diferentes de jornadas, cobertura de postos e capacidade. A pergunta correta não é se a reforma melhora ou piora automaticamente a produtividade, mas **sob quais premissas** um arranjo manteria o atendimento da demanda, reduziria o custo unitário ou exigiria reforço de equipe/automatização.

- **Produção:** comparar unidades planejadas, realizadas, boas e rejeitadas. Menor jornada pode reduzir horas disponíveis sem reduzir salários; contratação, demanda, produtividade/hora e automação alteram a restrição de capacidade.
- **Capacidade e cobertura:** verificar simultaneamente máquinas e funções; uma equipe maior não resolve necessariamente gargalo físico ou de qualidade. Capacidade ociosa não significa necessariamente desperdício; pode existir por demanda baixa, falta de insumo ou paradas.
- **Manutenção:** disponibilidade, duração e frequência de falhas são indicadores históricos sintéticos. MTBF/MTTR dependem de eventos observados; ausência de falhas no recorte não significa confiabilidade infinita.
- **Qualidade:** taxa de rejeição usa produzidas como denominador. OEE combina disponibilidade, desempenho e qualidade; não é margem financeira nem índice de bem-estar.
- **Financeiro:** margem é lucro operacional dividido pela receita quando positiva; custo por unidade usa unidades boas conforme premissa documentada. Custos de investimentos e contratação podem afetar o horizonte e devem ser contabilizados uma única vez conforme sua natureza.
- **Bem-estar:** absenteísmo, tempo de jornada e dias de descanso são fatores de planejamento, não diagnósticos médicos nem comprovação de melhoria de saúde.

Os dados gerados ilustram conceitos. Não se estimam efeitos causais, não há evidência de produtividade de empresas brasileiras e nenhuma projeção representa resultado garantido. Os indicadores e gráficos devem indicar claramente unidade, período, origem e contexto (histórico simulado ou cenário).

## Resultado histórico sintético: 2025 vs 2026 (jan–nov)

Comparação homogênea, **anterior à transição da EC 141**. O gerador não inclui o período pós-16/12/2026. Fonte calculada diretamente de `fact_machine_day` com [script SQL/Python](../scripts/executive_report.py), [valores completos](executive_metrics.json).

| Indicador | Jan–nov 2025 | Jan–nov 2026 |
|---|---:|---:|
| Demanda (unidades) | 1.650.996 | 1.711.630 |
| Unidades boas | 1.310.402 | 1.317.077 |
| Atendimento (boas/demanda) | 79,37% | 76,95% |
| OEE | 77,41% | 77,82% |
| Rejeição | 1,81% | 1,81% |
| Receita | R$ 33.381.698,00 | R$ 33.549.707,00 |
| Custo | R$ 18.895.376,60 | R$ 18.974.096,32 |
| Custo por unidade boa | R$ 14,42 | R$ 14,41 |
| Margem operacional modelada | 43,40% | 43,45% |

- O OEE sobe cerca de 0,41 ponto percentual, mas a demanda cresce mais rapidamente que as unidades boas e o atendimento cai 2,42 pontos percentuais.
- Em 2026, usinagem tem o maior custo por unidade boa (R$ 21,02) e o menor atendimento relativo (76,60%); embalagem tem R$ 10,52 por unidade boa e atendimento de 77,32%. As famílias de produtos e preços são distintas, logo custo unitário entre famílias não é medida isolada de eficiência.
- A margem positiva decorre dos preços e custos hipotéticos; não é evidência de margem típica da indústria brasileira. Custos e receitas simulados não incluem necessariamente todos os itens de uma DRE real.

O resultado sugere investigar gargalos simultaneamente por linha, demandas, disponibilidade e capacidade. Não permite atribuir mudança à reforma, pois não há observações pós-transição. Use o simulador para hipóteses e valide com dados reais antes de decidir.
