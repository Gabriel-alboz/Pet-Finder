# Continuação funcional — publicação B/C e preparação D/E

## Autorização e estado

O responsável autorizou seletivamente novos recursos B/C, condicionados à revisão,
backups, compatibilidade, ausência de colisões e verificação. Não autorizou testes
com escrita, alteração de user/autenticação/perfil, publicação D/E ou deploy frontend.

## Perfil

Script `scripts/validate_profile_edit_manual.py` preparado e testado offline.
Import/runpy sem efeitos; terminal oculto obrigatório; confirmações por conta e
teste extra; alteração mínima de apresentação; originais em memória e restauração
verificada; confronto integral de perfil impede sobrescrita concorrente observável.
Isso não cria compare-and-swap no PATCH existente. Não executar em paralelo com
edições administrativas. Procedimento em `profile-edit-validation.md`.
Flag de edição permanece desligada até resultado funcional do responsável.

## C publicado

Snapshot: `backups/xano-definitions/20261126T153802Z-batch-c-quiz`.

| Recurso novo | ID |
|---|---|
| quiz_response | 918406 |
| Quiz | 441639 |
| GET quiz | 4138878 |
| PUT quiz | 4138879 |

Manifesto registra fontes/hash/IDs, tentativas e verificação dos recursos anteriores.
Nenhuma criação inconclusiva foi repetida. O publicador interrompeu nos defaults
nativos do grupo e na representação da rota/predicado UF; as diferenças foram
inspecionadas e reconciliadas antes da continuação. Identificador de grupo gerado,
Swagger inativo e rota `quiz` exportada como identificador; cidade no predicado
é independente do elemento UF. Nenhuma alteração lógica autorizada foi acrescentada.
Tabela com índice único user_id; auth user e restrição ADOTANTE em GET/PUT;
history=0, headers privados, cache desabilitado e ausência de draft conferidos.
Publicação não comprova persistência funcional: nenhuma conta ou resposta foi alterada.
`PETFINDER_QUIZ_ENABLED=0` permanece. URL real do grupo em `.env.example`.

## B bloqueio parcial

Subconjunto B efetivamente publicado, sem registros:

| Recurso | ID |
|---|---|
| pet | 918407 |
| pet_revision | 918408 |
| Pets | 441640 |
| GET pets | 4138884 |
| GET pets/{pet_id} | 4138886 |
| GET ngo/pets | 4138904 |
| GET ngo/dashboard | 4138947 |

Snapshots `20261126T155742Z-batch-b-read` e
`20261126T170816Z-batch-b-dashboard` em backups/xano-definitions. Fontes, IDs e
preservação dos recursos anteriores confirmados administrativamente. Contadores
de pets são consultas próprias; não inferem solicitações globais a partir de página.
Nenhuma consulta funcional com conta foi executada, flags permanecem desligadas.
O HTTP 429 administrativo foi respeitado com espaçamento de 3 s entre chamadas,
sem repetir POST de criação. Defaults nativos equivalentes foram reconciliados
de modo restrito e cobertos por testes de comparação de fontes.

Escritas que dependem do índice pet/revisão e da consulta de revisão atual não podem
ser publicadas como seguras enquanto não houver testes runtime autorizados. Não
se substitui essa evidência por SQLite ou validação sintática. Upload também precisa
garantir validação do conteúdo no ponto de entrada Xano, sem bypass do Reflex.
Esses bloqueios não autorizam remover requisitos nem modificar o schema user.

## D local

Cliente estrito `services/adoptions.py`, transporte `services/domain_api.py`, UI
`adoptions.py` e integração com detalhes do catálogo. Consulta paginada, apresentação,
revisão esperada, confirmação explícita de transição, aprovar distinto de concluir,
cancelamento, recusa e estado sanitizado de erro. Recarregar após qualquer resultado
ambíguo; não repetir automaticamente. Novas operações sob flag desativada. Backend
canônico continua candidato em staging; não publicado e não operacional.

Histórico por solicitação foi acrescentado ao snapshot, com status, ator por tipo
e data, incluindo recusas por conclusão de outra solicitação. Cliente/GUI permitem
consulta restrita às partes. Notificações são INSERTs na mesma transação de banco
da revisão e do roteamento; schemas E são dependência explícita de D.

## E local

Gerador `scripts/build_communication_candidates.py`: seis tabelas e dez arquivos
de grupo/rotas em staging/xano-communication, validados sintaticamente. Incluem
conversas por solicitação, participantes, mensagens, receipts, notificações e
contadores; cliente estrito e telas Reflex integrados sob flag desligada.
Participante é derivado da conversa; remetente do token. Nome do outro participante
é a única projeção de user nessa listagem; nomes com padrão documental são omitidos.
Nenhum documento, e-mail ou telefone privado é retornado.

