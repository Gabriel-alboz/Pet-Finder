# Contratos convencionais candidatos

Status: fontes XanoScript locais em `staging/xano-conventional/`; nao publicados.
As rotas publicadas continuam no modelo anterior ate um corte seletivo autorizado.

## Perfil institucional

| Metodo e rota | Payload/retorno | Autorizacao |
|---|---|---|
| GET `ngo/public-profile` | `{published, fields, updated_at}`; perfil vazio retorna campos em branco e `published=false` | somente ONG autenticada; dono por `$auth.id` |
| PUT `ngo/public-profile` | allowlist dos seis campos publicos e `published`; `{saved,id}` | somente ONG autenticada; `owner_id` nunca aceito |
| GET `organizations`, `organizations/{ngo_id}`, `organizations/{ngo_id}/pets` | mantem envelope de diretorio, detalhe e pagina de pets | projecao publicada; sem campos privados de `user` |

Campos comuns do perfil usam ultima gravacao prevalece. Edicoes simultaneas podem
se sobrescrever; criacao simultanea da primeira linha e protegida por owner_id
unico, mas uma requisicao concorrente pode receber conflito e deve reler, sem
retry de escrita automatico.

## Pets

| Metodo e rota | Payload/retorno | Autorizacao |
|---|---|---|
| POST `ngo/pets` | campos comuns; resposta `{id}`; status inicial forcado a `PAUSADO` | ONG por `$auth.id` |
| PATCH `ngo/pets/{pet_id}/details` | atributos comuns, sem owner/status/requests; resposta `{id}` | dono do pet validado no backend; ADOTADO e rejeitado |
| GET `pets`, `pets/{pet_id}`, `ngo/pets`, `ngo/dashboard` | envelopes existentes; linha `pet` convencional | leitura autenticada e allowlist de saida |

Disponibilidade, arquivamento e ADOTADO nao pertencem ao escritor comum. O PATCH
comum usa atualizacao de colunas explicitamente permitidas; o comportamento sob
concorrencia com uma transicao critica ainda precisa de comprovacao no runtime
Xano. Enquanto isso, o escritor comum fica opt-in e o estado critico continua
bloqueado. Nenhum teste de sintaxe comprova atomicidade.

## Transicao e reversao

1. Backup e manifesto dos recursos afetados.
2. Criar tabela/adicionar campos sem apagar os legados.
3. Backfill aditivo autorizado, validando contagens e proprietarios sem expor dados.
4. Publicar leitores para a fonte convencional em lote, sem dual-write.
5. Validar contratos, privacidade, filtros e ownership.
6. So entao habilitar clientes no ambiente alvo.
7. Reverter leitores/clientes ao snapshot anterior se houver divergencia; preservar
   as linhas convencionais e tabelas historicas para reconciliacao manual.

Nenhuma migracao ou publicacao remota esta autorizada neste ciclo.

Estado remoto em 27/11/2026: tabela `ngo_public_profile` criada no workspace 151970/v1 como ID 918801, vazia. Os contratos abaixo continuam candidatos; os endpoints 4139043–4139046 publicados não foram alterados.
# Correção de paginação observada em 27/11/2026

Solicitações: GET 4140870 teve `$result` substituído por `$request_page` após
backup e validação oficial. Readback confirmado; o responsável informou que o
HTTP 500 persistiu na consulta autenticada. A causa exata permanece pendente.
PATCH 4140871 recusa `CONCLUIDA` antes de modificar dados, até comprovação da
concorrência. Readback confirmado; transições restantes não foram certificadas.

Fotos: o contrato em `staging/photo-upload/` é candidato local e não foi
publicado. A sondagem sintética autorizada recebeu HTTP administrativo 200 com
`status: exception` e `ERROR_CODE_ACCESS_DENIED`, sem confirmar leitura e escrita
de bytes. Consultas de fotos e envio permanecem desativados por padrão.

O responsável relatou GET autenticado com HTTP 200 e zero itens, enquanto a
leitura administrativa identificou três pets associados à mesma conta. O GET
`ngo/pets` 4138904 foi atualizado seletivamente para projetar campos sob
`items` e devolver `items`, `curPage`, `nextPage` e `itemsTotal`. O filtro por
`owner_id == $auth.id` e a ausência de filtro de status foram preservados.
Backup e readback: `backups/xano-definitions/20261128T010902Z-owned-pets-pagination`.
Validação oficial de sintaxe e readback passaram. Após a publicação, o
responsável relatou GET autenticado HTTP 200 com `data` objeto, três itens
recebidos e normalizados, todos da conta, e três registros próprios na leitura
administrativa. O responsável também confirmou visualmente os três pets e os
controles de edição e disponibilidade na interface. O responsável confirmou que
um pet permaneceu disponível após atualizar a lista, mas não apareceu no catálogo.
O GET de catálogo 4138884 tinha a mesma projeção; foi corrigido seletivamente,
mantendo os filtros e o estado DISPONIVEL. Sintaxe e readback foram aprovados;
backup: `backups/xano-definitions/20261128T011414Z-catalog-pagination`.
Após a publicação, o responsável confirmou que o pet disponível aparece no
catálogo da conta adotante. Outras transições aguardam confirmação.

O formato de paginação anteriormente presumido pelo cliente continha
`items`, `curPage`, `nextPage` e `itemsTotal`, e pode conter
`itemsReceived`, `prevPage`, `offset`, `perPage` e `pageTotal`. O cliente
normaliza esses metadados para o formato interno e mantém a validação estrita
dos campos de cada pet quando recebe esse formato. O responsável relatou que
`data` é uma lista na resposta autenticada de `ngo/pets` (relato do responsável).
O cliente aceita essa lista e preserva metadados de paginação no envelope quando
presentes; quando ausentes, total e próxima página permanecem desconhecidos,
sem inferência pela quantidade de itens. A estrutura efetiva dos metadados do
envelope ainda não foi observada. A listagem própria inclui todos os estados e o servidor
deriva o proprietário do token; o catálogo seleciona apenas `DISPONIVEL`.
Uma consulta administrativa encontrou 16 linhas pausadas e o validador aceitou
as 16; isso não identifica o cadastro relatado nem comprova a resposta HTTP
autenticada da interface. O dashboard e as transições ainda requerem validação
funcional com a conta autorizada; a transação publicada não comprova isolamento
de concorrência. Não houve criação ou alteração de registros nesta correção.

## Communication — extensão candidata

O POST `conversations` aceita `request_id` ou `pet_id`, exatamente um.
Para `pet_id`, somente um adotante autenticado pode iniciar conversa sobre
um pet disponível. A ONG vem de `pet.owner_id`. O retorno segue
`{data: {id}}`. As demais operações continuam verificando os participantes.
O contrato depende da aplicação aditiva e da verificação do índice no Xano.
`PETFINDER_PET_CHAT_ENABLED` permanece desligada por padrão.
