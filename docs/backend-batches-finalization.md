# Lotes remotos — estado em 26/11/2026

## Atualização vigente — 27/11/2026

Nenhuma publicação ou escrita remota nesta execução. A edição de perfil passou
na validação final relatada pelo responsável e está habilitada somente no preset
local. B/C: 22 leituras sem falhas, **13 lacunas**; liberar leituras não autoriza
escritores. Demais estados da tabela abaixo são históricos quando divergirem daqui.

| Aprovação futura | Recursos/testes e dependências | Limites e interrupção |
|---|---|---|
| B-TESTE | Duas ONGs e ADOTANTE existentes; pet 918407/revision 918408, grupo 441640; fontes POST/PATCH em staging | Até quatro pets PAUSADOS, 40 revisões, 60 chamadas e um par concorrente. Plano completo em concurrency-manual-plan.md; sem publicar escritores ativos nem DELETE |
| B institucional | PUT ngo/profile candidato, ngo_public_revision 918440; só opt-in, sem copiar user; auth.id e revisão esperada | Provar unicidade owner/revisão nativa antes de ativar; até seis revisões sintéticas retidas, duas ONGs existentes; publicação/despublicação e rejeição de terceiros. Retirar publicação ao final não desfaz histórico |
| C primeira gravação | PUT 4138879 existente, quiz_response 918406; ADOTANTE de teste sem quiz | Um quiz sintético retido, um PUT, até seis chamadas; confirmação explícita, sem DELETE e sem presumir restauração à ausência; ver quiz-write-validation.md |
| D | adoption_request_index e três endpoints candidatos (criar/listar/transicionar), agregado pet_revision | Depende da prova B e limites de agregado; até oito solicitações sintéticas somente após plano/autorização de escrita, sem adoções reais. Publicação não autorizada |
| E | Seis tabelas e nove endpoints de comunicação existentes em staging | Participantes/recibos e idempotência: provar unicidade e rollback; duas conversas, seis mensagens e até doze recibos sintéticos propostos, sem expor contas reais. Publicação não autorizada |

Todos os lotes exigem inventário/backup integral sem registros, hashes, comparação
de drift, validação oficial da fonte exata, manifesto e reversão antes da aprovação.
Reversão de definição não desfaz fixture. Guardar IDs sintéticos, manter PAUSADO/
arquivado quando seguro e preservar histórico; nenhuma exclusão automática.
Parar em 429, acesso indevido, resultado ambíguo de criação, mais de um vencedor
da mesma revisão, raiz órfã ou estouro de orçamento. Não repetir criação inconclusiva.

Cobertura adicional não cabe integralmente no B-TESTE mínimo: o catálogo usa
páginas de 20 e precisa de **21 pets disponíveis** para comprovar próximo bloco;
quatro pets não bastam. Propor ampliação separada até 21 pets sintéticos e orçamento
recalculado, após aprovação nativa, mantendo o teste de disputa inicial limitado.
O diretório também processa 20 ONGs por bloco: prova de próximo cursor exige 21
ONGs publicadas, existentes e autorizadas, não múltiplas revisões da mesma ONG.
Não criar 19 contas para preencher esse cenário; sem contas disponíveis, manter
essa cobertura pendente e a paginação local bloqueada.
Isolamento de quiz/dados próprios exige um segundo ADOTANTE existente; no total,
duas ONGs e dois ADOTANTES autorizados atendem os testes básicos entre proprietários.
Usar um dos pets próprios como PAUSADO para rejeição de leitura de terceiro, depois
DISPONIVEL para detalhes/filtros e associação institucional; histórico preservado.

### Bloqueios reais por domínio

Pets já têm editor Reflex, filtros/consulta/detalhes, pausa/arquivamento, proprietário
e revisão esperada. Nesta revisão, timeout preserva intenção e impede novo POST
até conferência explícita de pet próprio listado com campos iguais. A confirmação
local não prova origem do registro nem unicidade nativa. ACK de criação exige
revisão zero; sucesso agenda atualização do dashboard. Escritores permanecem 0.

