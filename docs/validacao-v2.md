# Validação da V2 (rodada única, no fim da fase)

Rodada com o Desktop aberto no projeto 02 e dados carregados.

| Verificação | Script | Resultado |
|---|---|---|
| Modelo (relacionamentos, ambiguidade, integridade, totais) | `validar_modelo.ps1` | 73 OK, 0 falhas |
| Números do relatório (20 visuais lidos, 34 consultas) | `conferir_relatorio.py` | 70 OK, 0 falhas |
| Medidas contra os CSV (pandas) | `conferir_medidas.py` | 55 OK, TUDO OK |
| Carga do Power Query contra o gabarito | `validar_f2.py` | 43 OK, TUDO OK |

Números de referência iguais aos do projeto 01: realizado 2025/26 R$ 111.412.524,98; orçado dos meses fechados R$ 111,69 Mi; desvio −R$ 0,28 Mi (−0,2%); SEM CADASTRO R$ 202.763,72; efeito preço −2,49 Mi; efeito quantidade +1,11 Mi; diesel −R$ 0,28/l contra a ANP.

Observação: a contagem de `conferir_relatorio.py` caiu de 106 para 70 porque os cartões viraram faixas HTML (texto, sem valor numérico para a rotina ler). O script agora também lê os visuais Deneb (função `dataset`) e ignora as medidas de SVG e HTML.
