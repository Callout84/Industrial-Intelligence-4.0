# Reprodução verificada

Em 29/12/2026 foi copiado um checkpoint de código e dados para uma pasta de teste independente. A primeira tentativa não incluía a pasta de documentação, gerando erro ao escrever métricas executivas; ajustou-se o script para criar a pasta quando necessário.

A execução seguinte completa de `python run.py` foi concluída com código zero. Conferência SHA-256 após regeneração: **23/23 arquivos analíticos idênticos**, incluindo SQLite, JSON do dashboard, camadas CSV, resultados do AI4I, cenários, pesquisa operacional e resumo executivo. O XLSX foi excluído da comparação binária por carimbos de horário internos, mas seu conteúdo foi reconciliado contra Gold nos testes. O benchmark NASA foi preservado do checkpoint original, sem novo download/reprocessamento. A geração do HTML local também foi executada. A versão final de interface recebe seu próprio SHA-256 no manifesto geral da entrega.

A reprodução usou Python 3.12 e as versões em `requirements-lock.txt`. Versões futuras de dependências podem gerar diferenças numéricas, formatos de serialization ou bytes de contêineres; valide os indicadores e o manifesto local.

Após os ajustes finais de interface, a compilação `python run.py --frontend-only` foi repetida na pasta isolada: o HTML regenerado é byte a byte idêntico ao arquivo homologado final (5.295.682 bytes), SHA-256 `952f9c888c16a13979611bae7a42754eb54237d00a441c392d9cd59f09799df3`. Nenhum dado histórico foi reescrito nessa etapa.