Histórico possui cursores anterior/posterior, abre pelas últimas mensagens e mantém
janela de até 100 em memória, permitindo navegar às anteriores. Atualização é
manual e espaçada, sem timers de aba oculta. Texto puro, sem HTML executável.
Mensagem pendente conserva client_id após timeout; não é inserida ficticiamente
no histórico. Mensagem e notificação são INSERTs conjuntos. Receipts imutáveis
usam o máximo cursor para impedir regressão de leitura. Contadores desconhecidos
não são exibidos como zero. D/E não foram publicados nem exercitados no Xano.

Criação de conversa também disputa a próxima revisão do pet, evitando aceitar
um início com status obsoleto durante cancelamento concorrente. Isso ainda depende
da prova nativa de unicidade/rollback. Não se usa lock Python como garantia remota.

## Crescimento e interfaces locais

As candidatas limitam novas edições/interesses/conversas após revisão 200 do pet;
permitem um arquivamento posterior e continuam permitindo a tramitação finita das
solicitações existentes. Há no máximo 100 solicitações históricas por pet. Cada
conversa propõe até 1000 mensagens com sequência única por conversa. São limites
locais revisáveis, ainda não ativados, que precisam integrar a matriz de aceitação.
Não constituem garantia de caber qualquer volume de textos/imagens no Free.

ONG possui editor local completo de campos canônicos, disponibilidade/arquivo,
permissões e preservação após falha. Diretório institucional tem cliente e tela
locais, com projeção opt-in separada ainda não publicada. Catálogo ganhou seletores
com rótulos em português, convivência, detalhes físicos/comportamentais/saúde e
ordenação de compatibilidade dentro da página. Ordenação global no backend ainda
não está implementada; não se apresentam resultados de página como ranking global.

Login e logout limpam os estados relacionados diretamente no servidor; falha dessa
limpeza bloqueia o estabelecimento de outra sessão. Regressões usam a árvore real
de estados Reflex. Persistência durável e recuperação continuam dependentes de
decisão/recursos autorizados; nenhum token foi colocado no navegador.

## Limites e próximos testes

Institucional B publicado seletivamente: `ngo_public_revision` 918440, grupo
Organizations 441647 (canonical `A7eXLPWX`), GET listagem 4139043, detalhe 4139044,
perfil institucional próprio 4139045 e pets relacionados 4139046. PUT não publicado.
Manifesto em `20261126T181121Z-batch-b-organizations-read` confirma publicação e
preservação dos recursos anteriores. Foram reconciliadas somente representações
do exportador: default numérico zero, booleano false omitido, totals:false omitido
e predicado booleano simplificado. Schema/inputs nativos e fontes iniciais foram
preservados; regressões mantêm distintos default alterado, totals:true e false.

Home do adotante local consulta a primeira página autorizada de pets disponíveis
e o próprio quiz salvo quando a flag C estiver habilitada. Mostra até seis cards,
ordenação somente desse recorte, motivos/cobertura/impedimentos e acesso ao detalhe.
Falha no quiz mantém o catálogo acessível; troca de sessão descarta resultados e
erros obsoletos. Nenhuma chamada foi executada com conta real pelo agente.

Diretório institucional local: filtros nome/cidade/UF e disponibilidade usam cursor
decrescente de `owner_id`. Cada requisição lê até 21 candidatas, conta pets de no
máximo 20 e devolve até 20 organizações. Um bloco filtrado pode estar vazio e ainda
ter próximo cursor; a interface informa isso. Não há total global inventado.
O endpoint relacionado só lista pets disponíveis de uma projeção institucional
explicitamente publicada. A tabela pública começa vazia; nenhuma informação de
`user` é copiada automaticamente. PUT institucional permanece bloqueado até prova
nativa de unicidade. Essas consultas precisam de teste de desempenho no Free.

Projeções B reforçadas em 26/11: os três GETs retornam somente campos explícitos,
mesmo se o JSON armazenado tiver extras. Detalhe não carrega mais `requests`.
Backup/reversão e hashes: `backups/xano-definitions/20261126T180530Z-batch-b-projections`.
Definições conferidas após PUT seletivo; nenhum registro alterado.

Xano publica limite Free de 10 requisições/20 segundos, 100 mil registros e 1 GB de
imagens com marca d'água: https://www.xano.com/pricing/ . Medir também os limites
efetivos do workspace; não contornar. Polling e registros de revisão exigem orçamento.

Próximo C: autorização específica de escrita sintética para salvar/recarregar quiz,
atualizar sem duplicação, isolamento e ONG rejeitada; somente depois ativar a flag.
Concorrência B/D exige duas requisições sobre a mesma revisão e um único vencedor,
rollback de falha parcial, cancelamento/conclusão concorrentes e limpeza autorizada.
Nenhum teste que crie registros está autorizado nesta execução.
