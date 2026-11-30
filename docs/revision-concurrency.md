# Concorrência de pets e adoções — proposta local B/D

As mutações em `staging/xano-revisions` continuam candidatas revisáveis e não
publicadas. As tabelas B e três GETs foram publicados seletivamente, conforme
`continuation-backend-20261126.md`; isso não comprova concorrência. O gerador
`scripts/build_revision_candidates.py` é exclusivamente local, sem publicação.

O agregado de cada pet contém todos os campos e os estados das solicitações.
Cada comando lê a última revisão e exige `expected_revision`. O resultado é uma
nova linha imutável em `pet_revision`, com índice UNIQUE `(pet_id, revision)`.
Dois comandos baseados na mesma revisão disputam a mesma próxima chave: somente
um INSERT deve ser aceito. O perdedor precisa recarregar e pedir nova decisão;
não reaplica automaticamente a intenção sobre outro estado.

A conclusão inclui pet ADOTADO, solicitação CONCLUIDA e recusa das demais ativas
no mesmo snapshot. Aprovação não conclui adoção. Edição e criação de solicitações
usam a mesma disputa para evitar aceitar estado obsoleto. Não há projeção mutável
de status na tabela raiz. A listagem usa anti-self-join para selecionar a revisão
mais recente; isso exige teste real de query, índices e paginação antes de publicar.

`adoption_request_index` é um índice de roteamento imutável, sem status: lista por
participante em páginas e lê a revisão canônica para obter o estado atual. Sua
criação ocorre junto da revisão em transação contendo apenas operações de banco.
As precondições são anteriores à escrita. Histórico limitado a 100 solicitações
por pet nesta proposta para limitar o JSON agregado; atingir o limite falha sem
apagar histórico. Esse limite e o custo das consultas precisam de revisão no Free.

Não se presume isolamento serializável de `db.transaction`. A documentação do Xano
alerta que erros de operações que não são de banco não garantem rollback. A proposta
depende da unicidade efetiva do banco e de rollback de falhas de INSERT, não apenas
da presença de uma transação.

Oito testes locais, incluindo disputas de INSERTs de revisões em SQLite, verificam
edições concorrentes, conclusões concorrentes, cancelamento versus conclusão,
versão obsoleta, terceiros e projeções. Eles comprovam a política local; não
comprovam a semântica dos índices ou transações no Xano.

As candidatas limitam novas edições, interesses e conversas após revisão 200;
permitem um arquivamento posterior e continuam permitindo transições finitas das
solicitações existentes. Com até 100 solicitações históricas, o crescimento de
revisões permanece limitado pelo grafo (até aproximadamente 502 por pet nesse
modelo), sem apagar histórico. Isso não limita bytes de cada snapshot nem garante
capacidade no Free. Chat inicia disputando a revisão do pet para não aceitar um
status invalidado por cancelamento concorrente. Casos nativos permanecem pendentes.

Antes de qualquer publicação B/D: backup de definições, aprovação agrupada de
tabelas/rotas, criação não destrutiva, sintaxe, teste autorizado de unicidade e
rollback, concorrência real em contas sintéticas autorizadas, query latest-revision,
paginação estável, custo Free e reversão seletiva sem apagar histórico. Desativar
escritas novas é a reversão inicial; não restaurar snapshots antigos sobre dados.

Referências oficiais consultadas:
- https://docs.xano.com/xanoscript/function-reference/database-operations
- https://docs.xano.com/the-function-stack/functions/database-requests/database-transaction

## Fotos

`services/images.py` decodifica somente JPEG/PNG/WebP, limita entrada a 5 MiB e
16 milhões de pixels, rejeita animação e corrupção, reduz a 2048 px e reencoda em
JPEG novo sem metadados. Nome aleatório; dados ficam em memória. Isso não basta
para publicar upload: o endpoint deve validar proprietário, vinculação, conteúdo e
armazenamento e impedir acesso direto que contorne a sanitização. Nenhuma imagem
foi enviada ao Xano. Se o Free não suportar essa garantia, manter upload bloqueado.
