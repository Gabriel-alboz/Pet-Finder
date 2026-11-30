## Estado vigente — liberação local de 27/11/2026

Relatos do responsável registrados: perfil com edições/restaurações ADOTANTE/ONG
aprovadas e matriz final de campos extras **14/14**, encerramento seguro. B/C:
**22 chamadas, zero reprovações, 13 pendências**, sem comprovação de detalhes,
filtros, próxima página, registros privados, segunda conta do mesmo tipo ou quiz salvo.
Não houve repetição de testes reais pelo agente.

Preset opt-in `scripts/local_validated_features.ps1`: perfil READ/WRITE, catálogo,
diretório, dashboard, quiz READ e consultas próprias de pets/institucional em 1;
descoberta avançada e escritores B/C/D/E em 0. A ativação vale somente no processo
local, não altera defaults de deploy. Detalhes/filtros/paginação ficam bloqueados
inclusive em eventos diretos. Não usar listas vazias como aceite integral.

Correções locais: formulário de perfil remonta após GET, não disputa leitura com
PATCH, ignora resposta de geração anterior e agenda GET após ACK; editor de pet
preserva intenção e bloqueia reenvio após resultado ambíguo, com conferência
explícita de registro próprio. ACK inicial exige revisão zero. Dashboard é
atualizado após gravação confirmada quando o escritor for futuramente liberado.
Teste manual do primeiro quiz preparado com um PUT no máximo, confirmação
explícita de retenção, nenhuma exclusão ou repetição automática; não executado.

Verificação executada: **304 testes Python aprovados, zero falhas**, preservados
os 287 anteriores; sete OpenSpec estritos; quatro compilações Reflex (flags 0,
flags 1, quiz somente leitura e preset local); diff sem erros. Dezessete novos
testes; fixture existente de filtros adaptada à flag avançada, asserts preservados.
Nenhum XanoScript alterado nesta execução; não houve nova validação oficial
remota de fontes inalteradas. Compilação não substitui inspeção visual no navegador.

Publicações/escritas remotas: nenhuma. Backups/hashes existentes preservados.
Git main 5378618 com alterações locais e arquivos não rastreados preexistentes;
sem commit/push/deploy. Projeto ainda não finalizado: B-TESTE, PUT institucional,
primeiro quiz, D/E, upload remoto, sessão durável e recuperação real pendentes de
autorizações/provas específicas. Planos em backend-batches-finalization.md,
concurrency-manual-plan.md e quiz-write-validation.md.

OpenSpec `complete-pet-finder`: **39/48 tarefas concluídas**, nove pendentes;
inclui conclusão da tarefa 2.4 por publicação anterior, relatos funcionais finais
e integração local revisada, sem afirmar inspeção visual realizada.

Arquivos de implementação alterados nesta execução: `Pet_Finder/auth.py`,
`features.py`, `profile_view.py`, `home.py`, `catalog.py`, `organizations.py`,
`dashboard.py`, `pet_management.py`, `services/pets.py` e `.env.example`.
Criados: `scripts/local_validated_features.ps1`,
`scripts/validate_quiz_create_manual.py`, `tests/test_validated_rollout.py`,
`tests/test_quiz_create_manual.py`. Atualizados o runner offline, a configuração
do teste existente `test_finalization_regressions.py`, README, este progresso,
status, plano, roadmap, procedimentos de perfil/leitura/quiz, lotes e OpenSpec.
Outras alterações exibidas no Git antecedem esta execução e foram preservadas.

### Histórico anterior à validação final

Relato do responsável: edição, isolamento de campos e restauração ADOTANTE/ONG
aprovados, encerramento seguro; campos extras não autorizados e matriz global
pendente. Proteção de chaves raiz brutas publicada seletivamente no PATCH 4138794,
151970/v1, sem mudar as demais APIs ou schemas. O teste do novo guard no runtime
continua pendente; edição não ativada. Matriz direcionada --extra-fields preparada
com controle legítimo e seis negativos por conta, confirmação por PATCH e
originais em memória. Matriz B/C existente consolidada em procedimento PowerShell.

287 testes Python aprovados, zero falhas; 272 anteriores preservados. Evidências,
backup e próximos comandos em [profile-edit-validation.md](profile-edit-validation.md)
e [domain-functional-validation.md](domain-functional-validation.md). Sem escrita
funcional em usuários pelo agente, novas flags, commit, push ou deploy frontend.
Os registros abaixo são históricos e não substituem esta atualização.

