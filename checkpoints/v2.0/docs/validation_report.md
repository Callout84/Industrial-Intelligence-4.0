# Relatório de validação — Titanium Industrial v2.0

**Data:** 29/12/2026. **Status:** versão privada, pronta para revisão e publicação somente com autorização.  
**SHA-256 do HTML final:** `952f9c888c16a13979611bae7a42754eb54237d00a441c392d9cd59f09799df3` (5.295.682 bytes).

| Suíte executada | Resultado |
|---|---|
| Controles SQL sobre a base sintética | 14/14 sem violações |
| Pytest de ETL, dados, modelos, cenários e pesquisa operacional | 36 aprovados, 80 subtestes de paridade Python/JS |
| QA independente de dados, benchmarks, cálculos e navegador | 88/88 aprovadas |
| Teste suplementar de tooltip real por mouse e toque | 2/2 aprovadas |
| Reprodução isolada do pipeline e frontend | 23/23 artefatos analíticos idênticos e HTML final byte a byte |
| Execução local do notebook (sem instalação remota) | 10 células de código e 2 figuras Plotly validadas |
| GitHub Pages e Colab remoto | Não publicados / não executados nesta entrega |

As suítes são parcialmente sobrepostas; os números não representam testes mutuamente exclusivos. O warning de descontinuação de API de plugin terceiro do Pytest não produziu falha.

## Cobertura e critérios

- SQLite `integrity_check`, chaves estrangeiras, granularidade, rejeição controlada de cinco inconsistências, consistência de produção, horas, folha, finanças e 564 × 20 medidas da agregação.
- Reconciliação das métricas AI4I, exclusões de atributos de vazamento, seleção de modelos em desenvolvimento e holdout separado. NASA: divisão por motor e métricas agregadas, sem redistribuição de arquivos não licenciados.
- 80 conjuntos de entradas comparando cálculo, estratégias e otimização em Python e JavaScript, mais invariantes aleatórias, casos extremos e restrições de jornada. SimPy e CP-SAT com testes separados.
- Navegação dos oito módulos; filtros de mês, linha e equipamento; exportação CSV com registros conferidos, PNG de gráfico e cenário JSON; legendas e tooltip reais.
- WebGL 2.0 via Chromium software renderer: 12 ativos, seleção por raycast com eventos de ponteiro, visão aérea, zoom, rotação, alternância de modo e transição calculada dos estados. Fallback 2D com WebGL desabilitado, seleção real por toque e gráficos de sensores funcionais.
- Viewports 1920×1080, 1280×720, 768×1024 e 390×844; menu recolhível e gráficos sem transbordamento após correção. Nenhum erro de página JavaScript ou requisição HTTP externa na suíte offline.

## Correções de QA

1. A primeira verificação de um controle numérico falhou porque a interação automatizada preenchia o campo sem disparar o evento de alteração. Foi corrigido o teste e aprimorada a atualização imediata dos controles.
2. A avaliação de rótulo de KPI encontrou diferença de capitalização CSS com valores numéricos iguais; o teste foi ajustado para inspecionar o rótulo sem depender da caixa.
3. Durante expansão do menu em 1280 px, a SVG antiga do Plotly podia transbordar por alguns centenas de milissegundos. Aplicou-se contenção de overflow horizontal apenas nos painéis de gráficos e executou-se novamente a jornada completa, inclusive mouse/toque. A versão final testada mantém largura correta.
4. Foi corrigida a variável do harness que sombreava a instância do navegador, e a verificação de encerramento foi repetida.
5. O ensaio de reprodução foi repetido após criar a pasta de documentação automaticamente.

**Evidência:** [QA independente e SHA](qa_independent.json), [tooltips](qa_tooltips.json), [reprodução](reproducibility.md), [notebook](notebook_validation.md), [auditoria de dados](../data/quality_audit.json), [benchmark](../data/gold/maintenance_benchmark.json). Capturas do navegador estão em `assets/qa-*.png`.

## Limites

O navegador foi testado local/offline em Chromium com renderização gráfica via software; não é garantia de desempenho em todos os aparelhos reais, navegadores ou drivers. A visualização 2D está disponível como alternativa. A precisão dos modelos não foi validada em uma fábrica real. A interface de cenário não certifica escalas individuais legais, e não há telemetria. Dados, modelos e resultados não apoiam decisões reais de manutenção ou segurança.

## Material demonstrativo

Capa editorial de 1.600 × 900 px gerada com uma captura real da interface final. GIF autêntico de 1.920 × 1.080, 12 fps, 156 quadros e 13 segundos, 2.042.507 bytes. Inclui mudanças de câmera, alternância 2D/3D, seleção de máquina, controle de efetivo e mudança da condição calculada. Os quadros foram decodificados e visualmente inspecionados. O relatório [demo_metadata.json](demo_metadata.json) vincula o GIF ao SHA do HTML final e registra zero erros de página/requisições externas durante a gravação.
