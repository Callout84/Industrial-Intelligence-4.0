# Arquitetura — Titanium Industrial v2.0

```mermaid
flowchart LR
  S[Gerador sintético seed fixa] --> B[Bronze]
  R[AI4I benchmark isolado] --> BR[Bronze referência]
  B --> SI[Silver saneamento e registro de rejeitados]
  SI --> SQ[(SQLite · modelo dimensional)]
  SQ --> G[Gold · agregações e KPIs]
  BR --> ML[Validação ML separada]
  G --> X[Excel · CSV · Power BI]
  G --> J[JSON preparado]
  ML --> J
  J --> H[HTML estático]
  W[Premissas de jornada e custos] --> JS[Simulador JS]
  JS --> H
  H --> T[Three.js · maquete conceitual e planta 2D]
```

A base analítica central é SQLite; o navegador lê apenas o payload agregado exportado do banco. Não depende de servidor Python na execução da interface. O simulador usa cálculo local e não grava alterações sobre os dados históricos. Dados e resultados de modelos públicos permanecem em componentes separados. O gêmeo digital é um **modelo conceitual**, não um sistema conectado a CLP, SCADA, MES ou IoT; o estado histórico é derivado do registro escolhido e o estado de cenário decorre das premissas.

O layout é inspirado em centros industriais de operações sem copiar interfaces específicas. Os equipamentos independentes produzem famílias de peças diferentes; não se deve somar etapas consecutivas de uma mesma peça como produção extra. As áreas auxiliares são representações conceituais.

Exportações históricas são adequadas para BI e análise exploratória; para Power BI, importar as tabelas dimensionais e fatos do SQLite via conector ODBC/driver compatível, ou utilizar CSV/Excel. Categorias, identificadores e chaves temporais devem manter tipos e relacionamentos. As exportações de cenário não devem ser misturadas com o fato histórico.