> Desbloqueio local: 224 testes Python aprovados, zero reprovações; sete OpenSpec, 70 XanoScripts sintaticamente válidos, três compilações Reflex e diff aprovados. Saída de headers protegida em hidratação/eventos; quiz somente leitura separado da gravação, ainda desligado. Resultados manuais não recebidos; nenhuma nova flag de negócio ou alteração remota. OpenSpec: 27/37 tarefas. Projeto não finalizado. Estado e autorizações consolidadas: functional-validation-followup-20261126.md. Registros anteriores mantêm contexto histórico.

# Relatório de progresso — 26/11/2026

## Registro da entrega anterior (historico; estado vigente acima)

## 1. Resumo executivo

Projeto **não finalizado**. Houve implementação local efetiva de segurança de cadastro,
perfil protegido sob ativação, quiz por etapas sob ativação, compatibilidade e políticas
de adoção/comunicação; candidatas Xano foram escritas e validadas. Não houve publicação
ou escrita de registros nesta execução. A operação completa depende de aprovações
remotas, teste manual e solução de concorrência antes de liberar adoções.

## 2. Estado inicial e auditoria

Base main, commit 5378618. Alterações locais anteriores de perfil/heurística/documentação
e backups preservadas. Auditoria iniciou em 16/11 com leituras administrativas e teve
comparações complementares até esta entrega. Remoto: user 897554, event_log 897555;
grupos Authentication 434180 e Event Logs 434181, nove endpoints no total. GET perfil
4113519 coincide com o backup corrigido. User/login/me/signup coincidem após normalizar
metadados, formatação e expressões multilinha, com UTF-8 explícito.

Comparações intermediárias com decodificação padrão Windows produziram diferenças de
acentuação que não eram drift do contrato. O arquivo autoritativo dessa conferência é
`backups/xano-definitions/20261116-readonly-audit/utf8-contract-comparison.json`;
os resultados intermediários não devem ser usados para propor mudanças remotas.
Nenhum registro, credencial de usuário ou variável de ambiente do Xano foi consultado.

## 3. Funcionalidades implementadas localmente

- Senhas e confirmações do cadastro somente no estado privado Reflex; inputs não
  recebem valor de senha do servidor e são limpos após tentativa de rede. Ambos os
  cadastros têm testes com fixtures, sucesso, falha e campos inválidos. Política
  ASCII de letras/dígitos alinhada com o backend existente. Signup rejeita URL HTTP,
  credenciais embutidas, query e configuração inválida antes de enviar credenciais.
- Redirecionamento de sessão válida das rotas públicas à Home; guarda preservada.
  Recuperação explica indisponibilidade, sem link # ou alegação fictícia de e-mail.
- Cliente de perfil verifica allowlist, tipos, máscaras, telefone e identidade da
  sessão. Leitura/UI prontas sob flag, desligadas por padrão. Dados de perfil são
  limpos em logout/falha; resposta de sessão antiga não sobrescreve conta atual.
- Cliente/formulário de edição preparados sob flag própria; falha não limpa os
  campos; endpoint candidato deriva dono do token e preserva identidade/consentimentos.
- Quiz com 14 etapas (cidade/UF separadas), avançar/voltar/refazer, validação, carregamento
  de respostas salvas, salvamento real apenas com API configurada e mensagens seguras.
  Defaults desligados. Respostas da conta anterior são limpas ao trocar sessão;
  autorização exige ADOTANTE. Não mostra resultado ou persistência fictícios.
- Match determinístico com pesos, cobertura, motivos, desconhecidos e impedimentos;
  não recomenda indisponíveis, score zero ou sem evidência. Sem pets de demonstração
  no código de aplicação. Ainda não integrado ao catálogo real.
- Políticas puras de adoção (ator, proprietário, transições, cancelamento e duplicata)
  e comunicação (participantes, remetente, tamanho e roteamento de notificações).
  Essas funções não substituem autorização/transações no Xano nem entrega real.

## 4. Funcionalidades e trabalhos preservados

Layout de login/cadastro, identidade roxa, Design System, menu comum desktop/mobile,
rotas existentes, autenticação Xano, documentos mascarados e GET publicado. A prévia
anterior de Configurações segue sendo o padrão até ativação aprovada. Backups de
23.3.2.4 e referência da heurística conservadora preservados e hashes conferidos.
Nenhuma alteração de user remoto, dados, role, account_type, CPF/CNPJ ou e-mail.