PUT institucional local mantém projeção pública independente, publicação voluntária,
allowlist e identidade por token; diretório/pets associados usam owner_id conferido
na leitura. Formulário próprio tem modo de consulta separado da edição. Falta
publicação autorizada, unicidade nativa e teste opt-in/retirada/terceiros/localização.

D/E já possuem serviços, interfaces, contratos e candidatas; não foram recriados.
Adoção precisa serializar criação/transição/conclusão no mesmo agregado do pet,
validar revisão e mapa de solicitações ativas. Chat preserva UUID e intenção após
timeout, verifica participantes e pagina histórico; notificações/recibos usam cursor
máximo e chaves únicas. Sem publicação e prova nativa de concorrência, esses recursos
não são operacionais. Teste SQLite/sintaxe não resolve esses bloqueios.

Upload: Pillow já decodifica/reencoda, limita bytes/pixels e elimina metadados localmente.
Falta validar bytes/storage no Xano ou aprovar atestação servidor a servidor com nonce
e vínculo aos bytes. Criar metadata não é prova; não publicar upload contornável.
Sessão: token privado em memória e logout/guardas ativos; persistência/remember exigem
cofre compartilhado e cookie HttpOnly opaco aprovados. Recuperação exige POST genérico,
entrega real verificada e consumo atômico/revogação; endpoint legado inseguro não é
chamado. Nenhum e-mail simulado ou Bearer em cookie/browser foi introduzido.

Revisão funcional posterior: [matriz de leitura B/C](domain-functional-validation.md),
[quiz com escrita controlada](quiz-write-validation.md) e
[relatório atual](functional-validation-followup-20261126.md). Nenhuma publicação,
teste funcional ou alteração remota adicional foi executada nesta revisão.

Estado vigente: A autorizado e publicado; B/C receberam autorização condicionada
na continuação desta entrega. D/E continuam sem autorização de publicação.
Nenhum teste de escrita em conta real ou criação de registros sintéticos está autorizado. O Free tem
somente v1 publicada; antes de cada lote, renovar inventário administrativo,
backup sem registros, comparação de drift e validação da candidata exata.

| Lote | Recursos | Estado e dependências |
|---|---|---|
| A | PATCH account/profile, user existente sem alteração de schema | Publicado 4138794; GET 4113519 preservado. Testes de edição e ativação de escrita pendentes. |
| B | pet, pet_revision, projeção pública ONG, pet_image; catálogo/ONGs e operações próprias | pet 918407, pet_revision 918408 e grupo Pets 441640; GETs 4138884/4138886/4138904/4138947. Institucional: ngo_public_revision 918440, Organizations 441647 e GETs 4139043–4139046 publicados. Mutação, PUT institucional e fotos bloqueados. Flags desligadas até validação. |
| C | quiz_response; GET/PUT quiz e resultados sobre pets reais | Tabela 918406, grupo 441639, GET 4138878 e PUT 4138879 publicados. Wizard/cliente locais; escrita funcional não executada, flag desligada. Ranking somente dentro da página, sem ranking global. |
| D | adoption_request_index + requests no agregado pet_revision; criar/listar/transicionar | Candidatas de revisão local em staging; depende de B e prova de unicidade/rollback no Xano. |
| E | conversation, conversation_participant, message, message_read_receipt, notification, notification_read_receipt | Seis tabelas, nove endpoints candidatos, clientes e interfaces locais, sob flag desligada. Não publicado. Integração real e concorrência dependem de aprovação e testes. |

## B: pets, catálogo e ONGs

Proprietário pelo token; criação/edição somente ONG; leitura de pets disponíveis
para usuários autenticados e leitura privada dos próprios pela ONG. Validação de
campos, limites, enums, revisão esperada, filtros combinados e páginas até 20.
Nunca projetar `user` privado como contato público: requer allowlist e publicação
institucional explícita. Não inferir autorização pública do cadastro existente.

