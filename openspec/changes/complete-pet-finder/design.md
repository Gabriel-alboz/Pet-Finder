# Design

Fotos: o responsável aprovou a proposta de atestação entre Reflex e Xano
documentada em `docs/photo-upload-proposal.md`. Ela permanece candidata: a
sondagem sintética retornou acesso negado e não comprovou bytes ou persistência.
A ativação depende da validação e publicação seletiva autorizadas.

## Context
Auditoria administrativa 16/11/2026: somente user/event_log e APIs de autenticação,
perfil e auditoria. Inventário sanitizado em backups/xano-definitions/20261116-readonly-audit.
Alterações locais anteriores preservadas. A matriz funcional final do perfil está pendente.

## Goals / Non-Goals
Entregar por dependências, sem simular catálogo/chat ou escrever remotamente sem aprovação.
Manter Reflex/Xano, navegação local /home, componentes e Design System existentes.

## Decisions

- Decisao conceitual aprovada em 27/11/2026: substituir o historico obrigatorio do perfil institucional por ngo_public_profile com owner_id unico. Campos comuns seguem ultima gravacao prevalece, podendo sobrescrever edicao simultanea; publicar/despublicar permanece operacao explicita autenticada.
- Atributos comuns do pet passam a ter pet como fonte proposta. PATCH comum usa allowlist e owner do token; nao aceita status, owner_id ou requests. Adocao e disponibilidade critica permanecem separadas e bloqueadas sem primitiva atomica Xano comprovada.
- Tabelas de revisao antigas sao preservadas. GETs publicados dependem delas; a transicao atualiza as projecoes num corte seletivo e nao usa dual-write. Antes da publicacao aprovada, as novas definicoes sao candidatas e o backend live nao muda.
- Leitura de perfil em cliente próprio com projeção fechada e vínculo de identidade;
  UI preparada sob ativação explícita após matriz manual, sem duplicar autenticação.
- Compatibilidade como função pura de dados reais, sem fixtures na aplicação; retorno
  inclui cobertura, motivos, impedimentos e critérios desconhecidos. Sem chamar isso
  de garantia de adoção. Componentes posteriores usam a mesma função testada.
- Atualização de perfil seletiva sem migração de user; preservar documentos/identidade.
- Pets, imagens e descoberta antes de quiz/match integrado; solicitações antes de chat
  relacionado e notificações. Cada recurso remoto em lote separado.
- Sessão durável requer cookie opaco HttpOnly/Secure e armazenamento compartilhado;
  não colocar Bearer em rx.Cookie/localStorage. Decisão arquitetural a aprovar.
- Transições locais são regras testáveis; sua existência não comprova transação Xano.

## Risks / Trade-offs
Free/v1 sem isolamento: publicação seletiva, backup, controle de concorrência e
reversão por recurso. Sem suporte comprovado a lock/transação/índice único, conclusão
de adoção e upload não podem ser declarados seguros. Polling exige limites e pausa
fora da seção ativa. Não supor serviços de e-mail configurados.

## Migration Plan

Transicao aditiva descrita em docs/execution-plan.md: adicionar ngo_public_profile, completar pet, backfill apenas apos autorizacao e validar projecoes antes do corte de leituras/escritas. Sem dual-write/exclusao. Reversao desativa writers novos e reativa projecoes antigas, preservando tabelas e registros.
Ver docs/execution-plan.md. Nenhuma migração destrutiva. Novas tabelas aditivas;
reversão preferencial desativa endpoints novos, preserva registros/histórico.

## Continuação autorizada em 26/11/2026

A matriz manual de perfil foi aprovada (23/23, duas contas). A leitura está ativa;
PATCH 4138794 publicado, mas edição aguarda teste manual reversível. O Lote C recebeu
autorização e foi publicado seletivamente: quiz_response 918406, Quiz 441639,
GET 4138878 e PUT 4138879. Nenhum teste de escrita executado; flag permanece desligada.
B tem autorização condicionada; apenas schemas e GET são elegíveis enquanto a
concorrência não estiver comprovada. D/E continuam sem autorização de publicação.

D usa snapshots de pet/solicitações e notificações no mesmo conjunto de INSERTs.
Isso cria dependência explícita dos schemas E antes de publicar mutações D; não
desabilitar silenciosamente notificações para publicar um lote incompleto.
E usa conversas ligadas à solicitação, participantes imutáveis, mensagens paginadas
e client_id estável por mensagem para reconciliar timeouts. Receipts são imutáveis
e o cursor de leitura é o máximo observado, evitando regressão por escrita atrasada.
Erros de unicidade, crescimento e falhas parciais precisam de testes runtime.
Atualização da interface é manual e limitada, sem timers em abas ocultas.

A projeção pública de ONG é separada de user e opt-in; revogação deve ser uma nova
revisão. Nunca copiar telefone/email privados como dados públicos por conveniência.
Os novos estados Reflex limpam dados ao trocar sessão e descartam respostas antigas.
Não ativar funcionalidades só por compilar ou publicar.
## Execução do seed demonstrativo

O seed autentica a conta demonstrativa e compara o proprietário de cada item
com a identidade da sessão. Todas as páginas e o total precisam ser
confirmados antes da primeira criação. Uma falha de leitura encerra a
execução. O arquivo local de acessos e a fonte de senhas são ignorados pelo Git.
## Consulta paginada de solicitações

O depurador do Xano apontou `Invalid name: ===` na consulta
`db.query adoption_request`. A comparação da cláusula `where` usa
`==` e continua vinculada ao perfil autenticado e ao ID do participante.
As precondições da stack e a projeção paginada permanecem como no endpoint
original.
## Conversa antes da solicitação

A conversa continua usando os participantes, mensagens e recibos existentes.
O POST de conversas aceita exatamente uma origem: uma solicitação existente
ou um pet disponível. Na origem por pet, o servidor resolve a ONG em
`pet.owner_id` e exige um adotante autenticado. Na origem por solicitação,
mantém as regras de participante e estado já publicadas.

O vínculo opcional `conversation.pet_id` permite identificar novas conversas
por adotante, pet e ONG, com índice único. O identificador da solicitação
passa a ser opcional. Conversas antigas são encontradas pelo identificador da
solicitação quando ela existe. Uma disputa no índice deve ser reconciliada
consultando a conversa autorizada já confirmada. A ativação do botão depende
de migração aditiva, readback e verificação da concorrência no Xano.
