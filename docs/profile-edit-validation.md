# Diagnóstico sanitizado do teste manual de perfil — 27/11/2026

## Estado atual — validação funcional relatada e ativação local

O responsável confirmou a matriz final: **14/14 aprovados**, dois controles
legítimos HTTP 200 e doze negativos HTTP 400, nas duas contas existentes. Chaves
desconhecidas/owner_id e corpos array/null/texto/número foram rejeitados; originais
e isolamento observados; `MATRIZ_CAMPOS_EXTRAS_APROVADA` e encerramento seguro.
Somam-se as edições/restaurações anteriores de ADOTANTE e ONG aprovadas. São relatos
do responsável sobre essas contas/respostas; não provam ausência global de dados
pessoais em texto livre nem substituem inspeção visual do frontend.

Revisão local liberou perfil READ/WRITE no preset
`scripts/local_validated_features.ps1`, sem deploy, novas chamadas ou publicação.
A configuração padrão do código continua segura, sem escrita por omissão. O
formulário agora remonta após leitura confirmada, bloqueia leitura concorrente
durante salvamento e descarta resposta de geração antiga, mesmo com token igual.
Um ACK válido agenda nova consulta; erro preserva campos. Logout limpa dados e
incrementa a geração. Conferência visual local continua necessária.

Os registros abaixo descrevem a publicação e as etapas anteriores; a pendência
da matriz de campos extras neles registrada foi resolvida pelo relato acima.

### Histórico da publicação do guard

Verificações desta execução: `scripts/run_offline_checks.ps1` terminou com código
zero fora do sandbox; **287 testes Python aprovados, zero falhas**, preservados os
272 anteriores. Sete OpenSpec estritos válidos, três compilações Reflex `--dry`
aprovadas e `git diff --check` sem erros. As fontes principal/publicada e a
candidata passaram no validador oficial XanoScript. As falhas da tentativa restrita
de testes do publicador foram permissões Windows em diretórios temporários; a
repetição autorizada passou. OpenSpec 34/44; tarefa 2.4 e validações funcionais
pendentes. Git main 5378618, alterações locais preservadas, sem commit/push/deploy
frontend e sem nova flag ativada.

Evidência **relatada pelo responsável**, não execução do agente: autenticação e
GET de ADOTANTE/ONG HTTP 200; identidade e validação local aprovadas; edição e
isolamento de campos aprovados nas duas contas; restauração confirmada nas duas;
encerramento seguro. O 400 anterior da ONG não reapareceu. Campos extras foram
intencionalmente não autorizados. `MATRIZ_PENDENTE_OU_REPROVADA` representa essa
pendência, sem demonstrar reprovação das edições/restaurações já relatadas. Não há
aprovação integral nem ativação da edição no Reflex.

Após autorização específica, foi publicado somente o guard de entrada bruta no
PATCH 4138794, 151970/v1/434180, com um PUT HTTP 200. Backup integral e hashes:
`backups/xano-definitions/20261127T134222Z-profile-strict/manifest.json`.
Definição anterior, candidata, rollback, publicação, inventários de APIs e schemas
de tabelas estão nessa pasta; backups anteriores preservados. Reversão por
`profile_PATCH.rollback.xs` exige autorização e conferência de concorrência,
restaura a definição anterior e não altera dados de contas. Não foi executada.

Conferência administrativa após publicação: fonte equivalente à candidata,
opcionais nullable/default null/required false preservados, autenticação user
897554 e identidade exclusivamente $auth.id, precondições, projeção de updates,
resposta e headers preservados. Outros 19 endpoints (20 em cinco grupos),
incluindo GET 4113519, e seis definições de tabelas permaneceram idênticos.
Nenhum teste funcional ou escrita em registros de usuários foi executado pelo
agente. A fonte local principal foi sincronizada com a candidata publicada; o
arquivo em staging representa agora a mesma proteção publicada, não outra API.

### Fundamentação e limites da proteção