## 5–6. Arquivos criados e modificados

Núcleo novo: `Pet_Finder/domain/` (perfil, pets, quiz, matching, adoption, communication),
`services/profile.py`, `services/quiz.py`, `profile_view.py`, `quiz.py` e testes em
`test_profile_service.py`, `test_registration_security.py`, `test_domain_rules.py`,
`test_pet_quiz_contracts.py`, `test_communication_quiz.py`, `test_quiz_service.py`.

Modificados nesta execução: auth.py, register.py, home.py, Pet_Finder.py, services/xano.py,
scripts/profile_validation.py (ponte para regra compartilhada), README, .gitignore e
documentação de arquitetura/requisitos/roadmap/status. Scripts e testes anteriores
mantidos. Acrescentados .env.example, scripts/run_offline_checks.ps1, nova mudança
OpenSpec complete-pet-finder, lotes revisáveis, modelo de testes, roteiro acadêmico e
inventário administrativo sanitizado. Ver inventário Git ao final deste documento.

## 7. Endpoints existentes e candidatos

Existentes: Authentication auth/login POST, auth/me GET, auth/signup POST,
account/profile GET, message/send_welcome_email POST, reset/magic-link-login POST,
reset/request-reset-link GET, reset/update_password POST; Event Logs
logs/user/my_events GET. Isso não certifica todos os fluxos de reset/email como seguros
ou operacionais: não foram executados nem ativados nesta etapa.

Candidatos locais, **não publicados**:

| Lote/grupo | Endpoints |
|---|---|
| A / Authentication | PATCH account/profile |
| B / Pets | GET pets, GET pets/{pet_id}, GET ngo/pets, POST ngo/pets, PATCH ngo/pets/{pet_id} |
| C / Quiz | GET quiz, PUT quiz |

O lote A foi apresentado para autorização em backend-batch-profile.md; nenhuma resposta
de aprovação foi recebida. B está incompleto para fotos/ONGs/concorrência, portanto não
está liberado para publicação. C tem candidata completa de armazenamento, sem teste runtime.

## 8–9. Modelo de dados e alterações remotas

Não houve alteração remota. Modelos candidatos locais: pet (owner_id referenciando user,
atributos nullable, status, índices de propriedade/filtros) e quiz_response (referência
user_id única, answers, versão e timestamps). Não foram criadas tabelas remotas.
Não existem ainda modelos físicos aprovados de imagens, solicitações/histórico,
conversas/participantes/mensagens/notificações. Não executar push global da pasta xano.

## 10–12. Verificação executada

| Verificação | Resultado |
|---|---|
| unittest discover -s tests | 110 aprovados, 0 reprovados na rodada final |
| OpenSpec --all --strict | 7 mudanças aprovadas, 0 falhas |
| XanoScript oficial | 12 artefatos novos aprovados, 0 avisos |
| Reflex compile --dry padrão | Aprovado |
| Reflex compile --dry perfil/edição/quiz habilitados no processo de compile | Aprovado; não executa APIs |
| Sintaxe Python AST | 32 arquivos aprovados na conferência antes do ajuste ASCII final, também importado/testado após o ajuste |
| git diff --check | Sem erros; avisos LF/CRLF Windows |
| Backup do header | Três fontes com SHA-256 preservados |
| Literais de credenciais no AST da aplicação | Nenhuma atribuição literal não vazia encontrada; escopo limitado |

Testes live, upload, inspeção de pixels, envio de e-mail e teste de concorrência real
**não executados**. Não se afirma varredura completa de segredos no histórico Git,
conformidade jurídica, performance em produção ou conclusão de jornadas ponta a ponta.
Comando de reprodução offline: `.\scripts\run_offline_checks.ps1`.

## 13–14. Problemas corrigidos, riscos e limites

Corrigidos: senha de cadastro serializável, divergência da política local de caracteres,
URL de signup insuficientemente validada, exceção HTTP encadeada em falha de rede,
link de recuperação sem ação, respostas privadas de perfil sem adaptação ao frontend,
ambiguidade de score sem cobertura e atributos DESCONHECIDO tratados como incompatíveis.

Durante implementação, compile detectou auto_complete incompatível com a versão
instalada; corrigido. Regressão de submissão duplicada causada por yield antes de
is_loading também foi detectada e corrigida antes da entrega. Testes da prévia antiga
pressupõem flags desligadas; o script verifica esse modo e compila ambos os modos.

