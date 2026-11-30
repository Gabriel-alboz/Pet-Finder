## Execução — recuperação 27/11/2026

Concluída localmente: estabilização da suíte unittest (308 aprovados), cobertura do modelo convencional, correções do editor/reconciliação e validação dos 13 candidatos XanoScript convencionais.

Bloqueado: publicação remota, backfill, corte de leitura, testes live e primitiva atômica de disponibilidade/adoption. Nenhuma autorização adicional foi concedida nesta execução.

---

## Execução vigente — 27/11/2026

Perfil: relato final 14/14 e edições/restaurações aprovadas. Integração local
liberada no preset após revisão de geração, formulário, logout e permissões.
B/C: 22 leituras sem reprovação e 13 lacunas; somente leitura inicial sem filtros,
dashboard e consultas próprias liberadas. Detalhes, próximos blocos e escritores
não validados continuam bloqueados. Não houve chamadas reais nesta execução.

Implementado: flags READ próprias/avançada, preset local, prevenção de reenvio
ambíguo de pet, ACK inicial estrito, recarga de dashboard, GET após ACK de perfil,
teste manual de primeiro quiz com retenção explícita e sem retry. 304 testes
aprovados, sete OpenSpec e quatro compilações Reflex aprovados. Nenhum XS alterado.

Próximas dependências, em ordem:
1. Responsável conferir visualmente o frontend com o preset; não repetir PATCHs de teste.
2. Autorizar B-TESTE conforme concurrency-manual-plan.md, sem liberar escritores ativos.
3. Com prova nativa, aprovar publicação seletiva de escritores de pets e PUT institucional;
   testar opt-in, localização, estado, propriedade e atualizar leituras com dados sintéticos.
4. Autorizar um primeiro quiz sintético retido (um PUT), ampliando cobertura de Home/match.
5. Aprovar D/E separadamente, condicionados a unicidade, autorização e integridade.
6. Decidir validação/storage de imagens, cofre HttpOnly e entrega real de recuperação.

Cada escrita depende de escopo próprio; reversão de definição não restaura ausência
de registros. Detalhes e limites em backend-batches-finalization.md. Não criar contas
ou dados sem autorização. Registros abaixo são históricos.

# Execução incremental — 16/11/2026

## Auditoria inicial e progresso persistente

Git main, trabalhos locais das etapas 23.3.2.4/7 presentes e preservados:
XanoScript de perfil corrigido, documentos, scripts, testes e backups não commitados.
Nenhum commit/push/deploy autorizado. Inventário administrativo sanitizado em
`backups/xano-definitions/20261116-readonly-audit/inventory.json`: apenas user
897554 e event_log 897555; Authentication 434180 e Event Logs 434181.
Perfil 4113519 publicado coincide exatamente com backup corrigido (hash conferido).
Nenhum registro foi lido. Matriz final manual das duas contas solicitada, pendente.

| Requisito | Estado auditado | Próximo critério de aceitação |
|---|---|---|
| Login, guarda, logout local | Implementado e testado offline; relato manual parcial | Matriz de expiração/rotas/reconexão no navegador |
| Cadastro ADOTANTE/ONG | Implementado parcialmente; integração existente | Casos offline dedicados e escrita live autorizada |
| Sessão persistente/manter conectado | Não implementado | Aprovar cookie HttpOnly opaco e armazenamento seguro compartilhado |
| Recuperação de senha | Parcial no backend, ausente no frontend | Confirmar entrega de e-mail/fluxo seguro sem simulação |
| GET perfil | Publicado; testes relatados; heurística local corrigida | Matriz final das duas contas |
| Configurações/editável | Interface parcial; PATCH ausente | Publicação seletiva autorizada e propriedade testada |
| RF-01 ONGs / RF-02 catálogo | Não implementado | Projeção pública consentida, filtros e paginação reais |
| RF-03/RF-07 perfil | Parcial | Leitura validada e edição segura persistida |
| RF-04 descoberta de adotantes | Não implementado | Consentimento revogável e projeção mínima no backend |
| RF-05 chat | Interface demonstrativa | Participantes, leitura e envio reais com isolamento |
| RF-06 menu | Implementado e testado offline | Preservar menu compartilhado e acrescentar itens por tipo |
| RF-08 pets/fotos | Não implementado | Propriedade ONG, upload seguro e arquivo lógico |
| RF-09 quiz/match | Não implementado no início | Algoritmo local testado, respostas persistidas e resultados reais |
| RF-10 adoções | Não implementado | Transações, unicidade ativa e conclusão exclusiva |
| Notificações/dashboard | Não implementado | Eventos e contadores derivados de dados reais |

## Lotes, arquivos, dependências e riscos

1. Perfil: services/profile.py, estado/componente Reflex próprio, PATCH account/profile
   seletivo com allowlist; sem schema novo. Gate manual de leitura; autorização remota
   de publicação e testes de escrita. Preservar documentos/email/tipo/role.
2. Pets/ONGs: novas entidades pet e pet_image; dono user.id derivado de $auth.id;
   GET catálogo/detalhe/ONGs e CRUD ONG sem exclusão física. Índices proprietário,
   status/localização; paginação máxima 20. Publicar apenas dados explicitamente públicos.
   Upload exige inspeção de conteúdo e limite por imagem, não só extensão/MIME informado.
3. Quiz: uma resposta por adotante (índice único user_id), versionada e atualizável;
   GET/PUT próprios. Match puro recebe dados reais, informa cobertura e impedimentos.
4. Adoção: adoption_request, histórico de transições; unicidade de solicitação ativa
   por pet/adotante e lock/transação na conclusão. Não presumir suporte Free: verificar
   capacidade antes de implementar o caminho crítico remoto.
