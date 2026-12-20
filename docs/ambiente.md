# Ambiente e versões

Registro do que foi usado para construir e testar cada fase. Atualizar a cada fase.

## Fase F1 (cenário e dados) - 20/12/2026

| Item | Versão |
|---|---|
| Python | 3.12.10 |
| pandas / numpy / openpyxl | 3.1.2 / 2.5.5 / 3.1.5 (mínimos em `scripts/gerador/requirements.txt`) |
| Git | 2.55 (repositório **somente local**, sem remoto) |
| Power BI Desktop instalado na máquina | 2.155.756.0 (26.06) - **ainda não usado nesta fase** |
| Semente do gerador | `20261220` |

Reproduzir do zero (pasta `scripts/gerador/`):

```
pip install -r requirements.txt
python baixar_anp.py     # opcional: baixa o diesel da ANP (os valores mudam se a ANP revisar a serie)
python gerar_dados.py    # gera data/raw/* e docs/gabarito/*   (saída idêntica a cada execução)
python checagem.py       # confere tudo e grava docs/checagem-sanidade.md
python gerar_docs.py     # regera docs/premissas.md e docs/erros-injetados.md
```

## Fase F2 (Power Query, PBIP / TMDL) - 20/12/2026

| Item | Versão / situação |
|---|---|
| Power BI Desktop | **2.155.756.0 (26.06)**, interface em português, 64 bits |
| Formato do projeto | PBIP com modelo semântico em **TMDL** (`definition.pbism` versão 4.2) e relatório em **PBIR** (`definition.pbir` versão 4.0) |
| Python / pandas (só para a validação) | 3.12.10 / 3.1.2 |
| PowerShell | 5.1 (Windows) |

**Recursos de visualização (Opções > Recursos de visualização), conferido nesta versão:**

- Não foi preciso ativar nada: ao salvar pela primeira vez, o Desktop já ofereceu "Arquivos de projeto do Power BI (*.pbip)" e gravou em TMDL e PBIR por padrão.
- As três opções continuam **listadas nessa página**, que diz que os recursos "estão disponíveis para teste" e "podem ser alterados ou removidos em versões futuras", e **já vem marcadas**:
  - "Opção de salvar projeto do Power BI (.pbip)"
  - "Armazenar modelo semântico usando o formato TMDL"
  - "Armazene relatórios usando formato de metadados aprimorado (PBIR)"
- Nesta tela as opções não trazem o texto "(visualização)" ao lado; o aviso é o da página inteira. **Não há confirmação de "disponibilidade geral (GA)"**: por isso README, docs e posts não devem usar a sigla GA para PBIP/TMDL.

Reproduzir a validação (com `FazendaModelo.pbip` aberto no Desktop):

```
powershell -File scripts/validacao/exportar_tabelas.ps1 -Atualizar -Saida "$env:TEMP\fazenda_tsv"
python -I scripts/validacao/validar_f2.py "$env:TEMP\fazenda_tsv"
```
