# Industrial Intelligence 4.0 — Living Factory v2.2

**Titanium Industrial · Hewerson Francelino · estudante iniciante de Data Science na Alura**

Evolução exclusivamente do gêmeo digital conceitual e da interação temporal sobre o HTML v2.1 fornecido. A fábrica Asterion Componentes Industriais é fictícia. Seus registros, suas equipes e seus cenários são sintéticos. Não existe conexão com equipamentos, trabalhadores, sensores, CLP, SCADA ou sistemas reais.

## Execução

Abra `Industrial_Intelligence_Living_Factory_v2.2.html` em Chrome, Edge ou outro navegador compatível com WebGL. Não é necessário servidor local, instalação de dependências JS ou acesso à internet. A versão 2D permanece disponível quando WebGL não funciona ou quando o usuário prefere um modo mais leve.

Selecione 6×1 (44 h históricas), transição (42 h, sob hipótese de ACT/CCT) ou 5×2 (40 h), e pressione **Reproduzir semana**. Os controles de dia, turno, minuto da semana, velocidades e reiniciar permitem inspecionar os estados e valores. A escala histórica de 44 h não é uma recomendação jurídica vigente. O calendário e a alocação de horas são conceituais, não descrevem a escala individual de qualquer empresa.

Os indicadores históricos e os benchmarks AI4I/C-MAPSS permanecem separados da reprodução. O cálculo semanal agregado original é a fonte de verdade; os novos estados temporais ilustram o desdobramento coerente dessas grandezas, não medições ou falhas individuais. As figuras de pessoas, veículos e componentes são representações conceituais da atividade, não uma contagem de peças ou empregados observados em tempo real.

## Preservação e autoria

O checkpoint exato de origem (`backup_v2.1.html`) mantém os bytes originais. As bibliotecas Plotly e Three.js, dados incorporados, métricas dos benchmarks e fórmula do modelo semanal são conservadas byte a byte, como documentado em `docs/build_manifest.json`. Não se reconstruiu o SQLite nem se reestimaram os modelos. Os oito módulos e filtros permanecem disponíveis. A nova versão não foi publicada no GitHub.

Hewerson Francelino participou da concepção, definição dos objetivos e acompanhamento. É estudante iniciante de Data Science na Alura, ainda sem ensino superior, em transição de carreira, buscando sua primeira oportunidade na área. A implementação e validação foram apoiadas por inteligência artificial como instrumento de automação e aprendizado.

Para reconstruir o HTML a partir do checkpoint de origem e dos arquivos desta evolução: `python scripts/build_living.py`.

## Método temporal e animações

- A semana virtual possui 10.080 minutos. Na velocidade 1×, um segundo de reprodução corresponde a 120 minutos do calendário virtual (aproximadamente 84 segundos por semana). 2×, 5× e 10× aceleram esse valor; renderização e hardware podem alterar fluidez, não o resultado reconciliado. O relógio começa na entrada conceitual da segunda-feira. Reiniciar volta ao minuto zero. Selecionar dia, turno ou período permite avançar ou retroceder; a execução para no fim da semana.
- Distribuem-se 44h como 8+8+8+8+8+4 em seis dias; 42h como cinco dias de 8,4h sob ACT/CCT; 40h como cinco dias de 8h. Horas extras efetivas são alocadas proporcionalmente nos limites diários conservadores do modelo original. Turnos ilustrativos preferem 06h quando a janela cabe no dia. Jornadas inválidas não reproduzem nem inventam atividade.
- As horas produtivas agregadas são alocadas em janelas determinísticas entre 12 células paralelas. As janelas de entrada/saída, quando comportadas pela utilização da capacidade, têm até 30 minutos; não se cria produção enquanto as células estão paradas. Quantidades inteiras semanais são repartidas por maiores restos, com acumulados monotônicos e unidades boas nunca superiores às produzidas. Todas as métricas reconciliam no fim da semana.
- A presença esperada por função é fracionária, segundo o cenário agregado; a maquete desenha postos anônimos representativos, não pessoas específicas. O número de posições visuais não é uma escala individual. Áreas logísticas são conceituais/contratadas quando nenhuma função de logística interna é presumida no modelo; o fluxo material é sinalizado apenas durante as janelas produtivas.
- O custo não material semanal é apropriado proporcionalmente aos 168h do calendário virtual, inclusive repouso. O custo do material cresce com a produção bruta acumulada; não é fluxo de caixa nem uma medição de consumo. A projeção semanal e o acumulado estão exibidos separadamente.
- Trabalhadores articulados circulam por corredores locais; braços robóticos, fusos, componentes de esteira e veículo logístico utilizam ciclos e trajetórias determinísticas limitadas à geometria conceitual. A entrada/saída é simbólica. Os movimentos param durante pausa, repouso ou histórico; não se animam registros mensais como se fossem diários. O modelo não contém eventos de falha por equipamento e a atividade não substitui um estudo de segurança ou engenharia.
- A visão ampliada mantém controles de jornada, reprodução, velocidade e dia e exibe o acumulado/relógio. Pode-se usar o seletor de setores, câmera isométrica, aérea, zoom, arraste ou fallback 2D.

### Exemplo de reconciliação dos cenários padrão

| Jornada | Unidades boas/semana, projeção | Sábado da semana conceitual |
|---|---:|---|
| 6×1 · 44 h históricas | 27.313 | Atividade durante turno ilustrativo |
| Transição · 42 h | 26.071 | Repouso |
| 5×2 · 40 h | 24.830 | Repouso |

Os valores resultam das mesmas hipóteses iniciais do modelo v2.1 e não de observações reais nem efeitos causais da redução da jornada. Alterar escala e outros parâmetros recalcula simultaneamente projeção e acumulado correspondente ao minuto escolhido; o cenário não reescreve o histórico.

## Testes de cálculo

`node scripts/test_temporal.cjs`: 2.250 cenários válidos, 450 inválidos e 258.000 quadros temporais avaliados, sem inconsistências (resultado em `docs/temporal_validation.json`). `node scripts/check_temporal.js`: cobertura independente adicional com 59 combinações e 16.107 instantes; fim de cada cenário válido reconcilia sete grandezas, dados monotônicos e máquinas operando com representação de posto. Estes grupos são complementares, não necessariamente cenários exclusivos.
