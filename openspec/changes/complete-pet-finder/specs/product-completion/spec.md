## Purpose

Concluir incrementalmente os fluxos reais de adoção responsável, preservando propriedade,
privacidade e evidências distintas para testes locais e execução publicada.

## ADDED Requirements

### Requirement: Credential-free browser router serialization
A aplicação SHALL não enviar valores de headers de entrada ao navegador por
hidratação, deltas, objetos router ou eventos encadeados. Cookie, Authorization e
headers personalizados SHALL permanecer disponíveis somente no servidor quando
necessários. O filtro SHALL preservar navegação e payloads funcionais dos eventos,
sem persistir tokens ou alterar a versão do framework por conveniência.

#### Scenario: Headers in a state update and chained event
- **WHEN** headers contêm marcadores sintéticos de credenciais e um estado/evento é serializado pelo formato Socket.IO
- **THEN** os marcadores não aparecem na saída e os objetos originais no servidor não são alterados

### Requirement: Reversible manual profile validation
O teste manual SHALL solicitar credenciais e confirmações sem eco, preservar
originais exclusivamente em memória, limitar a alteração a apresentação e confirmar
restauração por GET. Importar o script SHALL não executar HTTP ou solicitar entrada.
Dados concorrentes divergentes SHALL impedir sobrescrita automática.

#### Scenario: Manual diagnostic fails
- **WHEN** configuração, autenticação, contrato, leitura, PATCH ou restauração falha
- **THEN** o script identifica etapa, categoria, status HTTP disponível e estado conservador da operação, sem imprimir exceção bruta ou valores pessoais

#### Scenario: Read-only diagnosis
- **WHEN** o script é iniciado sem modo de edição ou com --read-only
- **THEN** executa somente login, GET próprio e pré-validações locais, sem PATCH, confirmação de escrita ou inferência de restauração de execução anterior

#### Scenario: Timeout and unchanged read
- **WHEN** uma tentativa de PATCH fica sem resultado e GET ainda mostra o original
- **THEN** a escrita continua indeterminada e a restauração pendente, sem afirmar que nada ocorreu ou sobrescrever valores desconhecidos

#### Scenario: Rejection and original snapshot observed
- **WHEN** PATCH retorna HTTP 400 ou 422 e GET observa os originais
- **THEN** o diagnóstico distingue rejeição HTTP, assinatura fixa de erro e igualdade observada, sem inferir rejeição anterior à escrita apenas pelo status ou declarar restauração

#### Scenario: Consultation during recovery
- **WHEN** o responsável escolhe CONSULTAR no novo mecanismo de recuperação
- **THEN** a tentativa executa somente GET mesmo se a alteração própria ficar visível; o processo antigo continua intacto e não incorpora código novo

#### Scenario: Pending CLI exit
- **WHEN** a CLI termina a matriz com restauração pendente
- **THEN** mantém os originais em memória e oferece somente consultas manuais ou encerramento explícito com pendência; não declara encerramento seguro nem repete PATCH

#### Scenario: Verified precondition rejection
- **WHEN** a edição recebe erro nativo de entrada com mensagem fixa de precondição e o modo administrativo opt-in confirma a definição completa esperada e a posição antes do único db.patch
- **THEN** a escrita é classificada como rejeitada e leituras iguais ao original dispensam restauração; falta de prova mantém pendência e divergência impede sobrescrita

#### Scenario: Optional profile input correction
- **WHEN** a declaração local de opcionais recebe nulabilidade e default null
- **THEN** somente about_me, description e adoption_preferences mudam; publicação depende da reconciliação anterior, backup integral, validação oficial e conferência remota; coerções de vazio e nulo exigem aceitação runtime separada

#### Scenario: Native export omits nullable default syntax
- **WHEN** o exportador publicado omite =null nas três declarações nullable opcionais
- **THEN** a conferência exige default null e nullable true no schema nativo e igualdade do restante da fonte; não normaliza declarações ou regras arbitrárias