Riscos: Free/v1 sem isolamento, último escritor em JSON de perfil, concorrência de
adoção não resolvida por transação simples, upload ausente, consentimento público
não definido e sessão ainda transitória. Edição de pet concorrente com adoção não
está pronta para publicação; não usar o rascunho como garantia de proteção.

## 15. Pendências e limites de autorização

1. Receber tabela sanitizada da matriz final ADOTANTE/ONG para fechar 23.3.2.7.
2. Aprovar ou revisar publicação seletiva do lote A; testes PATCH com escrita precisam
   de autorização própria, conta/valores e plano de restauração.
3. Aprovar desenho de sessão durável e recuperação real de senha, sem Bearer no navegador.
4. Resolver mecanismo remoto de concorrência e completar lotes de pets/imagens/ONGs.
5. Publicar e validar lotes autorizados; integrar catálogo, quiz/resultados e edição.
6. Implementar backend/UI de adoções, chat, notificações, polling e dashboard real.
7. Executar jornadas, inspeção visual e testes de segurança autorizados.

Solicitações de autorização e execução manual foram enviadas; silêncio não é aprovação.
O projeto e a Etapa 23.4 **não estão liberados**. Há trabalho local/integração restante,
explicitamente descrito, não disfarçado como conclusão por existir código candidato.

## 16–17. Comandos e validação manual

README contém setup e execução prod local. Na raiz:

```powershell
.\scripts\run_offline_checks.ps1
.venv\Scripts\python.exe -B scripts\profile_check.py
```

O segundo comando faz chamadas reais autorizadas às duas contas, com entrada oculta;
compartilhar somente tabela sanitizada. Não executar carga, signup, PATCH ou testes
com dados reais automaticamente. Flags de perfil e quiz só após respectivos gates;
URLs públicas de API não são credenciais. Roteiro acadêmico em presentation.md.

## 18. Estado Git

main permanece sem novo commit, push ou deploy. Working tree contém trabalhos
anteriores e novos arquivos não versionados; diff global não é só esta execução.
Não foi descartada alteração local ou executada operação destrutiva. Antes de
qualquer commit futuro, revisar separadamente candidatos, backups e arquivos herdados.

## 19–20. Checklist funcional e próximas ações

| Área | Situação final desta entrega |
|---|---|
| Login/cadastro/guarda/logout local | Implementados, ampliados e testados offline; lifecycle live parcial |
| Sessão persistente/recuperação | Não implementadas; decisão/contrato e teste de entrega pendentes |
| Perfil leitura | Backend publicado; UI preparada sob gate manual |
| Perfil edição | Cliente/UI/PATCH candidatos; publicação e teste pendentes |
| Pets e filtros | Modelo e cinco APIs candidatos; UI/upload/diretório ainda ausentes |
| ONGs/descoberta consentida | Não implementadas operacionalmente |
| Quiz | Wizard/cliente e GET/PUT candidatos; não publicado/ativado |
| Match | Algoritmo testado; sem integração a catálogo real |
| Solicitações | Política de domínio testada; backend/UI/transações ausentes |
| Chat/notificações | Políticas testadas; APIs/UI operacionais ausentes |
| Dashboard | Não implementado com dados reais |
| Apresentação | Roteiro parcial honesto; demonstração completa ainda impossível |

Próxima ação executável de integração: resultado manual de perfil e decisão sobre
lote A. Retomar a mudança complete-pet-finder sem arquivar tarefas incompletas.

## Invent?rio Git ao encerrar esta execu??o

Inclui trabalhos anteriores preservados; n?o atribuir todo o diff a esta etapa.

### Arquivos rastreados modificados

- `.gitignore`
- `Pet_Finder/Pet_Finder.py`
- `Pet_Finder/auth.py`
- `Pet_Finder/home.py`
- `Pet_Finder/register.py`
- `Pet_Finder/services/xano.py`
- `README.md`
- `docs/account-profile-read.md`
- `docs/architecture.md`
- `docs/functional-requirements.md`
- `docs/project-status.md`
- `docs/roadmap.md`
- `openspec/changes/own-account-profile-read/design.md`
- `openspec/changes/own-account-profile-read/proposal.md`
- `openspec/changes/own-account-profile-read/specs/own-account-profile-read/spec.md`
- `openspec/changes/own-account-profile-read/tasks.md`
- `xano/api/authentication/account/profile_GET.xs`

### Arquivos n?o rastreados

