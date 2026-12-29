# Pesquisa operacional complementar

Além do simulador interativo agregado, dois experimentos reproduzíveis ilustram ferramentas de pesquisa operacional. Os dados são os mesmos parâmetros sintéticos dos cenários de 44/42/40 h; os resultados não são telemetria nem escalas individuais.

- **OR-Tools CP-SAT:** atribui quantidades inteiras de trabalhadores por função e turno fixo. Respeita o total disponível em cada função e minimiza postos não cobertos; depois minimiza desequilíbrio entre turnos. A solução é anterior ao absenteísmo e não confere pausas, descansos, CCT, calendário de cada empregado ou certificação legal. Cenário inválido é recusado, não otimizado.
- **SimPy:** modelo de eventos discretos com fila FIFO virtual e 12 células autônomas. Todos os pedidos entram no início do relógio virtual, cada célula processa uma unidade por vez durante sua janela efetiva de horas. A taxa e a disponibilidade efetiva são derivadas do cenário agregado. O encerramento da janela pode deixar fila residual. A diferença discreta frente ao cálculo agregado decorre do arredondamento de peças inteiras por célula. Não há interpretação de horários reais, sensor, previsão de quebra ou simulação detalhada de turnos.

Execute `python -m src.operations_research`. Saída em [data/gold/operations_research.json](../data/gold/operations_research.json). Testes em `tests/test_operations_research.py`. O gêmeo digital usa os cálculos interativos JavaScript compatíveis com o modelo agregado, não animações aleatórias ou o relógio virtual desta experiência complementar.