#### Scenario: Unknown profile parameters candidate
- **WHEN** é preparada rejeição explícita de chaves desconhecidas
- **THEN** a candidata usa util.get_raw_input, decodifica JSON textual e valida objeto/allowlist antes da consulta e escrita de usuário; permanece local até fundamentação técnica, validação oficial e autorização específica, e sua aceitação funcional permanece pendente de runtime autorizado

#### Scenario: Authorized raw input guard publication
- **WHEN** a autorização exige fundamentação da entrada bruta e existe referência técnica para encoding none seguida de json_decode e validação oficial da candidata
- **THEN** a publicação seletiva preserva os opcionais nullable e demais regras, compara endpoints e schemas de tabelas e mantém a edição desativada até validação manual do guard no runtime

#### Scenario: Targeted negative profile matrix
- **WHEN** o responsável escolhe --extra-fields após ter aprovado edição/restauração das duas contas
- **THEN** não repete as edições de apresentação; exige autorização por PATCH negativo, informa resultado por caso, compara as duas contas e retém originais se houver timeout ou divergência sem sobrescrever dados desconhecidos

#### Scenario: Partial manual profile result
- **WHEN** edição, isolamento e restauração são aprovados pelo responsável mas os casos extras não são autorizados
- **THEN** a evidência é registrada como relato parcial, não como aprovação integral da matriz nem liberação da edição

#### Scenario: Ambiguous profile write
- **WHEN** há timeout depois da tentativa de alteração
- **THEN** o teste consulta o estado e tenta restaurar apenas uma alteração observada própria, sem presumir falha da escrita

### Requirement: Idempotent messages and monotonic read evidence
Mensagens SHALL ter identificador estável por conteúdo pendente e unicidade de
conversa/remetente/identificador. O remetente SHALL vir do token. Mensagem e
notificação SHALL ser aceitas conjuntamente. Leitura SHALL não regredir por corrida.
Conteúdo SHALL ser apresentado como texto, sem execução de HTML ou Markdown.

#### Scenario: Message acknowledgement is lost
- **WHEN** uma confirmação de envio não chega ao cliente
- **THEN** o conteúdo e o identificador ficam preservados para reconciliação, sem inventar mensagem no histórico

#### Scenario: Draft edited after an ambiguous send
- **WHEN** o usuário modifica o rascunho ou tenta trocar de conversa antes de confirmar um envio pendente
- **THEN** a intenção pendente não é substituída; a reconciliação usa o mesmo conteúdo e identificador e preserva o novo rascunho

### Requirement: Sanitized manual domain validation
A matriz manual B/C SHALL exigir consentimento antes de autenticar, limitar chamadas
aos grupos e métodos publicados e manter credenciais/respostas em memória. A matriz
de leitura SHALL não enviar PUT/PATCH/DELETE nem criar registros de domínio. Blocos
vazios SHALL não comprovar filtros, detalhes ou isolamento com registros existentes.
Saída SHALL conter somente categorias e caminhos fixos seguros, sem valores pessoais.

#### Scenario: No record is available for detail validation
- **WHEN** as listagens autorizadas não retornam registros
- **THEN** o teste registra cobertura pendente, sem adivinhar IDs ou inventar aprovação

### Requirement: Explicit NGO public projection
O diretório SHALL usar somente projeção institucional explicitamente publicada,
separada do cadastro privado. Campos extras, documentos e contatos privados SHALL
não ser projetados. A revisão pública mais recente SHALL prevalecer inclusive na revogação.

#### Scenario: NGO did not publish a public profile
- **WHEN** existe cadastro privado mas nenhuma projeção pública ativa
- **THEN** o diretório não transforma esse cadastro em publicação implícita

