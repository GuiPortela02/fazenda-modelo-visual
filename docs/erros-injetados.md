# Erros injetados (gabarito)

Dados de ERP reais vem sujos. Para que as análises tenham o que limpar (e para que cada correção possa ser conferida), o gerador injeta erros típicos
em `lancamentos_realizados.csv` e `apontamentos_operacionais.csv`. **Todos estão documentados** em `docs/gabarito/erros_injetados.csv`
(arquivo, id do registro, tipo, campo, valor original, valor com erro). Os arquivos de `data/raw/` já contém os erros; o orçamento, os cadastros,
os insumos, a produção e o diesel estão limpos.

| Arquivo | Tipo | Qtd | O que e | Como tratar |
|---|---|---|---|---|
| apontamentos_operacionais.csv | area_acima_do_talhao | 7 | Área trabalhada maior que a área do talhão (vírgula deslocada, x10) | Regra de validação: área trabalhada por dia <= área do talhão. |
| apontamentos_operacionais.csv | data_em_texto | 34 | Data fora do padrão dd/MM/aaaa (AAAA-MM-DD, dd/MM/aa ou dd.MM.aaaa) | Power Query: tratar a coluna como texto e converter por regra; conferir datas nulas depois da conversão. |
| apontamentos_operacionais.csv | talhao_sem_cadastro | 27 | Talhão inexistente em `cadastro_talhoes.csv` (minúscula, espaço, código T99) | Normalizar e tratar o restante. |
| lancamentos_realizados.csv | cc_sem_cadastro | 53 | Centro de custo que não existe em `cadastro_centros_custo.csv` (minúscula, espaço, sem hífen, código antigo) | Normalizar (maiúscula, trim) e tratar o que sobrar como 'Sem cadastro' em vez de perder a linha. |
| lancamentos_realizados.csv | conta_inativa | 71 | Lançamento em conta desativada (1.99.001, 2.99.001, 3.99.001; `ativo = N` desde 31/12/2023) | Mapear para a conta correta ou isolar para revisão; relatório de qualidade de dados. |
| lancamentos_realizados.csv | data_em_texto | 133 | Data fora do padrão dd/MM/aaaa (AAAA-MM-DD, dd/MM/aa ou dd.MM.aaaa) | Power Query: tratar a coluna como texto e converter por regra; conferir datas nulas depois da conversão. |
| lancamentos_realizados.csv | duplicidade_documento | 27 | Mesmo documento, data, conta, centro e valor, com `id_lancamento` novo | Remover por (documento, data, conta, cc, valor). |
| lancamentos_realizados.csv | duplicidade_exata | 35 | Linha repetida idêntica, com o mesmo `id_lancamento` | Remover por chave. |
| lancamentos_realizados.csv | fornecedor_variacao | 265 | Nome do fornecedor com caixa, espaço ou pontuação diferentes (não altera valores) | Padronizar (trim/maiúscula) antes de agrupar por fornecedor. |
| lancamentos_realizados.csv | valor_formato | 27 | Valor com prefixo `R$ ` e separador de milhar, ou com ponto decimal | Converter texto em número com regra explicita. |
| lancamentos_realizados.csv | valor_nulo | 9 | Valor em branco | Não é possível recuperar; sinalizar e quantificar. |

Total: **620** em lançamentos (de 8897 linhas) e **68** em apontamentos (de 3404 linhas).

## Conferência

- `scripts/gerador/checagem.py` detecta cada tipo **de forma independente**, lendo só `data/raw/`, e confere com o gabarito (resultado em `docs/checagem-sanidade.md`).
- `docs/gabarito/realizado_limpo.csv` é a "verdade": os lançamentos sem erro. Uma limpeza simples (datas, valores, remoção de duplicidades) reproduz a verdade, exceto pelos valores nulos.
- Os erros são sorteados com semente fixa: a mesma execução gera sempre os mesmos erros nas mesmas linhas.
- **O gabarito é material do projeto e pode ser publicado** (é útil para quem quiser reproduzir a limpeza), mas não deve ser carregado no modelo semântico.
