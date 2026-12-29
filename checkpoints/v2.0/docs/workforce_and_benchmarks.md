# Workforce Intelligence e benchmarks — métodos, fontes, limites
**Industrial Intelligence 4.0 · Titanium Industrial · consulta documental 29/12/2026**

Este projeto usa uma empresa fictícia; os dados de sua operação e seus empregados foram gerados sinteticamente. Não são folha de pagamento, registros de produção, sensores, telemetria ou resultados de uma fábrica real. O simulador é contrafactual aritmético: examine alternativas, não efetue mudanças na produção nem adote escalas a partir dele.

## 1. Referência constitucional e premissas trabalhistas

Fonte primária: [Emenda Constitucional nº 141, de 16/10/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm), promulgada e publicada no DOU, edição extra de 16/10/2026. Consulte os respectivos artigos completos para aplicação jurídica. A [CLT compilada](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) é referência complementar; sua interpretação deve respeitar a Constituição e a negociação coletiva aplicável.

| Cenário de estudo | Referência temporal geral | Premissas do exemplo |
|---|---|---|
| 44 h · 6×1 | Comparação histórica antes da transição de 16/12/2026 | 5 dias de 8 horas + 1 dia de 4 horas; 1 descanso. **Não é opção apresentada como regime geral vigente em 29/12/2026.** |
| 42 h · transição | 16/12/2026 a 15/12/2027 | A nova regra de dois repousos semanais já produz efeitos; para ilustrar 42 h em cinco dias, o cenário assume ACT/CCT que permite a distribuição de 8h24 diárias. Sem essa hipótese, o controle marca o cenário inválido; 40 h exemplifica a alternativa mais conservadora. |
| 40 h · 5×2 | Limite geral a partir de 16/12/2027; 40h pode ser adotada antes | Cinco dias de 8 horas, dois de descanso. |

- Arts. 2 e 4 EC: a redução deve manter os salários, inclusive pisos, e a transição não reduz proporcionalmente jornadas previamente fixadas em até 40h. No modelo, o salário contratado é constante, independentemente da carga horária.
- Art. 3: disposições coletivas incompatíveis perdem efeito após dois meses da publicação. Art. 7 permite ampliação negociada da jornada diária durante a etapa de 42h, respeitando o descanso.
- Art. 1, §§2–3: há hipóteses de compensação coletiva de repousos e regimes diferenciados; a compensação deve observar a média mensal de dois repousos por semana e ao menos um descanso dentro da semana. O cenário usa duas folgas semanais fixas e **não** modela compensação mensal.
- Art. 8: regra especial para empregado graduado de remuneração mensal a partir de 2,5 vezes o teto do RGPS, preservadas as regras de repouso. Não é aplicada a esta fictícia equipe operacional. Empregados públicos são expressamente excluídos da hipótese do artigo.
- Arts. 5 e 9: possibilidade de mitigação transitória por lei complementar para MEI/MPE e regime de aditamento para determinados contratos públicos em curso. Não são aplicados neste exercício.
- A alteração constitucional não revoga automaticamente regimes especiais, como 12×36 ou turnos ininterruptos de revezamento (CF art. 7, XIV, regra de seis horas salvo negociação coletiva). A fábrica fictícia tem **turnos fixos, não revezamento contínuo**; escala individual, jornada noturna, pausas obrigatórias, descanso intrajornada/interjornada e convenções específicas não foram montados nem auditados.
- No exemplo, horas extras são solicitadas por trabalhador/semana, com teto conservador de 2h extras/dia e 10h trabalhadas/dia, restrição adicional de capacidade física compartilhada das células. Esse teto é soma de limites diários. Multiplicador econômico mínimo ilustrativo 1,5. Não substitui divisor oficial da folha, regras de banco de horas, encargos ou demais parcelas legais.
- Excedentes, turnos fisicamente incompatíveis (42h × 3 turnos de 8h24, por exemplo) e falta de negociação coletiva no cenário escolhido devolvem `valid=false` e justificativa. Ainda se apresentam cálculos ilustrativos, claramente inválidos; não constituem recomendação de uma escala real. Não há selo de conformidade.

A EC prevê repouso preferencialmente aos domingos, preservação nominal e regras especiais. O simulador não identifica automaticamente convenções, sindicatos, categorias ou legislação posterior. **Não é aconselhamento jurídico, trabalhista, financeiro ou de segurança industrial.** Antes de qualquer uso profissional, consulte assessoria trabalhista habilitada e o instrumento coletivo.

## 2. Simulador semanal (modelos distintos dos registros históricos)

### Calibração sintética inicial
Os parâmetros são aproximações sobre 1.225 dias úteis dos dados fictícios históricos de 2023–2026, não estimativas de uma fábrica real.