### Requirement: Optimistic aggregate revisions
Operações de pet e solicitação SHALL usar revisão esperada e uma inserção com
unicidade de pet/revisão para impedir duas alterações sobre a mesma revisão.
Estado do pet e solicitações SHALL mudar na mesma revisão aceita; edição antiga,
cancelamento concorrente e dupla conclusão SHALL falhar sem sobrescrever vencedor.
Essa estratégia SHALL permanecer candidata até comprovar o índice e consultas no Xano.

#### Scenario: Two writers use the same revision
- **WHEN** duas operações partem da mesma revisão do mesmo animal
- **THEN** no máximo uma próxima revisão é aceita pelo índice único

### Requirement: Optional versioned quiz
O adotante SHALL responder uma pergunta por etapa, voltar sem perder respostas,
salvar uma representação atual única e recarregá-la. ONG SHALL não gravar quiz.
Falhas SHALL preservar respostas sem simular sucesso ou bloquear catálogo.

#### Scenario: Only quiz reading is accepted
- **WHEN** os critérios de GET forem aprovados mas PUT continuar pendente
- **THEN** uma flag de leitura independente permite consultar respostas e recomendações sem habilitar salvamento ou edição do quiz

#### Scenario: Retake quiz
- **WHEN** adotante salva novamente as respostas
- **THEN** a representação corrente é atualizada sem criar duplicatas por usuário

### Requirement: Private messaging and notification routing
Mensagens SHALL permitir somente participantes, limitar texto a 2000 caracteres e
derivar remetente do token. Destinatário de notificação SHALL ser derivado do evento
e participantes, nunca de ID arbitrário fornecido pelo cliente.

#### Scenario: Spoofed sender or recipient
- **WHEN** terceiro tenta enviar mensagem ou definir destinatário de evento alheio
- **THEN** a operação é rejeitada sem exposição do conteúdo

### Requirement: Private profile integration
O sistema SHALL consultar perfil com token privado e verificar ID e tipo contra a
sessão. A ativação SHALL depender da matriz final das duas contas. Erros SHALL ser
sanitizados e dados anteriores SHALL ser limpos em logout, falha ou troca de conta.

#### Scenario: Unexpected owner
- **WHEN** a API devolve um perfil de identidade diferente da sessão
- **THEN** nenhum dado desse perfil é apresentado

### Requirement: Explainable compatibility
O match SHALL usar pesos espécie 20, porte 15, energia 20, residência 15,
crianças/outros animais 15, idade 5 e localização 10. Dados ausentes SHALL ser
excluídos da base avaliada, com cobertura explicitada. Nenhuma evidência SHALL
produzir pontuação ausente. Incompatibilidade explícita de convivência SHALL
impedir recomendação, assim como pet indisponível. O quiz SHALL ser opcional.

#### Scenario: Missing evidence
- **WHEN** atributos ou preferências não permitem comparação
- **THEN** esses critérios não são inventados e a cobertura diminui

### Requirement: Publication boundaries
Toda escrita remota SHALL depender de autorização de lote com recursos, backup,
validação e reversão. Código local SHALL não representar funcionalidade publicada.

#### Scenario: Unapproved batch
- **WHEN** não existe autorização de escrita para o lote
- **THEN** somente implementação e testes locais avançam

### Requirement: Closed public projections
O backend SHALL projetar campos explícitos de pets e da apresentação institucional.
Armazenar JSON SHALL NOT autorizar retornar novas chaves automaticamente. A ONG
SHALL publicar sua apresentação explicitamente, sem cópia de dados privados de user.

#### Scenario: Extra stored field
- **WHEN** uma revisão contém uma chave interna adicional
- **THEN** a chave não aparece nas respostas de catálogo, detalhe ou listagem própria

### Requirement: Bounded organization discovery
O diretório SHALL combinar nome, cidade, UF e disponibilidade usando blocos com
cursor decrescente e processamento de até 20 candidatas por chamada. Um bloco vazio
com próximo cursor SHALL permitir continuar. Nenhum total global SHALL ser inventado.
Pets relacionados SHALL estar disponíveis e pertencer à organização publicada.

