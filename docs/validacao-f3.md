# Validação da F3 (modelo semântico)

**Resultado: TUDO OK** (73 testes). Executado em 20/12/2026 com Power BI Desktop 2.155.756.0 (26.06), com o modelo recém-atualizado (recarga completa sem erro).

O script `scripts/validacao/validar_modelo.ps1` só **lê** o modelo e roda consultas DAX de teste (`EVALUATE`); não cria medidas. Os grupos de teste:

- **A**: os 24 relacionamentos são ativos, de muitos para um e sem filtro bidirecional.
- **B**: entre quaisquer duas tabelas há no máximo um caminho de filtro (sem ambiguidade).
- **C**: nenhuma chave de fato (ou de dimensão ligada a dimensão) sem par no lado "um" (o membro `SEM CADASTRO` conta como par) e nenhuma chave repetida no lado "um".
- **D**: o total de cada fato é igual à soma agrupada por cada dimensão relacionada, e não aparece grupo em branco (nada some, nada duplica).
- **E**: conferências de negócio (totais por safra, mês fechado, linhas em `SEM CADASTRO`, tamanho do calendário).

Também foi rodado de novo o `validar_f2.py` sobre as 16 tabelas exportadas: **TUDO OK** (o Power Query da F2 não regrediu).

Para repetir (com `FazendaModelo.pbip` aberto no Desktop e dados carregados):

```
powershell -File scripts/validacao/validar_modelo.ps1 -SaidaMd "$env:TEMP\validacao_modelo.md"
```

## Resultados