- 12 células paralelas, não série (quatro por família de produto), nominal agregada 404 unidades/hora equivalente. Não somar outputs de etapas seriais. 60 funcionários inicialmente (48 operadores, 6 manutenção, 6 qualidade); 2 operadores/célula/turno, 3 de manutenção e 3 de qualidade por turno.
- Almoxarifado/doca representam setor auxiliar conceitual/contratado. Não se atribuem empregados históricos inexistentes. Ao escolher participação positiva de logística no simulador, passa-se a exigir um posto de logística por turno, dentro do quadro hipotético.
- Demanda de referência = seis vezes a média diária histórica (34.217 unidades). Utiliza-se a **mesma demanda semanal** na comparação 44/42/40 para não confundir variação de jornada com variação de pedidos.
- Ausência 5,0564%; disponibilidade mecânica 94,6521%; rejeição 1,8156%; produtividade base observada no sintético 29,31446 por célula/h efetivamente rodada (87,073% da taxa nominal combinada 33,6667).
- Preço R$25,47709/un. boa, material R$11,34789/un. produzida, razão ponderada das famílias fictícias. Custo semanal fixo aproximado R$35.556,00 = 6 × média diária de energia + manutenção + overhead. Não confundir este cenário com contabilização histórica ou previsão de margem.
- Salário mensal hipotético uniforme R$3.120 (equivalente R$720/semana via 12/52). Contratação = evento único R$1.400 por empregado na semana analisada; automação = custo adicional semanal de R$5.000 a 100% da hipótese de automação. Não representam pesquisa de preço.

### Fórmulas
1. Quadro = atuais + contratados; pesos de funções são normalizados e arredondados pelo método de maiores restos, preservando o total.
2. Postos operacionais = teto(2 × 12 × turnos × (1 − 0,35 × automação)). Manutenção/qualidade = 3 × turnos. Logística = turnos, somente quando ativada. Presenças esperadas = efetivo alocado × (1 − ausência). Cobertura = menor razão presença/postos, limitada a 100%: gargalo de função essencial.
3. Horas potenciais = 12 × turnos × (jornada + extras efetivas); horas disponíveis = potenciais × cobertura × disponibilidade mecânica. Sobre a janela física de 24h, nenhuma garantia de escala, intervalos ou cobertura por horário é inferida.
4. Taxa máxima/célula = nominal × (1 + 0,15 × automação). Taxa efetiva = taxa máxima × mínimo(1, fator histórico × (1 + variação de produtividade)). A produtividade pode cair ou subir separadamente da mudança de jornada: **não há efeito causal presumido da redução de jornada**.
5. Capacidade bruta = piso(horas disponíveis × taxa efetiva). Produção bruta = mínimo(capacidade, teto(demanda/(1 − rejeição))); boas = piso(brutas × (1 − rejeição)). Sem demanda, produção zero; rejeição teórica total implica não iniciar produção no exercício. Ociosidade = capacidade − brutas; preenchimento = boas/demanda.
6. OEE aproximado = (cobertura × disponibilidade) × (brutas / horas disponíveis × inverso da taxa máxima) × (boas/brutas). Diferente de OEE histórico: a disponibilidade efetiva inclui falta de cobertura, e desempenho inclui inatividade pela falta de demanda. Indicador é comunicável apenas como proxy do cenário.
7. Receita = boas × preço; custo = folha semanal + custo de horas extras + contratação + custo parcial de automação + custo fixo + brutas × material. Extra = quadro × salário semanal / horas contratadas × multiplicador × horas extras (aproximação econômica, não cálculo legal de folha). Margem = lucro/receita, custo/unidade = custo/boas, ambos indisponíveis se denominador zero.
8. Estado visual agregado: crítico se regras falham ou cobertura <80%, disponibilidade <75% ou atendimento <80%; atenção se qualquer dos três <95%; normal em demais casos. São limites ilustrativos de pressão operacional, não probabilidade de falha, nem alarmes médicos, nem instrução de operação de máquina. O estado normal não significa conformidade jurídica ou segurança.

A automação modelada pode reduzir postos operacionais agregados em até 35% e elevar taxa nominal até 15%, hipóteses contrafactuais sem evidência externa. O simulador mantém o quadro contratado por padrão, não recomenda desligamentos. As mudanças de condições dos trabalhadores, como bem-estar, fadiga, saúde e segurança, **não** são quantificadas por falta de dados válidos. Horas, folgas e ausência são proxies de planejamento, não medidas de bem-estar.

### Comparações e otimização
`compare()` compara quadro mantido, contratações estimadas para manter horas do antigo teto de 44h, redistribuição proporcional aos postos necessários (se já alinhado, sem ganho) e automação +15 p.p. bounded. `optimize()` enumera alternativas determinísticas: 0–40 contratações; automação atual, +15 ou +30 p.p. (limitada); extras 0, solicitadas ou até 4h. Busca menor custo semanal entre cenários válidos com demanda atendida e cobertura ≥95%; em caso de inviabilidade, mostra alternativa de maior atendimento, depois cobertura e menor custo, **sem declarar a meta alcançada**. Não é prova de ótimo global sobre todas as escalas. No exemplo inicial, 246 alternativas, nenhuma alcança ambas metas de atendimento e cobertura. Não usa ML para determinar produtividade de pessoas.

## 3. Benchmarks de manutenção preditiva — separados
`data/gold/maintenance_benchmark.json` contém métricas de modelos de referência externos, **sem qualquer vínculo com sensores ou máquinas fictícias**. Os modelos não são usados para alterar a maquete ou estimar risco de máquina específica. As condições exibidas no histórico foram simuladas pelo ETL do projeto; no simulador derivam apenas dos parâmetros de capacidade.

