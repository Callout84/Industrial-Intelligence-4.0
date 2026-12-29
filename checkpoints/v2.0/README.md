# Industrial Intelligence 4.0 — Digital Twin & Workforce Intelligence

![Capa Titanium Industrial](assets/cover.png)

**Future Intelligence · Titanium Industrial v2.0**  
Data Science | Analytics | Engenharia de dados | Cenários de jornada | Manutenção preditiva | Gêmeo digital conceitual

> Projeto educacional. Asterion Componentes Industriais é uma indústria fictícia. A planta 3D não é uma operação real, não apresenta telemetria ao vivo e não se conecta a equipamentos. O histórico operacional é inteiramente sintético, reproduzível e separado dos benchmarks públicos. O simulador não fornece parecer jurídico, previsão real de falha ou recomendação de escala de trabalho.

## Problema de negócio

Como avaliar mudanças de jornada de trabalho sem assumir antecipadamente ganhos ou perdas de produtividade? A plataforma permite estudar efeitos de horas semanais, cobertura de postos, absenteísmo, produtividade, contratação e automação sobre capacidade, custos, qualidade e atendimento da demanda.

A EC 141/2026 estabelece transição para até 42 horas semanais a partir de 16/12/2026 e 40 horas a partir de 16/12/2027, sem redução salarial, na regra geral. O comparativo 44 h é histórico; a distribuição 42 h em cinco dias pressupõe a hipótese de ACT/CCT. Consulte [legislação e limitações](docs/legislacao.md). Não interprete a simulação agregada como uma escala individual legal.

## Dashboard

![Demonstração real do dashboard](assets/demo.gif)

Abra [index.html](index.html) em um navegador moderno. O HTML é preparado para hospedagem estática e execução local sem servidor Python. O modo 2D complementa a fábrica Three.js/WebGL quando a capacidade gráfica é limitada.

O projeto integra oito módulos: visão executiva e fábrica, planejamento de equipes, produção e gargalos, sensores, manutenção, qualidade, simulador e governança.

## Resultados educacionais

**Histórico sintético (jan–nov de 2026):** 1.341.363 unidades produzidas, 1.317.077 boas, OEE de 77,82%, atendimento da demanda de 76,95%, custo de R$ 14,41/unidade boa e margem operacional modelada de 43,44%. A comparação com jan–nov de 2025 mostra leve melhora do OEE, mas queda do atendimento de 79,37% para 76,95%. Não há dados operacionais posteriores à transição trabalhista; alterações de 42/40h são hipóteses, não efeito causal.

**Benchmarks externos:** AI4I, random forest selecionada por F1 em desenvolvimento, F1 de 67,65%, precisão de 79,31% e recall de 58,97% no holdout. C-MAPSS FD001, random forest selecionada por RMSE em desenvolvimento, MAE de 20,92 e RMSE de 29,16 ciclos em 100 motores de teste. Os dois experimentos são separados do gêmeo digital; não indicam risco ou vida útil das máquinas fictícias. Fonte NASA sem licença de redistribuição especificada: dados brutos e pesos não inclusos.

**Cenários ilustrativos:** sob as mesmas premissas iniciais, o modelo calcula 27.313 unidades boas/semana para 44h, 26.071 para 42h e 24.830 para 40h. A demanda de referência é 34.217 unidades/semana; não se conclui que reduzir a jornada reduz necessariamente a produtividade. A interface permite variar produtividade, contratação, automação, cobertura e outras hipóteses.

## Reproduzir

Em uma pasta do projeto extraído, com Python instalado:

```bash
python -m pip install -r requirements.txt
python run.py
python -m pytest -q
```

As versões efetivamente utilizadas estão em [requirements-lock.txt](requirements-lock.txt); Node.js é recomendado para executar os testes de paridade JavaScript/Python. Para reusar o banco e os resultados experimentais já entregues, execute `python run.py --frontend-only`. O notebook [compatível com Google Colab](notebooks/Industrial_Intelligence_Colab.ipynb) contém consultas e análises; a execução remota do notebook depende da infraestrutura do Colab.

## Engenharia e tecnologias

- Python, Pandas, NumPy, SQL e SQLite: pipeline Bronze–Silver–Gold, dimensões e fatos, indicadores e payload do HTML.
- Scikit-learn: benchmarks e validação apropriada ao tipo dos dados; resultados não transferidos às máquinas fictícias.
- SimPy e OR-Tools CP-SAT: experiências complementares com fila de eventos e alocação de postos por turno.
- HTML5, CSS3, JavaScript, Plotly e Three.js: filtro, gráfico, fábrica conceitual e simulação local.
- Excel e CSV: relatórios e estrutura de integração com Power BI.
- Pytest / testes de navegador: controles de integridade, fórmulas, interações e responsividade.

## Documentação

- [Arquitetura](docs/arquitetura.md)
- [Fontes e licenças](docs/fontes.md)
- [Legislação e premissas trabalhistas](docs/legislacao.md)
- [Interpretação analítica](docs/analises.md)
- [Dicionário de dados](docs/data_dictionary.md)
- [Pesquisa operacional complementar](docs/pesquisa_operacional.md)
- [Modelos, premissas e validação estatística](docs/workforce_and_benchmarks.md)
- [Validação local do notebook](docs/notebook_validation.md)
- [Reprodução da base e modelos](docs/reproducibility.md)

## Validação da entrega

- 36 testes Python e 80 subtestes aprovados; 14 controles SQL sem violações.
- 88/88 verificações independentes incluindo navegador, mais 2/2 de tooltips com mouse e toque.
- 23 arquivos analíticos reproduzidos com SHA-256 idêntico; HTML offline final regenerado com hash idêntico.
- Dashboard testado em 1920×1080, 1280×720, 768×1024 e 390×844, inclusive fallback 2D sem WebGL.

Consulte o [relatório de validação](docs/validation_report.md). A interface foi validada localmente; não foi publicada nem executada no GitHub Pages.

## Autor

**Hewerson Francelino — estudante iniciante de Data Science na Alura.**

Estou em transição de carreira, buscando minha primeira oportunidade profissional na área de dados. Ainda não possuo ensino superior e pretendo ingressar futuramente na faculdade.

Participei da concepção, definição dos objetivos e acompanhamento deste projeto. Utilizei inteligência artificial de forma transparente como ferramenta de apoio à implementação, automação, engenharia de dados, análise, revisão, testes e documentação. Parte significativa do desenvolvimento técnico foi assistida por IA; o objetivo é aprender, compreender as metodologias e continuar evoluindo profissionalmente.

[Meu GitHub](https://github.com/Callout84)

Projeto independente, sem vínculo ou chancela de empresas, UCI, NASA ou órgãos públicos. Licenças e atribuições dos componentes de terceiros estão documentadas. A publicação externa desta entrega depende de autorização do autor.