Arquivos: `xano/table/pet*.xs`, `staging/xano-revisions/api/pets`,
`Pet_Finder/services/pets.py`, `catalog.py`, `services/images.py`.
Não misturar o antigo PATCH bloqueado com a alternativa por revisões.

Aceitação: duas ONGs sintéticas autorizadas não editam pets entre si, ADOTANTE
rejeitado, filtros/paginação/status corretos, disputa de revisão gera um vencedor,
arquivamento preserva histórico, fotos rejeitam corrupção/conteúdo excedente e
requisições diretas não contornam a validação. Índices e queries JSON precisam de
prova runtime/custo no Free. Sanitização Python local não comprova upload seguro.

## C: quiz e match

Uma resposta por usuário, proprietário exclusivamente pelo token, PUT idempotente,
allowlist e versão fixa; não bloquear catálogo por ausência de quiz. Match usa
preferências e pets reais, cobertura informacional e impedimentos, sem percentuais
inventados. Testar ausência de dados, isolamento, recarga/atualização e indisponíveis.
Revisar consentimento e exposição de respostas; nunca listar respostas de terceiros.

## D: adoções

Detalhes em `revision-concurrency.md`. Roteamento imutável por participante e estado
canônico na revisão do pet. Limite proposto de 100 solicitações históricas por pet
precisa ser aceito. Somente ADOTANTE cria/cancela as próprias; ONG controla somente
as recebidas. Conclusão exclusiva e recusa das outras ativas no mesmo snapshot.
Aceitação obrigatória inclui duas conclusões simultâneas, criação versus retirada
de disponibilidade, cancelamento versus conclusão, repetição e edição obsoleta.
SQLite local e validação sintática não substituem essa matriz no Xano.

## E: chat e notificações

Definir início por solicitação autorizada e participantes imutáveis; remetente pelo
token, limite textual, cursor/paginação, estado de leitura por participante. Nenhum
ID enviado pelo cliente concede participação. Notificação somente ao destinatário;
links internos devem revalidar autorização. Polling somente na conversa ativa,
com intervalo/backoff e pausa quando oculta; não prometer realtime no Free.
As candidatas locais inserem mensagem e notificação na mesma transação, com chaves
únicas de evento e cliente; transições D inserem suas notificações junto da revisão.
Isso depende de prova nativa de rollback, não de uma declaração de transação.
Atualização da interface é manual com intervalo mínimo; polling automático não
foi ativado. Recibos são append-only e usam cursor máximo, com reconciliação
somente por leitura após colisão; falha sem confirmação não significa sucesso.
Aceitação: terceiros bloqueados em todos os IDs, remetente forjado rejeitado,
paginação sem perda/duplicação, leitura e contadores próprios, falhas/reconexão.

### Recursos locais D/E para próxima autorização

Proposta consolidada de publicação seletiva, ainda sem autorização:

| Etapa | Recursos e dependências | Permissões, idempotência e critério de liberação |
|---|---|---|
| DE-0: schemas | Adoption Request Index e seis tabelas Communication já candidatas, grupos Adoptions/Communication | Aditivos e vazios, índices únicos/FKs; não alterar user/pet/perfil nem copiar registros. Nomes/rotas e limites Free conferidos antes de criar |
| DE-1: leituras | GET requests, histórico; GET conversations, messages, unread, notifications e notifications/unread | Dependem dos schemas e do agregado B para solicitações. Token identifica ator; roteamento/participantes/destinatário restringem cada consulta; allowlist e páginas até 20. Seguras para publicar separadamente somente após revisão de fontes, com flags desligadas; sem dados não comprovam isolamento |
| DE-2: recibos | POST conversations/{id}/read e notifications/{id}/read | Independentes de editar pet, mas ainda exigem prova nativa de unicidade e reconciliação; cursor máximo não pode regredir. Não liberar apenas porque são append-only |
| DE-3: mensagens | POST conversations/{id}/messages | Chave única conversa/remetente/client_id, sequência única por conversa, remetente pelo token, limite de 2000 caracteres. Mensagem+notificação na mesma transação de INSERTs; erro/timeout precisa de prova de rollback/reconciliação |
| DE-4: agregado | POST pets/{pet_id}/requests, PATCH requests/{request_id}, POST conversations | Dependem do pet_revision único e de notification; conversa disputa revisão com cancelamento. Não liberar sem unicidade/rollback, rejeição de obsoleto e dupla conclusão comprovadas |

