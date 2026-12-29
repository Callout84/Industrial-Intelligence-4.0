# Industrial Intelligence 4.0 | Living Factory v2.2

![Data Science](https://img.shields.io/badge/Data%20Science-051D2A?style=flat-square)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![Three.js](https://img.shields.io/badge/Three.js-000000?style=flat-square&logo=three.js&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Dados sintéticos](https://img.shields.io/badge/Dados-sint%C3%A9ticos-F59E0B?style=flat-square)
![Versão](https://img.shields.io/badge/Vers%C3%A3o-2.2-10B981?style=flat-square)

**Future Intelligence · Titanium Industrial · Data Science, Analytics e simulação 3D**

![Capa do projeto Living Factory](assets/Living_Factory_Capa.png)

## Sobre o projeto

Como diferentes jornadas de trabalho podem alterar a produção, a cobertura dos postos, a capacidade e os custos de uma indústria?

O **Living Factory** integra oito módulos analíticos a uma maquete industrial interativa em 3D. A fábrica fictícia **Asterion Componentes Industriais** permite comparar cenários de 44, 42 e 40 horas semanais, mantendo explícitas as premissas de equipe, produtividade e remuneração.

> Projeto educacional com dados sintéticos e benchmarks públicos separados. Não representa uma empresa real, não possui telemetria e não constitui previsão causal, recomendação trabalhista ou avaliação de segurança industrial.

## Demonstração

**[Acessar o dashboard interativo no GitHub Pages](https://callout84.github.io/Industrial-Intelligence-4.0/)** — publicado e validado sem autenticação.

![Demonstração da simulação de jornadas em 3D](assets/Living_Factory_Demo.gif)

- [Arquivo do dashboard HTML](Industrial_Intelligence_Living_Factory_v2.2.html) (baixe e abra no navegador)
- [Vídeo da transição 6×1 → 5×2 (MP4)](assets/Living_Factory_transition_6x1_5x2.mp4)

A demonstração é uma captura da interface final em funcionamento, não uma animação externa. É possível selecionar jornada, dia, turno e minuto da semana; reproduzir a fábrica em 1×, 2×, 5× ou 10×; explorar máquinas e setores em 3D, tela cheia ou no modo 2D.

## Módulos analíticos

| Módulo | Aplicação |
|---|---|
| Visão executiva | Fábrica 3D, relógio virtual, produção acumulada e projeções semanais |
| Equipes e jornadas | Cobertura de postos e comparação de estratégias |
| Produção e gargalos | Demanda, capacidade, ociosidade e atendimento |
| Sensores e ativos | Séries históricas sintéticas de temperatura, vibração e potência |
| Manutenção | Falhas e reparos no histórico sintético; benchmarks de ML independentes |
| Qualidade e OEE | Disponibilidade, desempenho, qualidade e sazonalidade |
| Simulador econômico | Custos, margem e busca de alternativas sob premissas selecionadas |
| Governança | Origem, qualidade dos dados, fórmulas e limitações |

## Dados e arquitetura

O histórico fictício compreende **01/01/2023 a 30/11/2026**, com semente 42, 12 equipamentos, 60 funcionários e 47 meses.

| Camada | Registros informados no relatório de qualidade |
|---|---:|
| Bronze — equipamento-dia bruto | 14.705 |
| Silver — registros tratados | 14.700 |
| Rejeitados | 5 |
| Gold — equipamento-mês | 564 |
| Registros de equipes | 73.500 |

A arquitetura analítica original usa Python, SQL e SQLite (Bronze → Silver → Gold). A v2.2 preserva os dados, os benchmarks e o motor semanal da v2.1: não refaz o banco nem treina novamente os modelos. O checkpoint desta evolução contém o HTML offline, os dados analíticos incorporados, o código JavaScript/CSS, scripts de construção e testes e documentação.

```mermaid
flowchart LR
    A["Histórico sintético"] --> B["Bronze / Silver / Gold"]
    B --> C["Agregações analíticas"]
    D["Premissas de jornada"] --> E["Modelo semanal"]
    E --> F["Alocação temporal determinística"]
    C --> G["Dashboard · Plotly"]
    F --> G
    F --> H["Maquete 3D · Three.js"]
    I["Benchmarks públicos"] --> J["Laboratório preditivo independente"]
    J --> G
```

A semana virtual possui 10.080 minutos. O modelo distribui horas e unidades em janelas determinísticas entre células paralelas; quantidades inteiras são alocadas pelo método dos maiores restos. Os resultados acumulados ao fim da semana reconciliam com a projeção original. A presença e as animações são representações conceituais, não escalas individuais nem contagens observadas.

## Resultados do cenário padrão

Comparação experimental com 60 funcionários, demanda semanal de 34.217 unidades boas, mesmo salário mensal de referência (R$ 3.120) e demais premissas mantidas.

| Indicador | 6×1 · 44h | Transição · 42h* | 5×2 · 40h | Δ 40h vs. 44h |
|---|---:|---:|---:|---:|
| Horas contratuais da equipe/semana | 2.640 | 2.520 | 2.400 | −240 (−9,09%) |
| Unidades boas/semana | 27.313 | 26.071 | 24.830 | −2.483 (−9,09%) |
| Atendimento da demanda | 79,82% | 76,19% | 72,57% | −7,26 p.p. |
| Resultado operacional semanal | R$ 301.413 | R$ 284.125 | R$ 266.852 | −R$ 34.561 (−11,47%) |

\* O cenário de 42h em cinco dias pressupõe compensação por ACT/CCT no modelo. Jornadas e folgas são hipóteses ilustrativas; não descrevem todas as atividades ou regimes legais.

**Insight de negócio:** o custo total cai no cenário de 40h, mas o resultado operacional também recua, porque a produção e a receita diminuem sob as mesmas premissas. A redução de horas não deve ser interpretada isoladamente: produtividade, cobertura de postos, demanda e automação precisam ser avaliadas em conjunto.

**Pontos de atenção:** os três cenários padrão não atendem toda a demanda. O resultado não demonstra que uma mudança de jornada causaria o mesmo efeito em qualquer fábrica real.

### Perguntas para investigar

- Quais funções limitam a cobertura? Cruzar jornada, presença, postos e horas produtivas.
- Qual estratégia melhora o atendimento sem elevar excessivamente os custos? Cruzar contratações, automação, produtividade e demanda.
- Em quais períodos manutenção ou qualidade mais penalizam a operação? Cruzar parada, rejeições, linha e mês, usando o histórico sintético.

## Machine Learning — estudos independentes

- [UCI AI4I 2020](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset): benchmark sintético de classificação de falhas. Random Forest obteve F1 de **0,6765** e recall de **0,5897** no holdout de 2.000 registros.
- [NASA C-MAPSS FD001](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data): benchmark simulado de vida útil restante de motores aeronáuticos. Random Forest obteve MAE de **20,92 ciclos** e RMSE de **29,16 ciclos** no holdout oficial de 100 motores.

Os resultados incorporados ao dashboard foram preservados. Não são aplicados diretamente às máquinas da Asterion. AI4I não possui horizonte de previsão temporal nem calibração operacional; C-MAPSS não representa os equipamentos desta maquete. Não redistribuir dados brutos ou modelos de licença incerta.

## Checkpoints e atribuições

- [Base analítica completa v2.0](checkpoints/v2.0/README.md): Python, SQLite, SQL, Excel, notebook e dados originais separados.
- [Checkpoint HTML v2.1](backup_v2.1.html) preservado.
- [Licenças e atribuições de terceiros](licenses/THIRD_PARTY_NOTICES.md) · [Notas da publicação](docs/publication_notes.md).

## Execução local

1. Baixe o repositório ou o HTML da versão 2.2.
2. Abra `Industrial_Intelligence_Living_Factory_v2.2.html` no Edge ou Chrome.
3. Escolha uma jornada e pressione **Reproduzir semana**. Compare o acumulado com a projeção semanal.

O dashboard é estático e funciona offline; não requer servidor ou instalação de dependências JavaScript. A visualização 2D é alternativa ao WebGL. A reconstrução do HTML requer Python e os arquivos do checkpoint:

```bash
python scripts/build_living.py
node scripts/test_temporal.cjs
node scripts/check_temporal.js
```

## Validação e limitações

O [relatório de validação](docs/validation_report.md) da v2.2 registra:

- 97 verificações de interface aprovadas no HTML final, em Chromium.
- 2.250 cenários válidos, 450 inválidos e 258.000 quadros amostrados na suíte temporal.
- Suíte complementar: 59 combinações e 16.107 quadros amostrados (os conjuntos podem se sobrepor).
- Testes de reprodução, seleção da planta, mudanças de escala, filtros, exportações e responsividade de 390 a 1920 px.

A publicação passou também por [18/18 verificações públicas em GitHub Pages](docs/public_pages_qa.json), incluindo renderização WebGL, reprodução e pausa, mudança de jornada no mesmo sábado, filtros, exportação CSV e navegação sem login.

O resultado depende das hipóteses do simulador; fluidez e renderização 3D dependem do navegador, hardware e driver. O custo acumulado é apropriação contábil ilustrativa, não fluxo de caixa. O modelo não representa um sistema SCADA, CLP, gêmeo digital conectado ou estudo de engenharia validado.

[Metodologia e notas da versão](docs/README_LIVING.md) · [Resultados brutos de QA](docs/qa_living.json) · [Testes temporais](docs/temporal_validation.json)

## Sobre o autor

**Hewerson Francelino** — estudante iniciante de Data Science na Alura, em transição de carreira e buscando a primeira oportunidade em dados. Ainda não possuo ensino superior e pretendo ingressar futuramente na faculdade.

Concebi a proposta do projeto, defini as perguntas de negócio e acompanhei sua evolução. A implementação, a automação e boa parte da validação técnica foram realizadas com assistência de inteligência artificial (ChatGPT e Dot), como instrumentos de aprendizado e experimentação.

[GitHub](https://github.com/Callout84) · [LinkedIn](https://www.linkedin.com/in/hewerson-francelino-a86319183/)