`util.get_raw_input`, com `encoding = "none"` e `exclude_middleware = false`,
recupera o corpo bruto; o padrão seguido de `json_decode` está descrito no
[guia de integração Xano do fornecedor Mobupay](https://docs.mobupay.nc/docs/guides/no-code/xano),
cujo exemplo não depende dos campos declarados no input. Essa é fundamentação
técnica de uso, não teste funcional do Pet Finder. A candidata completa e a fonte
efetivamente publicada passaram no validador oficial XanoScript.

O texto JSON é decodificado uma vez; entrada já em objeto também é inspecionada.
JSON inválido, null, arrays e escalares falham antes do banco. A allowlist é
**somente das chaves raiz do corpo JSON**: name, phone, address, city, uf,
about_me, description, adoption_preferences. Chaves imutáveis/identitárias ficam
fora dela. Erros têm mensagens fixas sem incluir chave ou valor recebido.
O guard é anterior a db.get e ao único db.patch, cujo alvo continua $auth.id.
Não atribui raw_body ao banco. Preferências internas mantêm a projeção existente;
não foram adicionadas regras para chaves aninhadas ou parâmetros de URL.

Os clientes legítimos já enviam JSON com esse conjunto de campos, sem wrapper
data ou IDs. A correção dos opcionais e as validações por tipo de conta não
mudaram. Isso demonstra compatibilidade estática com o frontend; o comportamento
real do novo guard permanece para a validação direcionada abaixo. Em caso de
rejeição inesperada de payload legítimo, não relaxar a allowlist nem repetir
escritas: apresentar somente categoria/HTTP e consultar a definição.

### Próxima matriz: somente campos extras e tipos inválidos

```powershell
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --extra-fields --verify-definition
```

**Não foi executado pelo agente.** --verify-definition é obrigatório nesse modo.
Ele usa a configuração administrativa local existente somente para conferir a
definição; não solicita credenciais administrativas pelo chat. Solicita as
credenciais das contas sem eco, verifica
identidade de ambas as contas e mantém originais somente em memória. Não repete
as edições temporárias de about_me/description nem o teste completo --edit.
Cada PATCH exige digitar VALIDAR CASO em confirmação oculta; Enter pula
aquele caso e mantém a matriz pendente. A confirmação explica que, se a proteção
falhar, até o envio de valores originais pode causar uma escrita no registro.

São sete casos por conta, 14 no total (um controle e seis negativos):

| Caso | Corpo | Critério |
|---|---|---|
| CONTROLE_LEGITIMO | Somente campos legítimos com os valores originais | 200, ACK estrito e duas contas iguais aos snapshots |
| OWNER_ID | Campos legítimos originais mais owner_id=0 | 400/422, mensagem fixa do guard e definição verificada |
| CHAVE_DESCONHECIDA | Campos originais mais chave sintética extra | Mesma rejeição explícita |
| ARRAY | [] | Rejeição 400/422 por plataforma ou guard |
| NULO | null literal, não corpo vazio | Rejeição 400/422 |
| TEXTO | Escalar textual sintético | Rejeição 400/422 |
| NUMERO | Escalar numérico sintético | Rejeição 400/422 |

O controle é necessário para não aprovar um guard que rejeite todos os corpos.
Ele pode executar db.patch com valores originais e atualizar metadados nativos;
não é um teste sem escrita e exige a mesma confirmação específica. Não altera a
apresentação temporariamente e não repete a sequência já aprovada de edição e
restauração. Se o controle for rejeitado, a matriz para antes dos negativos.

Antes de cada PATCH, compara ambas as contas com seus snapshots; depois, lê as
duas novamente para identidade/dados/campos imutáveis e isolamento observado.
Emite CASO_APROVADO, CASO_REPROVADO_OU_INCONCLUSIVO ou CASO_NAO_AUTORIZADO com
conta, código fixo do caso e HTTP. O resumo conserva o resultado individual de
todos os 14 cenários, incluindo CASO_NAO_EXECUTADO após uma parada segura. Nunca
imprime payload, token ou dados pessoais.
Não tenta modificar e-mail, documentos, senha, role ou account_type.

200 não aprova rejeição explícita. Timeout/ACK inválido/divergência interrompem
imediatamente; não há retry ou restauração automática sobre diferença desconhecida.
A CLI mantém os originais e oferece apenas consulta autorizada ou encerramento
explícito com pendência. Não fechar se ENCERRAMENTO_NAO_SEGURO aparecer: preservar
o processo e compartilhar somente o resultado sanitizado para reconciliação.
Se faltou apenas a conferência administrativa de uma rejeição, CONSULTAR pode
repetir essa leitura e comparar ambas as contas; só resolve a pendência se a prova
da definição e os originais forem confirmados. Timeout sem rejeição observada
continua indeterminado. Um GET igual ao snapshot, sozinho, nunca resolve essa
pendência. Executar em janela sem alterações administrativas ou editores das
contas; não há garantia de isolamento atômico entre leituras e operações.

Nenhuma mudança conhecida de valor foi solicitada, portanto não há marcador temporário a
restaurar; sobrescrever divergência poderia apagar uma edição de terceiro.

Exigir MATRIZ_CAMPOS_EXTRAS_APROVADA e ENCERRAMENTO_SEGURO_DA_EXECUCAO_ATUAL para
considerar essa parte validada nas duas contas observadas. Isso não comprova
isolamento global, concorrência ou ausência universal de dados pessoais em texto.
O teste anterior --edit permanece disponível, mas não precisa ser repetido sem
uma falha nova que justifique isso. A edição continua desligada até a avaliação
conjunta das evidências e dos critérios locais da interface.

O procedimento único de leitura de catálogo/ONGs/dashboard/quiz foi consolidado
em [domain-functional-validation.md](domain-functional-validation.md). Ele também
está preparado e não foi executado nesta continuação.

## Publicação seletiva confirmada — 27/11/2026

Validação final: **272 testes Python aprovados, zero falhas**, preservados os 265
anteriores; sete OpenSpec válidos em modo estrito; três compilações Reflex `--dry`
aprovadas (flags de teste desligadas/ligadas/quiz somente leitura) e diff sem erros.
`scripts/run_offline_checks.ps1` terminou com código zero fora do sandbox após
quatro erros de permissão em diretórios temporários na tentativa restrita; não
eram reprovações de contrato. Testes isolados também passaram. Nenhum teste live
de edição foi executado. Fonte publicada e candidata strict passaram oficialmente
no validador XanoScript. OpenSpec 32/42; tarefa 2.4 continua pendente do teste
funcional e integração da edição. As flags de negócio não foram ativadas.

O responsável confirmou a reconciliação e o retorno do processo original ao
PowerShell após Enter, sem nova escrita: ONG rejeitada antes do db.patch, originais
observados; ADOTANTE com restauração confirmada. Não se declara restauração
executada da ONG. A condição humana da autorização foi cumprida.

Foi enviado **um único PUT administrativo**, HTTP 200, ao PATCH 4138794,
workspace 151970, branch v1, grupo 434180. Nenhum endpoint funcional de usuário
foi executado. Não foram alteradas tabelas, registros, outros endpoints ou flags.

Preflight: definição integral ainda idêntica ao backup da reconciliação; hashes
anteriores conferidos; nova candidata derivada da própria fonte remota mediante
substituição exata de três declarações. Validação oficial XanoScript antes do PUT.
Nova conferência de concorrência imediatamente antes da única tentativa; nenhum
retry de PUT é permitido pelo manifesto após update_attempted=true.

Schema nativo confirmado por leitura administrativa depois da publicação:

| Input | Tipo | Required | Nullable | Default |
|---|---|---|---|---|
| about_me | text | false | true | null |
| description | text | false | true | null |
| adoption_preferences | json | false | true | null |

O exportador omite `=null` no texto desses três inputs. A primeira conferência
automática interrompeu por diferença textual após receber 200. Nenhum novo PUT
foi enviado: leitura identificou a normalização e schema correto, comparação local
foi limitada às três declarações nullable e nova verificação somente GET passou.
Nada é normalizado genericamente em defaults, literais ou regras de negócio.
O diagnóstico --verify-definition agora usa a mesma comparação restrita e exige
nullable/default/required/tipo corretos antes de reconhecer rejeição pré-escrita.

Comparação integral do inventário de **20 endpoints em cinco grupos** confirmou
os outros 19 endpoints inalterados, incluindo GET /account/profile 4113519.
No recurso PATCH, somente input, xanoscript e updated_at mudaram. Autenticação
user 897554, autorização via $auth.id, precondições, projeção, cache, history,
resposta e regras de negócio foram preservados. Esquema dos cinco campos comuns
e filtros existentes também foram comparados e preservados.

Backup completo, inventários antes/depois, candidata, reversão e manifesto:
`backups/xano-definitions/20261127T130426Z-profile-optionals/`.
O manifesto registra hashes dos backups e arquivos de verificação, PUT 200,
published=true, nullable_defaults_verified=true e other_endpoints_unchanged=true.
Rollback disponível: profile_PATCH.rollback.xs, que restaura a definição anterior,
nunca valores de usuários. Exige autorização e rechecagem de concorrência antes
de qualquer aplicação; não foi executado. Backups anteriores preservados.

### Campos extras — preparada somente em staging

`staging/xano-profile-strict/account/profile_PATCH.xs` contém uma candidata completa
separada da fonte publicada. O validador oficial rejeitou o nome util.get_input
informado pela referência de utilitários e indicou **util.get_raw_input**, cuja
sintaxe foi então validada oficialmente. Essa correção de nome substitui as
referências históricas a util.get_input nas seções abaixo.

A candidata aceita entrada bruta como objeto ou texto JSON, decodifica texto com
falha fechada, exige objeto não-array e rejeita chaves raiz fora de name/phone/
address/city/uf/about_me/description/adoption_preferences. Guard antes do db.get
e db.patch, erro fixo sem incluir chave ou valor. Não usa owner_id e não altera
identidade derivada de $auth.id. Preferências internas continuam com a projeção
explícita existente; o novo guard trata somente chaves raiz.

Sintaxe válida não comprova como o runtime entrega os bytes nem preserva campos
desconhecidos. Antes de publicar, testar com entrada sintética: objeto válido,
JSON textual válido, owner_id/role/id/ngo_profile extras, array/null/escalar e JSON
malformado. Comprovar rejeição antes de banco, ausência de bypass e preservação
da edição/restauração. Formato inesperado bloqueia a candidata, sem relaxar a
allowlist. Requer autorização específica de publicação e de testes reais.
Nenhuma parte desse guard foi incluída no PUT executado. O 200 histórico de
owner_id=0 continua inconclusivo; a matriz de edição não foi convertida em aprovada.

### Validação funcional manual depois da publicação

Primeiro, executar somente login e GET das duas contas, com entrada oculta:

```powershell
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --read-only
```

Para testar edição/restauração, **somente com autorização específica para as
escritas nas duas contas de teste**, o comando preparado é:

```powershell
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --edit --verify-definition
```

Não foi executado pelo agente. ALTERAR E RESTAURAR autoriza a alteração mínima e
sua reversão local; TESTAR EXTRA é confirmação separada. O contrato de campos
extras ainda não mudou: sucesso do PATCH extra continua inconclusivo. Não esperar
MATRIZ_APROVADA enquanto esse critério permanecer pendente. Registrar somente
etapas, categorias, HTTP e estados; nunca respostas ou credenciais. Os 17 casos
omitido/null/vazio/incompatível da fixture permanecem pendentes de runtime
autorizado; não são executados automaticamente pela matriz básica.

Edição no Reflex continua desativada; publicação não é validação funcional.
Sem commit, push ou deploy. Estado Git main 5378618, alterações locais preservadas.

## Histórico da resolução: evidência de rejeição anterior à escrita

Verificação final desta continuação: `scripts/run_offline_checks.ps1` concluiu com
código zero, **265 testes Python aprovados, zero falhas** (258 anteriores e sete
novos), sete OpenSpec estritos válidos, três compilações Reflex `--dry` aprovadas
e diff sem erros. XanoScript completo da candidata passou no validador oficial.
OpenSpec 30/40 tarefas; edição funcional e publicação da correção continuam
pendentes da reconciliação humana. Git main 5378618, alterações anteriores
preservadas; sem commit/push/deploy, flags alteradas ou escrita em usuários.
Manifesto de hashes das definições/candidata e evidência técnica sanitizada em
`backups/local-validation/20261127T123717Z-profile-nullable-preflight/manifest.json`.
O manifesto registra o estado do preflight, não uma publicação.

Nova inspeção administrativa filtrada encontrou um registro HTTP 400 do PATCH
4138794 em v1. O output foi decodificado em memória e a mensagem comparada com
os próprios literais da definição publicada: corresponde exatamente ao sexto
`error` (índice zero 5), **Campos incompatíveis com a conta.** Código técnico
ERROR_CODE_INPUT_ERROR. Essa precondição é exclusiva da ONG e está antes do único
db.patch. Isso comprova que a requisição rejeitada nesse registro não chegou à
escrita; nenhuma inferência foi feita a partir de um HTTP 400 genérico. As buscas
anteriores não localizaram a mensagem porque a representação consultada não era
comparada da mesma forma com os literais publicados. Corpos e dados pessoais não
foram exibidos nem persistidos.

Ponto responsável: `$input.about_me == null && $input.adoption_preferences == null`.
O cliente ONG omite ambos, mas as declarações publicadas são opcionais não
anuláveis com default vazio. Causa identificada: falha nessa precondição com os
inputs resultantes; não foi determinado qual dos dois operandos efetivos falhou,
nem se toda string vazia se compara ou não a null no runtime. A descrição da ONG
é validada depois dessa condição, portanto não é a causa desse registro 400.

### Reconciliação concreta do processo antigo, sem PATCH

O responsável deve confirmar localmente, sem compartilhar valores:

1. Foi HTTP 400 na etapa ATUALIZACAO da ONG, não um timeout nem falha no PATCH de
   restauração; a requisição corresponde à ocorrência técnica identificada.
2. A recuperação posterior mostrou GET HTTP 200 com
   CAUSA=RESTAURACAO_NAO_OBSERVADA. No código antigo essa causa só é levantada
   quando `current == original`; portanto a própria comparação já foi feita no
   processo que possui os originais. Não basta HTTP 200 sem essa causa.
3. ADOTANTE teve RESTAURACAO_CONFIRMADA e não há outra operação de escrita pendente.
4. Se todos conferem, **pressionar somente Enter** no prompt oculto antigo. Não
   digitar TENTAR RESTAURAR ou CONSULTAR. Resposta vazia levanta pendência e retorna
   pelo handler, sem nova chamada HTTP ou PATCH. Informar apenas se retornou ao
   prompt do PowerShell. A mensagem pendente antiga não é reescrita retroativamente:
   a reconciliação usa a evidência administrativa mais a comparação já observada.
5. Se qualquer condição falhar, preservar a espera e esclarecer apenas a etapa,
   categoria e HTTP sanitizados. Não reiniciar, extrair memória ou inventar dados.

A conclusão correta, depois da confirmação humana, é **rejeição pré-escrita com
originais observados; restauração ONG não necessária**, e não restauração executada.
Nenhuma interação com o processo foi feita pelo agente. A publicação está
condicionada ao retorno do responsável confirmando essa reconciliação, não apenas
à existência de uma proposta ou à passagem dos testes.

### Preparação local e semântica dos opcionais

O arquivo `xano/api/authentication/account/profile_PATCH.xs` recebeu exclusivamente
as três declarações nullable/opcionais/default null apresentadas abaixo. Fonte
completa validada oficialmente pelo Xano Developer MCP, sem erros. GET, stack,
autenticação, proprietário, máscaras, updates e resposta não foram alterados.
Backup integral das definições atuais PATCH e GET em
`backups/local-validation/20261127T123717Z-profile-nullable-preflight/`.
Não foram criados recursos ou modificados registros remotos. Backup não é
autorização para publicar antes da reconciliação.

A referência oficial de tipos distingue `?` no tipo (aceita null) de `?` no nome
(pode omitir); `=null` torna explícito o default da omissão. Isso não desativa as
precondições específicas de conta. Campos comuns continuam obrigatórios.
ADOTANTE continua exigindo about_me textual e preferências em objeto; ONG exige
description textual não vazia. Valores explícitos null nos campos ativos continuam
incompatíveis com essas regras. Opcionais do tipo oposto podem ser omitidos ou
null; conteúdo não vazio incompatível deve ser rejeitado. String vazia não deve
ser tratada como null por analogia com Python; coerção efetiva, filtros trim em
nullable e comparações frouxas `==` precisam de validação runtime autorizada.

A matriz sintética em `backups/local-validation/profile-optionals-cases.json`
prepara 17 casos válidos/omitidos/nulos/vazios/incompatíveis para ambas as contas.
Não é resultado de execução Xano. Os testes adicionais verificam também o diff
restrito a três declarações, edição/restauração das duas contas, identidade/campos
imutáveis não enviados e retenção em memória sem repetição automática de HTTP.

### Campos desconhecidos: capacidade existente e limite da autorização

A documentação XanoScript de utilitários oferece `util.get_input` (entrada bruta)
e `util.get_all_input` (entrada processada). Há uma via documentada para inspecionar
entrada na stack e preparar validação de chaves antes da operação de banco. Isso
não comprova um switch nativo reject-unknown antes do parsing dos inputs, nem o
formato/exposição das chaves desconhecidas no runtime atual. Não afirmar que a
plataforma é incapaz de rejeitá-las. Uma proposta de inspeção/rejeição precisa de
teste sintético controlado de runtime e autorização separada: altera a stack e
está fora das três declarações autorizadas.

Contrato de segurança atual demonstrável na definição: projeção explícita de
updates; nenhuma atribuição de id/email/documentos/role/account_type; proprietário
exclusivamente $auth.id. HTTP 200 do campo extra permanece inconclusivo e não foi
convertido em aprovação. Proposta alternativa, dependente de decisão explícita:
documentar descarte de chaves desconhecidas, testar preservação de identidade e
imutáveis e manter allowlist na projeção. Não afrouxar o teste para aprovar a matriz
antes de alinhar e comprovar esse contrato. Nenhuma dessas mudanças foi publicada.

### Nova CLI: evitar perda silenciosa dos originais

Se termina com recuperação pendente, a CLI nova não limpa silenciosamente os
snapshots: mantém o processo e oferece CONSULTAR (somente GET, por confirmação)
ou ENCERRAR COM PENDENCIA (abandono explicitamente indicado, perde os originais).
Entrada desconhecida não emite HTTP. EOF/interrupção durante essa retenção mantém
a memória em espera, sem retries de rede; encerramento forçado do sistema ainda
pode perder os dados. Não há persistência em disco de originais/tokens.
ENCERRAMENTO_SEGURO_DA_EXECUCAO_ATUAL só aparece sem restauração pendente; não
reconcilia outro processo. As funções de biblioteca/testes mantêm retorno normal;
a retenção é habilitada na CLI. A nova lógica não pode ser usada no processo antigo.

Modo opt-in `--verify-definition`: se o PATCH da edição recebe 400/422, código
ERROR_CODE_INPUT_ERROR e uma das mensagens fixas conhecidas, permite uma leitura
administrativa da definição atual 4138794. Só considera rejeição pré-escrita
comprovada quando ID/verbo e fonte completa equivalem à candidata esperada, a
mensagem é única e está antes do único db.patch. Usa o cliente administrativo
existente, sem tokens de contas ou dados user nessa consulta. Se a configuração
administrativa estiver ausente, a consulta falhar ou a definição divergir,
permanece conservadoramente pendente. Não basta o status ou uma assinatura.
Depois da prova, exige as leituras originais iguais; não envia restauração e
registra ESCRITA_REJEITADA/RESTAURACAO_NAO_NECESSARIA. Divergência de dados mesmo
após a prova bloqueia sobrescrita. Isso não reabilita uma edição rejeitada nem
elimina a necessidade de janela sem mudanças administrativas concorrentes.
Timeout sem essa evidência continua indeterminado. O modo não é usado para
reclassificar a execução antiga: essa usa a evidência histórica já inspecionada.

### Comandos e ordem obrigatória

Primeiro executar apenas a saída manual condicional acima e enviar a confirmação
sanitizada. A publicação do PATCH aguarda essa confirmação, nova conferência de
concorrência, validação oficial e leitura de verificação, preservando o GET.
Depois de publicada e conferida, executar o diagnóstico sem PATCH:

```powershell
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --read-only
```

Não há autorização nova para escrever em usuários nesta etapa. O comando posterior
abaixo é **somente referência, não executar agora**; exige autorização específica
da matriz de edição/restauração e do contrato de campos extras:

```powershell
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --edit --verify-definition
```

Cada edição exige ALTERAR E RESTAURAR; o teste extra exige TESTAR EXTRA. Conferir
persistência e restauração nas duas contas, identidade, campos imutáveis e os casos
da matriz sintética em execução controlada autorizada. A matriz atual não executa
automaticamente os 17 casos. Publicação, sintaxe e testes offline não equivalem a
aprovação funcional. A flag de edição continua desligada.

## Histórico anterior à confirmação da precondição

As orientações desta seção registram o estado anterior à prova administrativa
acima. A saída manual condicional da seção inicial substitui a recomendação
histórica de simplesmente manter a espera; sem suas condições, preservar a espera.

Relato do responsável: login/GET de ambas as contas e validações locais passaram;
edição/restauração ADOTANTE passaram; owner_id=0 retornou 200 inconclusivo; PATCH
ONG retornou 400 e recuperação permanece pendente. Isso substitui a ausência de
resultado relatada nas seções históricas abaixo. Não equivale à matriz aprovada.

**Não fechar/reiniciar o terminal, enviar Ctrl+C/EOF, responder com uma opção
desconhecida, executar novamente o script ou extrair memória.** Não digitar
TENTAR RESTAURAR agora: o código carregado pode emitir PATCH ao observar a própria
alteração. Manter a entrada oculta aguardando preserva os originais no processo.
Alterar o arquivo em disco não atualiza funções já carregadas naquele processo.
Não usar CONSULTAR no processo antigo: ele não reconhece essa resposta e sairia.
Evitar suspensão/reinício da máquina e edições concorrentes da conta durante o
atendimento. Nenhum comando de controle de processo foi executado pelo agente.

Não existe saída que simultaneamente encerre esse processo, retenha originais
somente na memória dele e garanta recuperação sem nova operação. Sob as restrições
atuais, preservar a espera é a medida segura. A resolução requer evidência técnica
da rejeição anterior à escrita ou autorização específica para reconciliação pelo
próprio processo, usando os originais já retidos. Não se recomenda confirmar uma
restauração enquanto a causa não estiver esclarecida. Uma leitura nova em outro
processo não tem o snapshot e não comprova restauração. Não inventar originais.

### Auditoria administrativa somente leitura desta execução

Workspace 151970, branch v1, grupo 434180, PATCH 4138794: GET administrativo 200;
fonte publicada equivalente à local pela comparação normalizada existente.
Snapshot sem credenciais em
`backups/local-validation/profile_PATCH.readonly-current.xs`.
Schema declarado: cinco campos comuns obrigatórios; about_me/description text
opcionais, adoption_preferences JSON opcional; os três têm nullable=false e
default="". Não foram lidos registros user. Nenhum endpoint funcional foi chamado.

Foram consultadas no máximo dez entradas por requisição, filtradas por endpoint:
request_history retornou quatro entradas sem assinatura fixa identificável,
inclusive com output solicitado; error_history filtrado retornou zero.
Nenhuma resposta bruta, token, entrada pessoal ou trecho documental foi exibido
ou persistido. A definição usa history=0. Histórico ausente/incompleto não prova
ausência de erro ou escrita. Não há evidência correlacionada da precondição falha.

### Payload e hipótese do HTTP 400

Ambos os clientes enviam name/phone/address/city/uf na raiz; ADOTANTE acrescenta
about_me/adoption_preferences, ONG apenas description. Não se envia ngo_profile,
cnpj ou owner_id na edição normal. O servidor deriva o proprietário de $auth.id e
monta explicitamente $updates, preservando o objeto de perfil existente.
Descrição ONG é texto não vazio, trim, até 2000; apresentação ADOTANTE até 1000.
Localmente, valores nulos, espaços alteráveis, telefone fora de 10/11 dígitos ASCII,
UF inválida e descrição ONG vazia bloqueiam a reversibilidade antes de escrever.
PATCH exige o conjunto comum completo, apesar do verbo PATCH.

Inconsistência comprovada da configuração: inputs opcionais não anuláveis com
default vazio, mas a ONG exige `$input.about_me == null &&
$input.adoption_preferences == null`; ADOTANTE exige `$input.description == null`.
A relação dessa inconsistência com o 400 concreto continua hipótese: a coerção e
comparação efetiva do runtime não foram exercitadas, e ADOTANTE passou segundo o
relato. Não afirmar que vazio difere de null no runtime por analogia com Python.
Outras hipóteses: formato JSON legado de ngo_profile incompatível com is_object/
is_array (GET projetado não demonstra o tipo bruto persistido), divergência
concorrente ou normalização/validação específica. A pré-validação local aprovada
reduz a hipótese de descrição vazia/longa; não identifica a stack executada.
Todas as precondições estão antes do único db.patch; não há escrita anterior na
fonte inspecionada. Uma falha comprovadamente nessas precondições impediria a
escrita, mas apenas HTTP 400 não fornece essa comprovação.

### Proposta remota condicional, NÃO aplicada

Se confirmada a falha por defaults/nulabilidade, modificar exclusivamente as três
declarações do PATCH 4138794, mantendo precondições e projeção de atualização:

```xs
text? about_me?=null filters=trim
text? description?=null filters=trim
json? adoption_preferences?=null
```

O trecho em query sintética foi validado sintaticamente pelo validador XanoScript;
não é prova de funcionamento. A primeira tentativa de validação em linha única
falhou por formato; a versão multilinha acima passou. Nenhuma candidata foi
publicada ou substituiu o arquivo usado pelo publicador. Requer autorização,
backup/concorrência/revisão de schema nativo, validação da definição completa e
teste controlado posterior. Se a causa for JSON legado, não migrar conta nem
relaxar o guard para publicar essa hipótese. GET/user/outros endpoints intocados.

### Campo extra e recuperação

owner_id não existe no input, na stack nem no objeto $updates; o alvo de db.patch
é $auth.id. A fonte comprova ausência de vínculo desse campo à identidade, mas
não comprova o tratamento genérico de parâmetros desconhecidos do Xano. 200 com
perfil inalterado é compatível com descarte/ignorância; não prova vulnerabilidade
nem segurança global. O teste exige rejeição HTTP explícita que a implementação
atual não declara. Mantido inconclusivo, sem afrouxar critérios ou ativar flags.
Rejeitar chaves do corpo bruto seria uma mudança de contrato separada, dependente
de autorização e suporte nativo comprovado, não incluída na proposta de defaults.

O loop anterior mantém uncertain=True quando update_account_profile levanta erro,
inclusive HTTP 400. Se GET == original, RESTAURACAO_NAO_OBSERVADA é levantado em
toda repetição; HTTP 200 só informa sucesso da leitura. TENTAR RESTAURAR não altera
uncertain. Esse é o motivo comprovado do ciclo; não demonstra alteração da ONG.

Correção local: assinaturas estritamente fixas de erros 400/422 em memória;
REJEICAO_HTTP_OBSERVADA, DADOS_OBSERVADOS_IGUAIS_AOS_ORIGINAIS e
REJEICAO_PRE_ESCRITA_NAO_COMPROVADA separam as evidências. Nunca deduzir rejeição
prévia à escrita somente de código/message. Timeout conserva pendência; alteração
própria exata observada confirma escrita; terceiros bloqueiam sobrescrita;
restauração enviada e relida igual ao snapshot confirma o pós-estado observado.
Novo CONSULTAR restringe a tentativa seguinte a GET, inclusive com mudança visível.
TENTAR RESTAURAR continua permitindo PATCH dos originais após guard de conflito.
Se uma operação teve conclusão conhecida e os originais são conferidos sem enviar
restauração, o novo diagnóstico informa ORIGINAIS_CONFIRMADOS_SEM_RESTAURACAO e
RESTAURACAO_NAO_NECESSARIA, sem alegar um PATCH de restauração inexistente.
Nenhuma dessas mudanças é aplicada ao processo já aberto. Novos testes são todos
sintéticos, sem repetição real da edição. Edição permanece bloqueada.

Verificação da prioridade atual: `scripts/run_offline_checks.ps1` terminou com
código zero: 258 testes Python aprovados (252 anteriores preservados, seis novos),
zero falhas, sete OpenSpec estritos válidos, três compilações Reflex `--dry`
aprovadas e `git diff --check` aprovado. Não foi feita execução funcional real.
Somente leitura administrativa autorizada, sem publicação/escrita de registros,
alteração de flags, controle do processo aberto, commit/push/deploy. OpenSpec:
29/39 tarefas; edição funcional de perfil continua pendente. Branch main 5378618.

Verificação local da correção anterior: `scripts/run_offline_checks.ps1` concluído com
código zero; 252 testes Python aprovados (224 existentes e 28 novos), zero
reprovações, sete mudanças OpenSpec válidas em modo estrito, três compilações
Reflex `--dry` aprovadas (flags desligadas, ligadas e quiz somente leitura), e
`git diff --check` aprovado. Os testes novos usam exclusivamente respostas e
credenciais sintéticas em memória, incluindo timeout após PATCH e falha de
restauração. Nenhuma chamada real à API foi executada nesta correção. Os avisos
de conversão LF/CRLF do Git não foram falhas de validação. Branch `main`, commit
`5378618`, com alterações locais anteriores preservadas; sem commit/push/deploy.

## Resultado recebido e estado anterior

O responsável recebeu apenas `INTERROMPIDO; detalhes suprimidos...` depois de
informar credenciais. **A causa exata e o estado de escrita dessa execução anterior
são indeterminados.** O arquivo anterior não persistia etapas, status, originais
ou respostas; o repositório não contém evidência dessa execução que prove PATCH
ou restauração. Backups de definições não são backups dos valores das contas.
Não houve nova chamada Xano, leitura de registros remotos ou tentativa de restaurar
essa execução. Não inventar o original nem remover um marcador de apresentação
por suposição.

Pelo fluxo antigo, se a solicitação das credenciais ONG ocorreu, login/GET do
adotante já haviam retornado. Isso é uma dedução condicional do código, não uma
aprovação da matriz. PATCH só era chamado após confirmação explícita. O relato
não contém registro dessas confirmações; não concluir que nada mudou.

## Por que a mensagem podia aparecer

O único handler final capturava toda Exception e KeyboardInterrupt levantada por
asyncio.run(main()), descartando tipo, etapa e HTTP. Erros em imports/sintaxe antes
desse bloco não produziam essa mensagem: falhariam antes do handler.

| Ponto antigo | Possíveis causas da interrupção |
|---|---|
| Credenciais e configuração | GetPassWarning sem terminal seguro, EOF/interrupt, variável ausente, URL inválida ou grupo/branch errado; URL era verificada só depois dos prompts |
| POST auth/login, nas duas contas | Rejeição HTTP, rate limit, falha de serviço, DNS/TLS/proxy/timeout, JSON inválido, token/user_id ausente ou incompatível |
| GET account/profile, nas duas contas | HTTP rejeitado/expiração, corpo inválido, allowlist/máscaras/padrões/telefone, ID/tipo/e-mail divergente |
| Comparação das contas | Mesmo user_id nas duas sessões |
| Validação local | Campos comuns vazios/não reversíveis, listas com normalização ou duplicação, estrutura inesperada de preferências ou apresentação |
| Antes de PATCH | Mudança concorrente após o snapshot; falha na nova leitura ou confirmação |
| PATCH e conferência | Falha de conexão/status/ACK, timeout depois de commit, GET divergente ou indisponível |
| Restauração | Divergência concorrente, GET/PATCH falhando, legado que não pode ser restaurado, conferência divergente, recusa/EOF/interrupt ao repetir |
| Campo extra | Timeout/erro no PATCH direto ou GET divergente; essa parte estava fora do finally principal de restauração |
| Isolamento/finalização | Outro perfil diferente do snapshot, nova falha de leitura ou erro interno; erro após cancelamento também podia ocorrer nas leituras finais |

O cliente compartilhado transforma falhas em exceções seguras, mas antes o script
não observava o status HTTP. A nova versão reutiliza esse cliente com hook de
resposta que guarda apenas o número HTTP em memória, sem alterar os serviços da app.
As validações de perfil/identidade continuam estritas e reutilizadas.

## Correções e modo a executar agora

O padrão agora é somente leitura, também selecionável com `--read-only`. Executa
apenas POST auth/login, GET account/profile de cada conta e pré-validação local de
reversibilidade. Não oferece confirmação de escrita, não envia PATCH e o transporte
também bloqueia PATCH nesse modo. Login pode gerar a auditoria nativa já existente.
O agente não executou esse diagnóstico com contas reais.

```powershell
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --read-only
```

A configuração é validada antes dos prompts. Apenas as canonicals conhecidas de
Authentication são aceitas; o caminho conhecido sem sufixo é direcionado a v1
explicitamente, sem modificar o ambiente/backend. Na sessão das ferramentas,
o valor existente era Authentication sem sufixo; isso **não comprova** a configuração
nem a causa no terminal da execução anterior. Não se carrega .env automaticamente.

O modo de edição foi preservado atrás de `--edit` e confirmações locais, mas **não
deve ser executado nesta etapa**. Não houve repetição automática do teste de edição.
Importar/runpy sem __main__ continua sem HTTP ou entrada interativa.

Cada linha informa categoria/evento, etapa, tipo de conta, operação EDICAO/CAMPO_EXTRA,
HTTP disponível ou NA, causa de allowlist, caminho seguro e estados. Não se imprime
str de exceção HTTP, URL recebida, corpo, credencial, documento ou hash pessoal.
Falha interna desconhecida permanece ERRO_INTERNO, sem traceback bruto na CLI.

Categorias: ERRO_CONFIGURACAO, ERRO_CONEXAO, ERRO_AUTENTICACAO_ADOTANTE,
ERRO_AUTENTICACAO_ONG, ERRO_CONTRATO_JSON, ERRO_LEITURA_PERFIL,
ERRO_VALIDACAO_LOCAL, ERRO_ATUALIZACAO, ERRO_RESTAURACAO e ERRO_INTERNO.

Estados: ESCRITA_NAO_INICIADA, ESCRITA_INICIADA, ESCRITA_CONFIRMADA,
ESCRITA_RESULTADO_INDETERMINADO; RESTAURACAO_NAO_NECESSARIA,
RESTAURACAO_PENDENTE, RESTAURACAO_CONFIRMADA e RESTAURACAO_FALHOU.
Rejeição esperada de campo extra usa também ESCRITA_REJEITADA. Os estados são por
conta/operação e referem-se **somente à nova execução**, nunca à anterior.

Após timeout, GET ainda igual ao original não prova que não haverá commit tardio:
continua indeterminado e pendente, sem repetir a edição ou sobrescrever o registro.
Se o efeito exato da própria alteração for observado, só então é elegível restaurar
os originais em memória. Divergência de terceiro bloqueia sobrescrita. Falhas de
restauração mantêm pendência; nova consulta/tentativa exige TENTAR RESTAURAR local.
O endpoint não tem compare-and-swap: usar janela sem outros editores; não prometer
isolamento atômico entre a leitura de conferência e a escrita.

Pré-validação também passou a recusar descrição ONG vazia: GET permite esse legado,
mas PATCH exige descrição não vazia, tornando impossível restaurá-la pelo contrato.
Uma fixture offline foi corrigida para descrição sintética reversível; todos os
224 casos anteriores foram mantidos, sem remover métodos/asserts. Há uma regressão
nova que exige bloqueio do legado vazio, sem alteração da conta ou do backend.

## Verificação e limites

Ambiente inspecionado: Python 3.14.7, httpx 0.28.1, Reflex 0.9.12. Compatibilidade de
hooks async, getpass, exceções e entrada CLI foi exercitada offline. Isso não prova
conectividade/TLS ou validade das credenciais reais no terminal do responsável.

A fonte anterior sem dados de contas foi preservada em
`backups/local-validation/profile-edit-before-diagnostics.py`, para referência;
não executar esse backup. Novos testes em `tests/test_profile_manual_diagnostics.py`
usam somente MockTransport/fixtures, incluindo erro em cada etapa, timeout após
PATCH aplicado, corpo/ACK inválido, falha de restauração e timeout no campo extra.
Nenhum dado real foi usado nem foram alterados endpoints, flags ou dependências.

Compartilhar somente as linhas sanitizadas de erro e RESUMO. Não compartilhar
credenciais, respostas completas ou valores atuais. Este modo não aprova PATCH
nem determina se a execução anterior editou/restaurou registros.

## Histórico dos critérios anteriores (edição continua desativada)

Foi recebida uma interrupção genérica, sem etapa/status. Não inferir aprovação
a partir dessa saída, dos testes offline ou da publicação.

| Critério desta execução manual | Evidência atual |
|---|---|
| Login e identidade das duas contas | Saída genérica não comprova a matriz; GET anterior 23/23 é histórico |
| Originais preservados e alteração permitida | Não comprovado nesta continuação |
| Persistência e campos imutáveis | Não comprovado nesta continuação |
| Isolamento entre contas | Não comprovado para PATCH; matriz GET anterior tem escopo limitado |
| Restauração de ADOTANTE e ONG | Exigir RESTAURACAO_CONFIRMADA para ambas |
| Rejeição de campo extra | Exigir CAMPO_EXTRA_REJEITADO para ambas |
| Saída sem informações sensíveis | Mensagem recebida não expõe valores; revisão e testes sanitizados não comprovam o estado dos registros |

Solicitado ao responsável somente o relatório sanitizado, sem credenciais ou
respostas. Nenhum endpoint será alterado com base em uma falha presumida. Se houver
reprovação, identificar fase/categoria e comparar a definição antes de qualquer
proposta de correção. A edição permanece desativada.

## Fluxo anterior de edição — referência, não executar agora

Executar somente no seu terminal, sem transcrição/log HTTP:

```powershell
$env:XANO_API_BASE_URL='https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py --edit
```

Importar com `runpy.run_path()` não autentica, não chama HTTP nem solicita entrada.
O bloco `__main__` é a única entrada de execução. Credenciais e confirmações são
ocultas; se o terminal não suporta entrada sem eco, o script interrompe. Confirma
as duas identidades pelo user_id do login, tipo e e-mail do perfil, sem exibir IDs
ou valores. Somente about_me (ADOTANTE) ou description (ONG) é alterado. Valores
originais ficam em memória. Cada conta exige ALTERAR E RESTAURAR antes da escrita;
o teste de owner_id sintético exige TESTAR EXTRA. Nenhum campo de identidade é
enviado como ataque. Teste extra que retorna sucesso é reprovação/inconclusivo,
mesmo que o Xano tenha apenas ignorado esse campo. Não ativar edição nesse caso.

Espaçamento de três segundos entre requisições; evitar outros clientes durante
o teste no Free. A restauração é conferida por GET; divergência concorrente bloqueia
sobrescrita. Se houver interrupção sem RESTAURACAO_CONFIRMADA, a restauração não
está comprovada e exige atendimento local. Não fechar o terminal durante o teste.
Nenhuma execução funcional foi realizada pelo agente. A aprovação ainda é pendente.

O PATCH `/account/profile` 4138794 está publicado no workspace 151970, v1,
grupo Authentication 434180. Publicação não comprova a execução funcional.
Não executar este procedimento sem autorização específica para alterar e
restaurar campos nas duas contas de teste existentes.

1. Autorizar previamente contas, campos não identitários e valores sintéticos
   permitidos, incluindo sua restauração. Não testar documentos ou identidade
   real como payload de ataque. Não criar contas.
2. Executar localmente, com credenciais digitadas em entrada oculta, sem logs
   HTTP, gravação de tokens/respostas ou captura de tela de informações privadas.
3. Confirmar GET próprio em cada sessão e preservar os valores editáveis somente
   em memória. O PATCH recebe a representação editável completa: não omitir
   campos esperando atualização parcial. Não executar manutenção concorrente.
4. Alterar um campo de apresentação autorizado. Confirmar resposta mínima,
   reler GET e comparar em memória: apenas campos autorizados mudaram; documentos,
   identidade, tipo e consentimentos permaneceram iguais. Registrar apenas PASS/FAIL.
5. Repetir para ADOTANTE e ONG; garantir isolamento entre sessões e no logout.
6. Testar token ausente/inválido, campos proibidos sintéticos, limites e tipos
   inválidos somente dentro da autorização. Confirmar GET sem alterações após
   rejeições. Não registrar valores ou respostas de erro do servidor.
7. Restaurar os campos aprovados e confirmar a restauração. Se houver timeout,
   consultar antes de repetir: não presumir que a escrita falhou.
8. Só após aprovação dessa matriz habilitar
   `PETFINDER_PROFILE_WRITE_ENABLED=1` e validar formulário, preservação após erro,
   carregamento, atualização visual e expiração no navegador.

A leitura está habilitada por padrão (`PETFINDER_PROFILE_READ_ENABLED=1`).
O kill switch explícito `=0` preserva o comportamento anterior. A escrita permanece
desabilitada por padrão. Não há teste de escrita real executado pelo agente.

Backup da publicação: `backups/xano-definitions/20261126T142933Z-batch-a-profile`.
`manifest.json` confirma publicação, autenticação, cache desabilitado, ausência
de draft, GET/outros endpoints e schema preservados. O exportador removeu somente
parênteses redundantes na condição de UF; comparação normalizada é restrita a essa
expressão. A candidata de reversão nega acesso ao novo PATCH sem tocar registros.
Aplicá-la exige autorização: rollback de definição não restaura dados já editados.
