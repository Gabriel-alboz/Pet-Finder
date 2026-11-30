# Compatibilidade implementada localmente

`Pet_Finder/domain/matching.py` calcula pontos deterministicamente sobre dados
fornecidos. Não contém pets fictícios, chamadas HTTP ou armazenamento.
Quiz pode ser ignorado para pesquisar animais.

| Critério | Peso |
|---|---:|
| Espécie | 20 |
| Porte | 15 |
| Energia | 20 |
| Tipo de residência | 15 |
| Crianças / outros animais | 7,5 + 7,5 |
| Faixa etária | 5 |
| Cidade e UF | 10 |

Pontuação = pontos compatíveis / peso avaliado × 100. Cobertura = peso avaliado
de 100 possíveis. O consumidor deve mostrar os dois: 100% com cobertura 20% não
equivale a 100% com cobertura total. Nenhuma evidência produz score ausente e
nenhuma recomendação. Valor DESCONHECIDO conta como ausência de informação.
Preferência vazia significa sem preferência, sem pontuação inventada.

Pet indisponível ou sem disponibilidade confirmada impede recomendação. Conflitos
explícitos com crianças/outros animais ou necessidades especiais não aceitas também
impedem. Quando o adotante não possui crianças/outros animais, a restrição não se
aplica; não se inventa compatibilidade comportamental do pet. Ausência de atributos
é indicada separadamente de incompatibilidade. Score zero não recomenda.

Retorno inclui score, coverage, eligible, reasons, unknown e blockers. Não representa
garantia de adoção nem avaliação veterinária/comportamental. O algoritmo está testado
offline; ainda não há tela de resultados com dados reais nem serviço remoto de
match publicado. Não marcar RF-09 como concluído.