- `.env.example`
- `Pet_Finder/domain/__init__.py`
- `Pet_Finder/domain/adoption.py`
- `Pet_Finder/domain/communication.py`
- `Pet_Finder/domain/matching.py`
- `Pet_Finder/domain/pets.py`
- `Pet_Finder/domain/profile_validation.py`
- `Pet_Finder/domain/quiz.py`
- `Pet_Finder/profile_view.py`
- `Pet_Finder/quiz.py`
- `Pet_Finder/services/profile.py`
- `Pet_Finder/services/quiz.py`
- `backups/local-validation/23327/manifest.json`
- `backups/local-validation/23327/profile_check_before.py`
- `backups/xano-definitions/20261110-account-profile-header-fix/manifest.json`
- `backups/xano-definitions/20261110-account-profile-header-fix/profile_GET.after.xs`
- `backups/xano-definitions/20261110-account-profile-header-fix/profile_GET.before.xs`
- `backups/xano-definitions/20261110-account-profile-header-fix/profile_GET.candidate.xs`
- `backups/xano-definitions/20261116-readonly-audit/contract-comparison.json`
- `backups/xano-definitions/20261116-readonly-audit/inventory.json`
- `backups/xano-definitions/20261116-readonly-audit/normalized-comparison.json`
- `backups/xano-definitions/20261116-readonly-audit/signup-source-differences.json`
- `backups/xano-definitions/20261116-readonly-audit/utf8-contract-comparison.json`
- `docs/backend-batch-pets-quiz.md`
- `docs/backend-batch-profile.md`
- `docs/execution-plan.md`
- `docs/finalization-progress.md`
- `docs/matching.md`
- `docs/nonfunctional-requirements.md`
- `docs/presentation.md`
- `docs/profile-validation.md`
- `docs/session-and-recovery-decision.md`
- `openspec/changes/complete-pet-finder/.openspec.yaml`
- `openspec/changes/complete-pet-finder/design.md`
- `openspec/changes/complete-pet-finder/proposal.md`
- `openspec/changes/complete-pet-finder/specs/product-completion/spec.md`
- `openspec/changes/complete-pet-finder/tasks.md`
- `scripts/profile_check.py`
- `scripts/profile_validation.py`
- `scripts/run_offline_checks.ps1`
- `tests/test_communication_quiz.py`
- `tests/test_domain_rules.py`
- `tests/test_pet_quiz_contracts.py`
- `tests/test_profile_service.py`
- `tests/test_profile_validation.py`
- `tests/test_quiz_service.py`
- `tests/test_registration_security.py`
- `xano/api/authentication/account/profile_PATCH.xs`
- `xano/api/pets/ngo_pet_PATCH.xs`
- `xano/api/pets/ngo_pets_GET.xs`
- `xano/api/pets/ngo_pets_POST.xs`
- `xano/api/pets/pet_GET.xs`
- `xano/api/pets/pets.xs`
- `xano/api/pets/pets_GET.xs`
- `xano/api/quiz/quiz.xs`
- `xano/api/quiz/quiz_GET.xs`
- `xano/api/quiz/quiz_PUT.xs`
- `xano/table/pet.xs`
- `xano/table/quiz_response.xs`


## Atualizacao vigente - 26/11/2026 (continuacao autorizada)

A matriz manual 23.3.2.7 foi aprovada pelo responsavel: 23 verificacoes, zero reprovacoes, limitada as duas contas e respostas observadas. Etapa 23.4: leitura real em Configuracoes habilitada por padrao; estado protege respostas obsoletas, expiracao, logout e identidade. Testes offline nao substituem verificacao visual.

Lote A: PATCH /account/profile publicado seletivamente, ID 4138794, workspace 151970, branch v1, Authentication 434180. Backup: backups/xano-definitions/20261126T142933Z-batch-a-profile. Confirmados auth user, cache inativo, ausencia de draft, oito endpoints anteriores, incluindo GET 4113519 e schema user inalterados. Exportador removeu apenas parenteses redundantes da expressao de UF. Nenhum PATCH funcional foi executado; escrita frontend permanece desabilitada. Procedimento: docs/profile-edit-validation.md.

Avancos locais: sanitizacao real JPEG/PNG/WebP sem metadados (Pillow 13), politica e candidatas de revisoes imutaveis para concorrencia B/D, cliente estrito e UI de catalogo sob PETFINDER_CATALOG_ENABLED=0. Nenhum pet ficticio ou integracao remota presumida. Detalhes/limites em docs/revision-concurrency.md e docs/backend-batches-finalization.md.