### UCI AI4I 2020
- [Dataset/documentação e licença](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset), DOI [10.24432/C5HS5C](https://doi.org/10.24432/C5HS5C); AI4I 2020 Predictive Maintenance Dataset (2020), UCI Machine Learning Repository; S. Matzka, *Explainable Artificial Intelligence for Predictive Maintenance Applications*. Licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Download original 29/12/2026: [ZIP original](https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip). CSV original intacto em `data/bronze/reference/ai4i2020.csv` com SHA-256 registrado no JSON. Silver contém seleção de características e alvo (modificação); Gold exporta scores e classes no holdout (derivados).
- Sintético público, 10.000 observações sequenciais, seis atributos (tipo, temperaturas, rotação, torque, desgaste), alvo de falha no mesmo registro. Excluem-se identificadores UDI/Product ID e cinco rótulos de modos de falha (potenciais vazamentos). UDI serve somente para ordenar/particionar. Não existem IDs de equipamento nem datas reais.
- Bloco treino 1–5.800, desenvolvimento 6.001–7.800, holdout 8.001–10.000. Duas lacunas de 200 registros reduzem dependência local. Não se garante independência estatística nem generalização a máquinas diferentes. Normalização/encoding ajustados no treino; baseline classe majoritária, regressão logística balanceada, random forest; seleção pelo F1 do desenvolvimento, limiar fixo 0,5 (nenhum ajuste com holdout).
- Holdout random forest selecionado: precision 79,31%, recall 58,97%, F1 67,65%; AP 67,25%, ROC AUC 93,71%, Brier 0,01267; 23 VP, 6 FP, 16 FN, 1.955 VN. Frações referem-se a exemplos artificiais raros. Score de classe não tem calibração operacional e não quantifica chance futura de falha.

### NASA C-MAPSS FD001
- [NASA Open Data Portal, CMAPSS Jet Engine Simulated Data](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data). A documentação informa licença não especificada; **dados brutos, saídas por motor e pesos de modelos não são redistribuídos**. O ZIP original foi consultado temporariamente para o ensaio em 29/12/2026; guardam-se apenas código, hash, método e métricas agregadas.
- A. Saxena, K. Goebel, D. Simon, N. Eklund, *Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation*, PHM08, 2008. Dataset público simulado de motores aeronáuticos. Uma unidade é uma trajetória de ciclos, não máquina de chão de fábrica nem hora industrial. FD001 reúne 100 trajetórias de treinamento até falha, 100 de teste truncadas e RUL oficial em ciclos.
- Deriva RUL no treino como último ciclo − ciclo atual. Separa 80 motores para treino e 20 para desenvolvimento via GroupShuffleSplit com semente 42; escolhe prefixo pseudoaleatório por motor no desenvolvimento, não usou exemplos do mesmo motor nos dois conjuntos. Médias móveis dos cinco ciclos anteriores/inclusive, somente dentro de cada motor; não há janela futura, nem alvo/ID entre atributos. Baseline = mediana de duração dos 80 motores de treino − ciclo atual, truncada no zero. Comparou Ridge e RF, selecionou por RMSE desenvolvimento. Holdout usa última linha de cada motor do conjunto oficial; apenas métricas agregadas exportadas, sem ajuste em holdout. IDs dos conjuntos de treino e desenvolvimento pertencem ao mesmo conjunto de origem; IDs numéricos do teste oficial reiniciam em 1 e **não** identificam os mesmos motores.
- Random forest selecionado: MAE 20,9165 ciclos e RMSE 29,1580 em 100 motores de holdout. Sem faixas calibradas, validação externa industrial ou estimativa de vida útil das 12 máquinas fictícias. Falhas e vida útil não são diretamente transferíveis: mecanismos de degradação, unidades e domínios são distintos.

### Execução reproducível
`python -m src.models` recompõe classificação AI4I a partir do CSV local; mantém, quando presente, o relatório NASA previamente calculado (não reexecuta NASA sem o ZIP original). Para reproduzir também o ensaio NASA, obtenha o ZIP separadamente na origem oficial, consulte os termos e execute:
```bash
python -m src.models --nasa-zip /caminho/externo/CMAPSSData.zip
```
Não copie o ZIP ao repositório. O código não baixa o arquivo automaticamente e não salva seu conteúdo no projeto. Somente métricas agregadas reaparecem no JSON. Um relatório novo sem referência NASA disponível sinaliza ausência dessa execução. Para recompor cenários: `python -m src.scenario`. Para testes: `python -m unittest discover -s tests -p test_models_scenario.py`. Os testes conferem fórmulas, entradas extremas, condições inválidas, reconciliação de métricas, separação de ativos e paridade Python/JS em 80 conjuntos de entradas (cálculos/comparações/otimização).

**Conclusão:** resultados são experimentais, adequados para estudo de Python, estatística, modelagem, limitações de dados e decisões hipotéticas. Não orientam manutenção real, investimento, segurança física ou alterações contratuais.
