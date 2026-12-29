# Validação local do notebook

Em 29/12/2026, `scripts/check_notebook.py` executou **10 células de código** do notebook entregue no Python 3.12, usando a pasta extraída do projeto e dependências instaladas. As consultas SQLite, DataFrames, cenários, pesquisas operacionais e **2 figuras Plotly** foram executados (figuras serializadas sem abrir interface). A última célula rodou Pytest com **36 testes e 80 subtestes aprovados**. Não houve tentativa de acesso ao Colab, upload pelo widget remoto ou reinstalação de dependências durante esse teste. A execução remota permanece não validada.

As dependências de validação estão registradas em `requirements-lock.txt`. A suíte de interface é separada, executada com navegador headless e relatada em seu próprio arquivo.