Suites Python executadas: 136 aprovados, zero reprovados (110 anteriores preservados). Checagem integrada anterior: 126 aprovados, sete OpenSpec e duas compilacoes Reflex; checagem final com novas regressoes sera registrada abaixo. Candidatas de revisao: dez arquivos de APIs e quatro arquivos de schema/publicado/reversao validos sintaticamente; isso nao comprova runtime Xano.

B-E nao publicados e aguardam aprovacao apos fechar pendencias de contrato/seguranca. Chat/notificacoes, dashboard real, upload remoto seguro, projecao publica ONG, sessao duravel e recuperacao real continuam incompletos. Projeto nao finalizado. Sem testes de escrita real, commit, push ou deploy frontend.


## Fechamento dos checks deste ciclo

Runner scripts/run_offline_checks.ps1: 139 testes aprovados, zero falhas; sete OpenSpec estritos aprovados; duas compilacoes Reflex aprovadas (flags 0 e 1); diff aprovado. Compile adicional com configuracao padrao tambem aprovado. Rotas existentes verificadas pelos testes, sem novas rotas publicas. 35 XanoScripts em xano e dez em staging validos; candidato publicado e rollback tambem validos. Relatorio atual: docs/finalization-delivery-20261126.md. Catalogo compara pagina com quiz da propria sessao, sem ranking global presumido.


## Continuacao funcional B/C - 26/11/2026

C publicado: quiz_response 918406, Quiz 441639, GET 4138878, PUT 4138879. B leitura publicado: pet 918407, pet_revision 918408, Pets 441640, GET pets 4138884, GET detalhe 4138886, GET ngo/pets 4138904 e GET ngo/dashboard 4138947. Backups e manifesto em docs/continuation-backend-20261126.md. Sem testes funcionais ou escritas de registros; flags continuam desligadas. Script manual de perfil pronto, importacao sem efeitos, confirmacoes ocultas e restauracao em memoria. D/E possuem agora schemas/APIs, clientes e telas locais, historico, mensagens/notificacoes e protecao de sessao; nao publicados. Gerenciamento ONG e diretorio publico preparados localmente. Ultima suite completa executada: 174 testes aprovados; validacao final sera atualizada no registro. Persistencia, recuperacao, upload seguro, ranking global e provas nativas de concorrencia ainda pendentes. Projeto nao finalizado; sem commit/push/deploy.
## Simplificacao convencional em andamento - 27/11/2026

Retomada: decisoes locais aprovadas pelo responsavel. Nenhuma escrita/publicacao
remota autorizada. Base deste ciclo: ngo_public_profile.xs e pet.xs locais,
modelo simplificado/OpenSpec ja preparados; clientes Reflex ainda dependiam de
expected_revision e os GET candidatos ainda consultavam snapshots. Sem migracao,
dual-write, alteracao dos endpoints publicados ou ativacao de escritores.

Concluido nesta retomada: inspecao direcionada dos contratos de servico, estado
Reflex ONG/pets, schema pet convencional, GET candidatos e tarefas OpenSpec.
Arquivos de implementacao em curso: contratos XanoScript sob staging/xano-
conventional/, servicos organizations.py e pets.py, estados organizations.py e
pet_management.py. Documentacao a sincronizar: domain-model.md, API/data
dictionary, architecture.md, requirements, simplified-data-model.md, OpenSpec,
status/roadmap/execution-plan. Nenhuma alteracao aplicada ainda neste ciclo.

Proximo passo exato: criar fontes locais convencionais que leiam/escrevam somente
ngo_public_profile e pet, preservando envelopes GET; depois adaptar os clientes
para nao enviar revisoes em campos comuns e garantir que status/owner nao entrem
no PATCH. Manter disponibilidade/arquivamento e adocao bloqueados sem primitiva
atomica demonstrada. Testar offline apos essas mudancas; atualizar este bloco com
arquivos e resultados reais. Lotes novos permanecem candidatos e nao publicados.

## Simplificacao convencional em andamento - 27/11/2026 (atualizado)

Concluido nesta retomada: endpoints candidatos GET/PUT convencionais de perfil;
POST pet inicial sempre PAUSADO; PATCH de atributos comuns sem owner/status;
projecoes convencionais de diretorio, perfil ONG, pets relacionados e dashboard;
servicos adaptados para contrato por modelo; estado/forma Reflex omite status do
PATCH e bloqueia escrita sem PETFINDER_CONVENTIONAL_DATA_MODEL=1. Parser de pet
aceita envelope legado e convencional; solicitacao de adocao continua bloqueada
para pet sem revisao legada. Documentos novos: data-dictionary-simplified.md e
conventional-api-contracts.md.