5. Chat/notificações: conversation, participant, message, notification; identidade pelo
   token, histórico paginado, leitura por participante, mensagens limitadas e polling
   apenas com seção ativa. Índices conversa/data e destinatário/lido. Não usar SSE ou
   serviços pagos sem aprovação. Solicitação válida autoriza início da conversa.
6. Home e documentação: indicadores calculados pelo backend; sem números inventados.

Para cada lote: backup de definições afetadas sem registros/segredos, sintaxe oficial,
GET imediatamente antes da escrita para drift, publicação por recurso, conferência
posterior, reversão seletiva sem apagar dados. Os lotes 2–5 ainda requerem desenho
físico/artefatos completos, revisão e autorização; esta lista não é ordem de migração.

## Verificação e conclusão

Testes offline com HTTP simulado, validação OpenSpec estrita, AST, compile Reflex,
diff/status e hashes dos backups. Testes live com criação/edição de dados exigem
contas, escopo e limpeza autorizados. Não executar auth/me automaticamente como
auditoria: ele grava evento. Registrar contagens somente após execução.
Projeto não finalizado enquanto houver funcionalidades essenciais pendentes.

## Ponto de retomada

Ver finalization-progress.md para resultados, inventário e bloqueios. Clientes/UI de
perfil e quiz estão preparados sob flags, algoritmo e políticas locais testados,
PATCH de perfil e pets/quiz candidatos validados. Aguardar matriz manual e decisão
do lote A. Não publicar B antes de resolver concorrência/upload/projeção de ONGs.
Não habilitar sessão persistente nem declarar chat/notificações operacionais.


## Atualizacao vigente - 26/11/2026 (continuacao autorizada)

A matriz manual 23.3.2.7 foi aprovada pelo responsavel: 23 verificacoes, zero reprovacoes, limitada as duas contas e respostas observadas. Etapa 23.4: leitura real em Configuracoes habilitada por padrao; estado protege respostas obsoletas, expiracao, logout e identidade. Testes offline nao substituem verificacao visual.

Lote A: PATCH /account/profile publicado seletivamente, ID 4138794, workspace 151970, branch v1, Authentication 434180. Backup: backups/xano-definitions/20261126T142933Z-batch-a-profile. Confirmados auth user, cache inativo, ausencia de draft, oito endpoints anteriores, incluindo GET 4113519 e schema user inalterados. Exportador removeu apenas parenteses redundantes da expressao de UF. Nenhum PATCH funcional foi executado; escrita frontend permanece desabilitada. Procedimento: docs/profile-edit-validation.md.

Avancos locais: sanitizacao real JPEG/PNG/WebP sem metadados (Pillow 13), politica e candidatas de revisoes imutaveis para concorrencia B/D, cliente estrito e UI de catalogo sob PETFINDER_CATALOG_ENABLED=0. Nenhum pet ficticio ou integracao remota presumida. Detalhes/limites em docs/revision-concurrency.md e docs/backend-batches-finalization.md.

Suites Python executadas: 136 aprovados, zero reprovados (110 anteriores preservados). Checagem integrada anterior: 126 aprovados, sete OpenSpec e duas compilacoes Reflex; checagem final com novas regressoes sera registrada abaixo. Candidatas de revisao: dez arquivos de APIs e quatro arquivos de schema/publicado/reversao validos sintaticamente; isso nao comprova runtime Xano.

B-E nao publicados e aguardam aprovacao apos fechar pendencias de contrato/seguranca. Chat/notificacoes, dashboard real, upload remoto seguro, projecao publica ONG, sessao duravel e recuperacao real continuam incompletos. Projeto nao finalizado. Sem testes de escrita real, commit, push ou deploy frontend.


## Continuacao funcional B/C - 26/11/2026

C publicado: quiz_response 918406, Quiz 441639, GET 4138878, PUT 4138879. B leitura publicado: pet 918407, pet_revision 918408, Pets 441640, GET pets 4138884, GET detalhe 4138886, GET ngo/pets 4138904 e GET ngo/dashboard 4138947. Backups e manifesto em docs/continuation-backend-20261126.md. Sem testes funcionais ou escritas de registros; flags continuam desligadas. Script manual de perfil pronto, importacao sem efeitos, confirmacoes ocultas e restauracao em memoria. D/E possuem agora schemas/APIs, clientes e telas locais, historico, mensagens/notificacoes e protecao de sessao; nao publicados. Gerenciamento ONG e diretorio publico preparados localmente. Ultima suite completa executada: 174 testes aprovados; validacao final sera atualizada no registro. Persistencia, recuperacao, upload seguro, ranking global e provas nativas de concorrencia ainda pendentes. Projeto nao finalizado; sem commit/push/deploy.

## Execução institucional — 27/11/2026

Verificados workspace 151970/v1 e ausência prévia da tabela. Criada somente `ngo_public_profile` 918801, com owner_id único e contagem zero. Preservadas definições remotas e snapshots. Não publicados endpoints; backfill, migração de pets e ativação convencional permanecem bloqueados.

## Execução final remota — 27/11/2026

Publicados institucional GET/PUT e diretório/detalhes/pets associados. Publicados catálogo, detalhe, próprios, dashboard, cadastro, edição comum e disponibilidade de pets. Leitura administrativa, contagens vazias e testes negativos live concluídos. Não executadas jornadas reais, adoção, chat ou migração de registros.

## Sprint final remoto — 27/11/2026

Publicados grupos Adoptions e Communication, suas tabelas aditivas e 13 endpoints. A conclusão usa uma tabela única com índice único por pet. Teste concorrente, jornada real e seed completo permanecem bloqueados pelo Free/rate limit e dependem de validação live. Sem upload remoto.