Cada etapa exige autorização explícita, backup prévio, fontes/hash, inventário e
manifesto antes/depois. Criação inconclusiva nunca é repetida automaticamente.
Não incluir teste com registros nessa autorização de definições. Não publicar
DE-2/3/4 como escritores ativos para conseguir testá-los; usar o procedimento
controlado de rascunho somente se comprovado e aprovado no plano de concorrência.
Nenhuma dessas etapas altera os endpoints B/C existentes.

Reversão: desligar flags e, com autorização, negar acesso somente aos novos
endpoints identificados no manifesto. Preservar tabelas, registros e histórico;
não substituir estado por um snapshot antigo nem excluir recursos. Testes de
aceitação: dois participantes e terceiro bloqueado, tentativa de forjar remetente,
UUID repetido com conteúdo igual/diferente, timeout após commit, colisão de sequência,
recibo igual/fora de ordem, paginação, notificação única, cancelamento concorrente
e conclusão exclusiva. Fixtures e limites são aprovados à parte, sem dados reais.

D: grupo Adoptions, tabela `adoption_request_index`, `GET requests`,
`POST pets/{pet_id}/requests`, `PATCH requests/{request_id}` e
`GET requests/{request_id}/history`. Depende de pet/pet_revision B e notification E.
Não autorizar D isolado sem resolver essa dependência transacional e a disputa
de conclusão de adoção. Propriedade deriva exclusivamente do token/roteamento.

E: grupo Communication, tabelas `conversation`, `conversation_participant`,
`message`, `message_read_receipt`, `notification`, `notification_read_receipt`.
Endpoints `GET/POST conversations`, `GET/POST conversations/{id}/messages`,
`POST conversations/{id}/read`, `GET conversations/{id}/unread`,
`GET notifications`, `POST notifications/{id}/read`, `GET notifications/unread`.
Todos exigem autenticação e verificação do participante/destinatário. Início de
conversa disputa a mesma revisão do pet com cancelamento; não confiar em uma
consulta antiga de status. Nenhuma tabela/API D/E foi criada remotamente.

Antes de aprovação: renovar inventário, validar fontes exatas, preservar backup
e hashes, conferir nomes/índices, preparar negação seletiva para reversão e reservar
orçamento de registros. Testar dados sintéticos mediante autorização separada:
terceiros, UUID repetido, timeout após commit, colisão de sequência/recibo,
paginação em ambas direções, eventos sem duplicação, rollback e dupla conclusão.

## Backup, reversão e aprovação

Para cada lote B–E: listar IDs e fontes antes/depois, hashes apenas de definições,
schema/índices, dependências e configurações de histórico/cache. Não exportar dados
pessoais. Aprovar primeiro criação de recursos e depois um plano separado para
testes com escrita e limpeza segura. Não migrar ou apagar tabelas existentes.

Reversão inicial: desligar flags e desativar seletivamente novos endpoints mediante
autorização; preservar tabelas/histórico e rastreabilidade. Não fazer downgrade de
dados que já tiveram novas escritas. Conflito de contrato, índice não suportado ou
validação insuficiente bloqueia somente o lote afetado. Sem garantia de isolamento,
não liberar edição concorrente ou conclusão de adoção.

Sessão persistente e recuperação real de senha são decisões transversais, ainda
pendentes em `session-and-recovery-decision.md`. Nenhum token é persistido no
navegador como atalho e nenhum envio de e-mail é simulado.