Arquivos locais alterados/criados: Pet_Finder/domain/pets.py,
Pet_Finder/services/pets.py, Pet_Finder/services/organizations.py,
Pet_Finder/features.py, Pet_Finder/catalog.py, Pet_Finder/pet_management.py,
Pet_Finder/organizations.py; staging/xano-conventional; dicionario e contratos.

Em andamento: alinhar testes antigos ao contrato comum sem status/revision e
acrescentar regressao convencional; substituir requisitos conflitantes no
OpenSpec; atualizar README/status/roadmap/plano; validar XanoScript.
Primeira execucao descobriu 304 testes, com erros de fixture/gate/NameError e
ACL do TEMP do Windows; nenhum resultado final aprovado ainda.

Proximo passo exato: corrigir os testes e o import; validar todos os fontes
staging/xano-conventional com o validador oficial; executar suite/compile com
TEMP em pasta temporaria no workspace; concluir docs e registrar resultados.
Nenhuma alteracao remota, escrita, ativacao de flag ou Git foi feita.

## Atualização da transferência Codex → GitHub Copilot — 27/11/2026

A continuação local foi concluída em 308 testes unittest, sem falhas. Foram corrigidas as duas regressões restantes do editor de pets, a reconciliação ambígua, a codificação dos campos comuns e a implementação duplicada do serviço de pets. Testes específicos agora cobrem também perfil institucional e pet no modelo convencional, mantendo o status crítico fora do PATCH comum.

Os 13 candidatos XanoScript convencionais em `staging/xano-conventional/` foram validados pelo validador oficial local: 13 válidos e 0 inválidos. Essa validação comprova apenas sintaxe dos arquivos candidatos; não comprova publicação, operação remota, concorrência, migração ou atomicidade.

A feature `PETFINDER_CONVENTIONAL_DATA_MODEL` permanece desligada por padrão. Não houve publicação remota, migração, escrita remota, commit, push ou deploy. Os escritores convencionais não devem ser habilitados até aprovação e publicação dos endpoints correspondentes.

OpenSpec `complete-pet-finder`: tarefas 5.1–5.4 concluídas localmente; 5.5 permanece bloqueada até verificação de primitiva atômica Xano para disponibilidade e conclusão de adoção.

Validação final repetida: 308 testes aprovados; 7 OpenSpec válidos; 13 XanoScripts convencionais válidos; 4 variantes de compilação Reflex aprovadas; `git diff --check` aprovado; nenhum erro do editor/Pylance. Nenhuma inspeção visual, chamada live ou publicação foi executada.

## Integração remota institucional — 27/11/2026

Criada apenas a tabela remota `ngo_public_profile` no workspace 151970/v1, ID 918801. Reexportação confirmou schema completo e índice único de `owner_id`. Não foram publicados endpoints, não houve migração/backfill e a contagem institucional observada foi zero. Os quatro endpoints 4139043–4139046 permanecem legados e os pets continuam na fonte publicada atual.

## Sprint final — adoções, chat e demonstração — 27/11/2026

Publicados no Xano 151970/v1: Adoptions (canonical Xhkf5_4s) e Communication (canonical Kl3Pu3OX), com 9 tabelas aditivas e 13 endpoints. Readback confirmou tabelas vazias de adoção/chat e recursos convencionais publicados. Testes negativos confirmaram proteção remota. 313 testes Python aprovados. O seed demonstrativo foi iniciado, mas o plano Free limitou as chamadas por 429; os números finais não podem ser apresentados como completos. Imagens são SVG locais de demonstração, não upload remoto.

## Encerramento — 27/11/2026

A validação administrativa mínima confirmou 10 pets remotos e 1 perfil institucional convencional. O seed não foi concluído por HTTP 429/limite Free. Uma sondagem sintética não retornou Retry-After nem confirmou janela reset. O seed agora usa sessão única por perfil, retoma existentes e encerra imediatamente em 429. `.demo-secrets.json` existe localmente e está ignorado pelo Git; não foi incluído em mudanças. Nenhuma jornada adição/chat/quiz live foi comprovada nesta etapa.

# Correções locais de jornada — 27/11/2026

