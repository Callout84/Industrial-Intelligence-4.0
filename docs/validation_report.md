# Living Factory v2.2 — Relatório de validação

Data: 29/12/2026. Forma de entrega: HTML estático privado, sem publicação.

- **HTML final:** SHA-256 `677c34adcdfd0c84f7112ccce9be35d8e7232193966c793794301e70e63607b3`, 5.353.926 bytes.
- **Backup v2.1:** SHA-256 `309d1c4f38d5a49e2c5ba6eb22381853187848e3cea459219993c212ad22de4e`, 5.315.390 bytes, idêntico à versão fornecida.
- **Preservação:** quatro blocos originais idênticos (Plotly, Three.js, dados + benchmarks incorporados e calculadora semanal). 564 agregações mensais por máquina, 12 equipamentos, oito módulos e dois benchmarks continuam presentes. Não foi refeito o banco ou reestimado ML.
- **QA independente:** 97/97 verificações aprovadas no HTML final, sem erros JavaScript/console e sem requisições HTTP externas. Ver `qa_living.json`.
- **Temporal:** 2.250 cenários válidos, 450 inválidos e 258.000 quadros amostrados (Node, `temporal_validation.json`); suíte complementar 59 cenários / 16.107 quadros (`qa_temporal_math.json`). Não tratar esses conjuntos como mutuamente exclusivos.
- **Reconciliação:** nas jornadas 44h, 42h e 40h, quantidades físicas e custos reproduzidos até o minuto 10.080 conferem com os totais da calculadora original. O cenário inválido não gera atividade. No sábado conceitual testado, transição 44h→40h no mesmo minuto alterou 12 equipamentos em movimento para zero, com ausência de operadores e fluxo nessa folga. Salário semanal permaneceu inalterado.
- **Interações reais:** clique e arraste no canvas WebGL, zoom por roda, vista aérea, seletor de setor, seleção de máquinas, reprodução, pausa, reinício, busca por dia/turno/minuto, velocidades 1/2/5/10, mudança da jornada dentro da tela cheia e retorno do painel foram executados. Durante a pausa, o relógio e os pixels renderizados ficaram estáticos; na folga o relógio avançou sem produção ou movimento das máquinas.
- **Responsividade:** testados 1920, 1280, 768 e 390 px, com seleção por toque em fallback sem WebGL. Gráficos, filtros, navegação, legendas, otimização de cenários, exportação CSV/PNG/JSON retestados.
- **Limites:** Chromium com renderização WebGL via software foi o ambiente de QA; desempenho real depende de hardware/driver. Imagens e animações constituem maquete conceitual proporcional, não uma reconstrução física validada ou escala individual. Não há telemetria nem monitoramento de trabalhadores.

Detalhes e resultados brutos: `qa_living.json`, `build_manifest.json`, `qa_temporal_math.json`, `temporal_validation.json`. Reproduza o HTML com `python scripts/build_living.py`; não depende de servidor para usar.

## Demonstração real da versão final

A gravação é uma captura da interface em Chromium offline, com interação real nos controles, e não um vídeo gerado de uma fábrica fictícia independente do dashboard. Inclui visão de toda a planta, aproximadamente 4,2 s de aproximação do setor Montagem, turno ativo de 6×1, mudança em tela cheia para 5×2 no mesmo sábado, repouso e retorno à operação na segunda-feira. Foram registrados 79 quadros reais do compositor durante o movimento, 73 distintos, com mudanças nos braços, caminhantes, robôs, produtos e empilhadeira. A captura foi reamostrada para 12 fps; 163 quadros com artefato de margem preta do capturador foram corrigidos preservando toda a área de conteúdo original, e os 260 quadros decodificados foram verificados sem margens indevidas.

- MP4: 1280×720, 12 fps, 260 quadros, 21,67 s.
- GIF: 960×540, 148 quadros, 12,33 s.
- Capa: 1600×900, composta com captura autêntica do HTML final.

Consulte `media_metadata.json` para hashes e referências dos segmentos. Sem trilha sonora e sem telemetria.