#### Scenario: Empty filtered block
- **WHEN** nenhuma candidata do bloco possui pets disponíveis e existem candidatas posteriores
- **THEN** a resposta mantém próximo cursor e a interface permite continuar a busca

### Requirement: Controlled reversible profile validation
A validação funcional de edição SHALL obter consentimento local antes de escrita,
reter originais somente em memória, detectar alterações concorrentes e restaurar
somente a própria alteração reconhecida. Erro de restauração SHALL ser explícito.

#### Scenario: Concurrent profile edit
- **WHEN** os valores atuais divergem tanto do original quanto da alteração temporária
- **THEN** a restauração automática não sobrescreve a edição concorrente

### Requirement: Monotonic read receipts
Recibos de mensagens SHALL identificar participante e mensagem da conversa e manter
cursor efetivo máximo. Uma colisão de unicidade SHALL exigir reconciliação por leitura
antes de confirmar sucesso. Falha de banco sem recibo confirmado SHALL NOT retornar sucesso.

#### Scenario: Concurrent identical receipt
- **WHEN** dois recibos da mesma mensagem disputam a chave única
- **THEN** o perdedor somente confirma sucesso após consultar um cursor igual ou superior

### Requirement: Evidence scoped local activation
A aplicação SHALL separar leitura própria, gravação e descoberta avançada nas flags.
Relatos do responsável SHALL identificar contas e limites observados. Listas vazias
SHALL NOT comprovar detalhes, filtros, paginação ou isolamento de recursos preenchidos.

#### Scenario: Approved empty lists
- **WHEN** somente o primeiro bloco sem filtros e sem registros foi validado
- **THEN** o preset local libera essa leitura, bloqueia eventos de detalhes e próximos blocos e mantém mensagens de ausência e erro

#### Scenario: Profile save from an old session generation
- **WHEN** uma resposta de gravação chega após troca da geração da sessão
- **THEN** ela não altera mensagens, formulário ou autenticação da geração atual

### Requirement: Ambiguous pet creation
O editor SHALL preservar a intenção após falha de confirmação e bloquear repetição
automática ou manual do mesmo envio até reconciliação explícita de registro próprio.
Esse bloqueio local SHALL NOT ser apresentado como prova de concorrência no Xano.

#### Scenario: Timeout after pet submission
- **WHEN** a confirmação do cadastro não é recebida
- **THEN** o formulário permanece e um segundo POST não é enviado; a conferência exige registro próprio listado e campos iguais à intenção

### Requirement: Mutable institutional public profile
Cada ONG SHALL possuir no maximo um perfil publico relacional, separado de user. Atualizacoes comuns usam ultima gravacao prevalece; publicar/retirar publicacao exige autorizacao no backend. Dados privados SHALL NOT ser projetados.

#### Scenario: Concurrent common edits
- **WHEN** duas edicoes comuns chegam simultaneamente
- **THEN** a ultima pode sobrescrever a anterior; nao ha merge nem historico prometido

### Requirement: Mutable common pet attributes and critical state separation
A tabela pet SHALL ser a fonte proposta dos atributos comuns. PATCH comum usa allowlist/owner do token e nao altera status, owner_id ou requests. ADOTADO e conclusao SHALL exigir operacao atomica backend; sem primitiva comprovada, permanecem bloqueados.

#### Scenario: Common edit races with adoption
- **WHEN** uma edicao comum ocorre junto a uma transicao de adocao
- **THEN** PATCH comum nao envia status nem pode restaurar disponibilidade

### Requirement: First quiz controlled acceptance
Um teste sem quiz anterior SHALL exigir autorização explícita de criação e retenção,
reler a ausência e enviar no máximo um PUT, sem exclusão ou restauração fictícia.

#### Scenario: First quiz timeout
- **WHEN** o único PUT tem resultado indeterminado
- **THEN** o teste somente consulta, não repete e não declara confirmação do ACK por observar respostas iguais