Ao abrir o detalhe de uma ONG a partir de um pet, o diretório anterior permanecia
visível junto ao detalhe. A interface agora limpa seus cartões antes da consulta
por `owner_id`. Isso reduz ambiguidade visual, mas não confirma a origem do
relato nem substitui teste com duas ONGs. O POST convencional deriva `owner_id`
do token; o GET institucional consulta o perfil pelo mesmo owner_id.

A navegação de solicitações solicita a listagem ao abrir; após confirmação de
criação/transição, e após abrir conversa, os estados solicitam atualização.
O GET de solicitações exportado projeta campos paginados sob `items`. A conclusão
foi bloqueada inicialmente no cliente; posteriormente também recebeu bloqueio no
backend, conforme registro abaixo. A alternativa local de fotos ainda aguarda
validação real; ela não comprova autorização ou persistência no storage Xano.
Jornadas de adoção e chat continuam sem aceite live.

O responsável relatou uma solicitação enviada. Em consulta autenticada
sanitizada, GET /requests retornou HTTP 500 na conta adotante; diagnóstico
indicou categoria de tipo/argumento, sem causa exata confirmada. A leitura
administrativa identificou uma solicitação na tabela, sem associá-la à jornada.
Nenhuma correção do endpoint de adoções foi publicada com base nessa hipótese.

# Quiz e fotos — correção local para apresentação

Correção posterior do cadastro: com o componente de upload dentro de `rx.form`,
o Reflex gerava uma referência `pet_photo` nos dados do formulário. Se essa
chave chegasse ao servidor, `decode_form` a rejeitava antes de qualquer POST.
Não foi capturado o payload da tentativa relatada, logo essa é uma regressão
confirmada no código, mas não prova única da causa do erro observado. O upload foi separado do
formulário, a foto permanece opcional e erros locais são apresentados por campo.
Teste de compilação com o preset de fotos confirmou que o formulário gerado não
inclui mais a referência do upload. A confirmação live do cadastro está pendente.

Atualização de apresentação: devido ao acesso negado no depurador Xano, o
responsável autorizou armazenamento local. Há uma implementação para um único
servidor em `.local-pet-photos/`, ignorada pelo Git, com JPEG sanitizado,
identificadores aleatórios, hash de integridade e referências em SQLite. O envio
revalida sessão/ONG e proprietário do pet no Xano; a consulta usa as permissões
e os pets recebidos do backend. Não é storage compartilhado, backup ou solução
de produção. Ativação de teste exclusivamente local por
`scripts/local_photo_validation.ps1`. Persistência real após reinício e exibição
no navegador aguardam confirmação do responsável.

Após backup e validação oficial, o PATCH 4140871 recebeu bloqueio explícito de
`CONCLUIDA`, com readback; não comprova concorrência das demais transições. O
GET 4140870 teve o alias `$result`, reservado segundo a documentação XanoScript,
substituído por `$request_page`; readback aprovado. O responsável informou que
o GET continuou retornando HTTP 500 depois da alteração: a causa ainda não foi
identificada, portanto o alias não pode ser apontado como causa suficiente.

O responsável esclareceu que consegue responder, mas não recebe resultado ao
concluir. O wizard depende
de `PETFINDER_QUIZ_ENABLED=1` no processo de compilação/execução; o preset local
já configura essa flag e a URL do grupo Quiz. A tela agora oferece acesso à
comparação no catálogo depois de um salvamento confirmado ou carregamento das
respostas. Após salvar, a navegação e comparação são solicitadas automaticamente.
O responsável confirmou, após reiniciar, que o catálogo abre e mostra o
resultado da comparação. O relato cobre a jornada observada nessa conta;
não comprova ordenação global nem a cobertura de todos os perfis e filtros.

Fotos reais permanecem pendentes: há sanitização de imagem em Python, mas não
há campo persistente de foto nem endpoint publicado que valide conteúdo e
proprietário. A documentação Xano indica `file` e armazenamento nativo, mas a
validação de extensão isolada não comprova validação de bytes, dimensões e
remoção de metadados para chamadas diretas. Não habilitar envio como concluído
antes de proteger o endpoint e conferir persistência após atualização.
Após aprovação da arquitetura, foram preparados candidatos locais, assinatura,
seletor e consulta agrupada, com flag desligada. A sondagem sintética autorizada
retornou `exception` com acesso negado no depurador Xano. Não houve publicação;
a persistência, o nonce e a conferência dos bytes ainda não foram comprovados.
