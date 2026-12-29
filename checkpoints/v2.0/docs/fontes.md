# Fontes, licenças e segregação

**Consulta documental:** 29/12/2026. **Escopo industrial:** fábrica fictícia Asterion Componentes Industriais; não existem vínculos com uma operação, trabalhadores, sensores ou empresa real.

| Fonte | Natureza | Licença/disponibilidade | Finalidade |
|---|---|---|---|
| [UCI AI4I 2020 Predictive Maintenance](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset) · DOI [10.24432/C5HS5C](https://doi.org/10.24432/C5HS5C) | 10 mil registros de referência sintética, com sensores e rótulo de falha | CC BY 4.0 | Benchmark de classificação; separado da fábrica |
| [NASA CMAPSS Jet Engine Simulated Data](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data) e [recurso ZIP](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data/resource/5224bcd1-ad61-490b-93b9-2817288accb8) | Trajetórias de motores aeronáuticos simuladas até falha, com ciclos e RUL | Catálogo/recurso informa licença não especificada. Não redistribuir o original sem confirmação de permissão. | Referência metodológica para RUL; não é sensor de máquina da fábrica |
| [NASA C-MAPSS Aircraft Engine Simulator Data](https://data.nasa.gov/dataset/c-mapss-aircraft-engine-simulator-data) | Conjunto distinto de simulações de voos | Portal informa indisponibilidade de download de C-MAPSS/C-MAPSS40K; não confundir com o benchmark turbofan | Investigação documental |
| [EC nº 141/2026](https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc141.htm) | Alterações da Constituição e transição | Texto oficial, DOU 16/10/2026 | Contexto de cenários |
| [CLT compilada](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) | Consolidação das Leis do Trabalho | Texto oficial | Contexto, limitações e regimes especiais |

AI4I: atribuição ao autor Stephan Matzka (2020), UCI Machine Learning Repository. O dataset é sintético no próprio estudo de origem, não observações da Asterion. Licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Distinguir o arquivo original de qualquer transformação, divisão temporal e métricas produzidas. Consulte o manifesto de dados e o relatório de modelos para o arquivo efetivamente utilizado.

**Separação explícita:** os campos de sensores e produção da fábrica são gerados de maneira reproduzível a partir de hipóteses. Os resultados de modelos sobre AI4I ou C-MAPSS não são transferidos para os 12 equipamentos. O simulador não reescreve o histórico; cria resultados hipotéticos independentes. Não há telemetria, dados pessoais, localização de pessoas nem monitoramento em tempo real.

## Referência NASA efetivamente utilizada

O recurso oficial histórico FD001 (ZIP) foi obtido com sucesso para avaliação local. Como a licença de redistribuição não está especificada no catálogo consultado, o ZIP original, registros derivados por motor e estimadores treinados **não integram a entrega**. Somente as métricas agregadas, metodologia, código de reprodução e hash da origem são publicados no pacote privado. Para reexecutar, obtenha o arquivo separadamente da fonte oficial e use `python -m src.models --nasa-zip CAMINHO_DO_ZIP`. Sem o arquivo, preservam-se as métricas NASA do checkpoint existente, e somente o AI4I é reavaliado pelo comando normal.