| Grupo | Teste | Resultado | Detalhe |
|---|---|---|---|
| A | Relacionamentos no modelo | OK | 24 (esperado 24) |
| A | Todos ativos | OK | 24 de 24 ativos |
| A | Nenhum bidirecional | OK | 0 bidirecionais |
| A | Todos muitos-para-um | OK | 0 fora do padrão |
| B | Pares com mais de um caminho de filtro | OK | nenhum |
| C | fRealizado[data] -> dCalendario[Data] | OK | linhas na tabela de origem=8826; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fRealizado[cod_conta] -> dConta[cod_conta] | OK | linhas na tabela de origem=8826; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fRealizado[cod_cc] -> dCentroCusto[cod_cc] | OK | linhas na tabela de origem=8826; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOrcado[data] -> dCalendario[Data] | OK | linhas na tabela de origem=2223; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOrcado[cod_conta] -> dConta[cod_conta] | OK | linhas na tabela de origem=2223; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOrcado[cod_cc] -> dCentroCusto[cod_cc] | OK | linhas na tabela de origem=2223; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOperacoes[data] -> dCalendario[Data] | OK | linhas na tabela de origem=3404; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOperacoes[cod_talhao] -> dTalhao[cod_talhao] | OK | linhas na tabela de origem=3404; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOperacoes[cod_cultura] -> dCultura[cod_cultura] | OK | linhas na tabela de origem=3404; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fOperacoes[cod_atividade] -> dAtividade[cod_atividade] | OK | linhas na tabela de origem=3404; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fInsumos[data] -> dCalendario[Data] | OK | linhas na tabela de origem=8379; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fInsumos[cod_talhao] -> dTalhao[cod_talhao] | OK | linhas na tabela de origem=8379; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fInsumos[cod_cultura] -> dCultura[cod_cultura] | OK | linhas na tabela de origem=8379; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fInsumos[cod_atividade] -> dAtividade[cod_atividade] | OK | linhas na tabela de origem=8379; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fInsumos[cod_insumo] -> dInsumo[cod_insumo] | OK | linhas na tabela de origem=8379; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fProducao[data_safra] -> dCalendario[Data] | OK | linhas na tabela de origem=204; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fProducao[cod_talhao] -> dTalhao[cod_talhao] | OK | linhas na tabela de origem=204; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fProducao[cod_cultura] -> dCultura[cod_cultura] | OK | linhas na tabela de origem=204; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fPremissas[data_safra] -> dCalendario[Data] | OK | linhas na tabela de origem=114; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fPremissas[cod_cultura] -> dCultura[cod_cultura] | OK | linhas na tabela de origem=114; chaves sem par=0; chaves repetidas no lado um=0 |
| C | fPrecoDiesel[mês] -> dCalendario[Data] | OK | linhas na tabela de origem=282; chaves sem par=0; chaves repetidas no lado um=0 |
| C | dTalhao[cod_fazenda] -> dFazenda[cod_fazenda] | OK | linhas na tabela de origem=41; chaves sem par=0; chaves repetidas no lado um=0 |
| C | dCentroCusto[cod_fazenda] -> dFazenda[cod_fazenda] | OK | linhas na tabela de origem=11; chaves sem par=0; chaves repetidas no lado um=0 |
| C | dCentroCusto[cod_cultura] -> dCultura[cod_cultura] | OK | linhas na tabela de origem=11; chaves sem par=0; chaves repetidas no lado um=0 |
| D | fRealizado[valor] por 'dCalendario'[AnoSafra] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dCalendario'[NomeMes] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dConta'[grupo] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dConta'[subgrupo] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dCentroCusto'[cod_cc] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dFazenda'[cod_fazenda] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fRealizado[valor] por 'dCultura'[cod_cultura] | OK | total=261,821,281.22; soma dos grupos=261,821,281.22; grupos em branco=0 |
| D | fOrcado[valor] por 'dCalendario'[AnoSafra] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dCalendario'[NomeMes] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dConta'[grupo] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dConta'[subgrupo] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dCentroCusto'[cod_cc] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dFazenda'[cod_fazenda] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOrcado[valor] por 'dCultura'[cod_cultura] | OK | total=330,540,126.65; soma dos grupos=330,540,126.65; grupos em branco=0 |
| D | fOperacoes[litros_diesel] por 'dCalendario'[AnoSafra] | OK | total=1,835,669.40; soma dos grupos=1,835,669.40; grupos em branco=0 |
| D | fOperacoes[litros_diesel] por 'dTalhao'[cod_talhao] | OK | total=1,835,669.40; soma dos grupos=1,835,669.40; grupos em branco=0 |
| D | fOperacoes[litros_diesel] por 'dFazenda'[cod_fazenda] | OK | total=1,835,669.40; soma dos grupos=1,835,669.40; grupos em branco=0 |
| D | fOperacoes[litros_diesel] por 'dCultura'[cod_cultura] | OK | total=1,835,669.40; soma dos grupos=1,835,669.40; grupos em branco=0 |
| D | fOperacoes[litros_diesel] por 'dAtividade'[cod_atividade] | OK | total=1,835,669.40; soma dos grupos=1,835,669.40; grupos em branco=0 |
| D | fInsumos[valor] por 'dCalendario'[AnoSafra] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fInsumos[valor] por 'dTalhao'[cod_talhao] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fInsumos[valor] por 'dFazenda'[cod_fazenda] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fInsumos[valor] por 'dCultura'[cod_cultura] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fInsumos[valor] por 'dAtividade'[cod_atividade] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fInsumos[valor] por 'dInsumo'[cod_insumo] | OK | total=162,856,204.18; soma dos grupos=162,856,204.18; grupos em branco=0 |
| D | fProducao[producao_realizada_sc] por 'dCalendario'[AnoSafra] | OK | total=3,349,903.00; soma dos grupos=3,349,903.00; grupos em branco=0 |
| D | fProducao[producao_realizada_sc] por 'dTalhao'[cod_talhao] | OK | total=3,349,903.00; soma dos grupos=3,349,903.00; grupos em branco=0 |
| D | fProducao[producao_realizada_sc] por 'dFazenda'[cod_fazenda] | OK | total=3,349,903.00; soma dos grupos=3,349,903.00; grupos em branco=0 |
| D | fProducao[producao_realizada_sc] por 'dCultura'[cod_cultura] | OK | total=3,349,903.00; soma dos grupos=3,349,903.00; grupos em branco=0 |
| D | fPrecoDiesel (linhas) por 'dCalendario'[AnoSafra] | OK | total=282.00; soma dos grupos=282.00; grupos em branco=0 |
| D | fPremissas (linhas) por 'dCalendario'[AnoSafra] | OK | total=114.00; soma dos grupos=114.00; grupos em branco=0 |
| D | fPremissas (linhas) por 'dCultura'[cod_cultura] | OK | total=114.00; soma dos grupos=114.00; grupos em branco=0 |
| E | Realizado safra 2024/25 | OK | obtido=110,986,134.24; esperado=110,986,134.24 |
| E | Realizado safra 2025/26 | OK | obtido=111,412,524.98; esperado=111,412,524.98 |
| E | Realizado safra 2026/27 (até 30/11/2026) | OK | obtido=39,422,622.00; esperado=39,422,622.00 |
| E | Realizado em meses NÃO fechados (deve ser zero) | OK | obtido=0.00; esperado=0.00 |
| E | Realizado total | OK | obtido=261,821,281.22; esperado=261,821,281.22 |
| E | Soma dos valores por fazenda (inclui CORP e SEM CADASTRO) = total | OK | obtido=261,821,281.22; esperado=261,821,281.22 |
| E | Lançamentos realizados no centro SEM CADASTRO | OK | obtido=13.00; esperado=13.00 |
| E | Apontamentos no talhão SEM CADASTRO | OK | obtido=9.00; esperado=9.00 |
| E | Dias no calendário | OK | obtido=1,826.00; esperado=1,826.00 |
| E | Dias de meses fechados (01/09/2022 a 30/11/2026) | OK | obtido=1,552.00; esperado=1,552.00 |
| E | Primeira data do calendário = 01/09/2022 | OK | obtido=0.00; esperado=0.00 |
| E | Última data do calendário = 31/08/2027 | OK | obtido=0.00; esperado=0.00 |
