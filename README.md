# Fazenda Modelo Visual

**O mesmo modelo de custos agrícolas, dois relatórios: um com visuais nativos, outro com visuais personalizados.** Este é o projeto 02 da série *Fazenda Modelo*, por Guilherme Portela (*Dados no Agro*).

![Página 1: visão executiva (dados fictícios)](docs/prints/pagina-1-visao-executiva.png)

## Objetivo (nativo x personalizado)

O [projeto 01](https://github.com/GuiPortela02/fazenda-modelo) entregou o relatório com visuais nativos do Power BI. Aqui o modelo é o mesmo (**62 medidas: 52 do projeto 01 + 10 novas**, para SVG e HTML), e só muda a camada visual: tema escuro "Campo Noturno", **HTML Content**, **Deneb** (Vega-Lite) e **SVG dentro de medidas DAX**. Todos os visuais de fora são **certificados** pela Microsoft: nada de visual sem selo, nada para instalar fora do AppSource.

Cenário: **Agro Santa Aurora**, empresa de grãos do sul de Mato Grosso (3 fazendas, ~12 mil ha, 40 talhões, soja + milho 2a safra).

> **Aviso:** todos os dados são fictícios e gerados por script, **exceto** o preço do diesel, que vem de dados públicos da ANP (fonte e data de acesso em `docs/premissas.md`).
> Nada aqui é dado de empregador, cliente ou empresa real.

### Técnicas por página

| Página | Técnicas (todas certificadas) |
|---|---|
| 1. Visão executiva | HTML Content (faixa de KPIs) + Deneb (área acumulada e cascata com barra de total) |
| 2. Contas e centros de custo | HTML Content (alerta SEM CADASTRO) + SVG em medida DAX (barras de desvio na matriz) + Deneb (barras divergentes) |
| 3. Custo por hectare | HTML Content (pílulas) + Deneb (barras agrupadas, bullet, dispersão com seleção) + SVG em medida DAX (barras na tabela) |
| 4. Preço x quantidade | HTML Content (faixa de decomposição) + Deneb (dumbbell) + SVG em medida DAX (pílula preço x dose) |
| 5. Insumos e combustível | HTML Content (medidor do diesel) + Deneb (pago x ANP em 3 safras, ranking do efeito preço) + célula condicional na tabela |

Prints de todas as páginas: [1](docs/prints/pagina-1-visao-executiva.png) ·
[2 contas e centros de custo](docs/prints/pagina-2-contas-e-centros-de-custo.png) ·
[3 custo por hectare](docs/prints/pagina-3-custo-por-hectare.png) ·
[4 preço x quantidade](docs/prints/pagina-4-preco-x-quantidade.png) ·
[5 insumos e combustível](docs/prints/pagina-5-insumos-e-combustivel.png).
Decisões e técnicas em [docs/relatorio-v2.md](docs/relatorio-v2.md).

### Como reproduzir (resumo)

1. Abra `FazendaModelo.pbip` no Power BI Desktop (formato PBIP, pasta de arquivos de texto, sem `.pbix`).
2. Aponte o parâmetro `pPastaDados` para a pasta `data/raw` (padrão `C:\FazendaModeloVisual\data\raw`; detalhes abaixo).
3. Clique em **Atualizar**.

## Estado do projeto

| Fase | Conteúdo | Situação |
|---|---|---|
| F1 | Cenário e dados (gerador, `data/raw/`, premissas, dicionário, checagem) | **feita e aprovada** |
| F2 | Power Query: carga, limpeza dos erros injetados, calendário de ano-safra (projeto PBIP/TMDL) | **feita e aprovada** |
| F3 | Modelo semântico: relacionamentos em estrela, `SEM CADASTRO`, formatos, pastas, descrições | **feita e aprovada** |
| F4 | Medidas DAX: tabela `_Medidas` (52 medidas no projeto 01, 62 aqui em pastas), orçado x realizado, acumulado da safra, safra anterior, R$/ha com rateio separado, preço x quantidade dos insumos, diesel S10 MT | **feita e aprovada** |
| F5 | Relatório visual para a diretoria: 5 páginas (uma pergunta por página), tema "Dados no Agro - Solo e Sinal", prints em `docs/prints/` | **feita e aprovada** (projeto 01) |
| V2 | Projeto 02, relatório visual: tema escuro "Campo Noturno", 62 medidas (52 + 10 novas de SVG e HTML), Deneb e HTML Content (certificados), SVG em tabelas, ver [docs/relatorio-v2.md](docs/relatorio-v2.md) | **feita e aprovada**, validação em [docs/validacao-v2.md](docs/validacao-v2.md) |
| V3 | Vídeos curtos das 5 páginas (gravação por script em `scripts/video/`) | **feita** |
| F6 | Preparação para publicar: autoria, README, varredura, rascunho em [docs/publicacao.md](docs/publicacao.md) | **feita** (projeto 01); projeto 02 pronto para publicar |


## Objetivo

Mostrar, passo a passo e com arquivos que você pode abrir, como sair de um export de ERP sujo até um relatório de custos para a diretoria: gerar e limpar os dados (Power Query), modelar em estrela, escrever as medidas (DAX) e contar a história pelos desvios (orçado x realizado, preço x quantidade). Tudo versionável em Git (formato PBIP, arquivos de texto).

## O relatório

Cada página responde a uma pergunta da diretoria, contada pelos desvios (realizado - orçado). Números fictícios; páginas, tema e decisões em [docs/relatorio.md](docs/relatorio.md).

| Página | Pergunta |
|---|---|
| 1. Visão executiva | A safra esta dentro do orçado? |
| 2. Contas e centros de custo | Quais contas e centros de custo explicam o desvio? |
| 3. Custo por hectare | Quanto custa cada hectare, por cultura, fazenda e talhão? |
| 4. Preço x quantidade | O desvio dos insumos veio do preço ou da dose? |
| 5. Insumos e combustível | Compramos diesel e insumos melhor que o previsto? |

Prints no topo deste arquivo e em `docs/prints/`.

## Licenças

O repositório usa duas licenças, por tipo de conteúdo:

| O que | Licença | Arquivo |
|---|---|---|
| Código: `scripts/` e arquivos do projeto Power BI (`FazendaModelo.*`) | **MIT** | [LICENSE](LICENSE) |
| Dados e documentação: `data/` e `docs/` | **CC BY 4.0** (use livremente, citando o autor) | [LICENSE-DATA](LICENSE-DATA) |

Autor: Guilherme Portela. O preço do diesel (`data/raw/precos_diesel_anp.csv`) é dado público da ANP e continua sujeito a fonte original.

## Como abrir o projeto (Power BI Desktop)

1. Abra `FazendaModelo.pbip` no Power BI Desktop (o projeto é uma pasta de arquivos de texto, não um `.pbix`).
2. **Troque o parâmetro `pPastaDados`** para a pasta `data/raw` do seu computador (veja abaixo). Sem isso a carga falha.
3. Clique em **Atualizar**.

### Como trocar a pasta dos dados (`pPastaDados`)

O caminho da pasta de dados fica em um único lugar, o parâmetro `pPastaDados`. Todas as consultas leem dele.
O valor padrão e `C:\FazendaModeloVisual\data\raw` (um caminho neutro, sem nome de usuário).

- **No Power BI:** Início > Transformar dados > Gerenciar parâmetros > `pPastaDados` > cole o caminho da pasta `data\raw` deste repositório > Fechar e aplicar.
- **Ou, sem abrir o Power BI:** edite a primeira linha de `FazendaModelo.SemanticModel/definition/expressions.tmdl`.
- **Atalho:** crie um link para o repositório no caminho padrão: `mklink /J C:\FazendaModeloVisual "C:\caminho\do\repositorio"` (prompt de comando).

Detalhes de cada consulta: [docs/power-query.md](docs/power-query.md).

## Estrutura

```
FazendaModelo.pbip             abre o projeto no Power BI Desktop
FazendaModelo.SemanticModel/   modelo semantico: consultas do Power Query e tabelas (TMDL)
FazendaModelo.Report/          relatório (PBIR, 5 páginas); tema em StaticResources/RegisteredResources/
data/raw/                      fontes simuladas (CSV padrão ERP brasileiro + orcamento.xlsx)
scripts/gerador/               gerador (semente fixa), baixar_anp.py, checagem.py, gerar_docs.py
scripts/video/                 gravar_brutos.py (gravação dos vídeos das páginas)
scripts/relatorio/             gerar_relatorio.py (escreve as páginas do relatório), capturar.ps1 + recortar.py (prints)
scripts/validacao/             exportar_tabelas.ps1 + validar_f2.py (Power Query x gabarito), validar_modelo.ps1 (modelo), consultar_medidas.ps1 + conferir_medidas.py (medidas), rodar_consultas.ps1 + conferir_relatorio.py (relatorio)
docs/                          premissas, dicionario, erros injetados, checagem, ambiente, power-query, validacao-f2, modelo, validacao-f3, medidas, validacao-f4, relatorio, validacao-f5, prints/, gabarito/
```

## Como reproduzir

**Dados** (Python 3.12):

```powershell
pip install -r scripts/gerador/requirements.txt
python scripts/gerador/gerar_dados.py
```

A saída é idêntica a cada execução (semente fixa). Detalhes em [docs/ambiente.md](docs/ambiente.md).

**Validações** (Windows, com o projeto aberto no Power BI Desktop e o `pPastaDados` ajustado). Comandos e critérios em [docs/validacao-f2.md](docs/validacao-f2.md), [docs/validacao-f3.md](docs/validacao-f3.md) e [docs/validacao-f5.md](docs/validacao-f5.md):

```powershell
powershell -File scripts/validacao/validar_modelo.ps1        # modelo: testes de integridade
python scripts/validacao/conferir_relatorio.py              # números do relatório x medidas
```

## Documentação

- [Premissas do cenário](docs/premissas.md)
- [Dicionário de dados](docs/dicionario-de-dados.md)
- [Erros injetados (e como conferir)](docs/erros-injetados.md)
- [Checagem de sanidade](docs/checagem-sanidade.md)
- [Power Query: o que cada consulta faz](docs/power-query.md)
- [Validação da F2 contra o gabarito](docs/validacao-f2.md)
- [Modelo semântico (estrela, relacionamentos, grão)](docs/modelo.md)
- [Validação da F3 (integridade e filtros)](docs/validacao-f3.md)
- [Medidas DAX (pastas, grão, rateio, preço x quantidade, diesel)](docs/medidas.md)
- [Validação da F4 (medidas x contas independentes)](docs/validacao-f4.md)
- [Relatório visual: páginas, tema e decisões](docs/relatorio.md)
- [Validação da F5 (números do relatório x F4)](docs/validacao-f5.md)
- [Relatório visual V2: técnicas e decisões](docs/relatorio-v2.md)
- [Validação da V2 (62 medidas e páginas)](docs/validacao-v2.md)

Projeto anterior (visuais nativos): [GuiPortela02/fazenda-modelo](https://github.com/GuiPortela02/fazenda-modelo).
