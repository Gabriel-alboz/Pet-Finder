## Prioridades vigentes — 27/11/2026

### Direcionamento arquitetural atualizado

Encerrado o plano de endpoints-canario. Implementar perfil institucional
convencional e pet mutavel aditivamente; revisar os GETs dependentes de revisoes
antes de qualquer corte. Sem dual-write ou migracao remota nesta etapa. Operacoes
criticas continuam bloqueadas sem garantia atomica nativa. Proposta/modelo em
docs/simplified-data-model.md e OpenSpec complete-pet-finder.

Perfil validado pelo responsável e habilitado no preset local, junto às leituras
B/C com cobertura delimitada. 304 testes aprovados; sete OpenSpec e quatro
compilações Reflex aprovados. Nenhuma publicação ou escrita remota nesta execução.

1. Conferência visual local do perfil e leituras: scripts/local_validated_features.ps1.
2. B-TESTE com fixtures autorizadas: comprovar unicidade, revisões, rejeição obsoleta,
   rollback e integridade no Xano, sem assumir isolamento transacional suficiente.
3. Aprovar escritores de pets e PUT institucional; testar publicação voluntária,
   privacidade, terceiros, filtros, detalhes e paginação com dados autorizados.
4. Primeiro quiz: aprovar criação/retenção de uma fixture, sem exclusão; validar
   persistência, match e Home com pets reais, sem ranking global da primeira página.
5. Publicar D/E após dependências de integridade: solicitações/transições, conversas,
   mensagens, notificações, idempotência e recibos, com fixtures autorizadas.
6. Resolver storage/bytes de imagens, sessão persistente HttpOnly/cofre compartilhado,
   recuperação real de senha e revogação. Recursos continuam desativados.

13 lacunas na matriz de leitura ainda impedem aceite integral de B/C. Políticas
locais não substituem testes nativos. Nenhum registro novo criado pelo agente.
As seções abaixo registram marcos históricos, sem substituir estas prioridades.

# Roadmap incremental

A execução atual está em [execution-plan.md](execution-plan.md), com evidências em
[finalization-progress.md](finalization-progress.md). As etapas históricas abaixo
não são prova de publicação ou operação das candidatas novas.

Planejamento futuro, sem autorizar implementação/publicação. Critérios em [RF-01 a RF-10](functional-requirements.md), evidências em [estado](project-status.md).

| Ordem | Entrega | Dependências Xano / infraestrutura | Critério de avanço |
|---|---|---|---|
| 1 | Finalizar testes de autenticação | Contratos atuais; nenhuma tabela nova para matriz manual. Persistência demanda decisão de infraestrutura servidor/cookie seguro | Ambos os perfis, credenciais inválidas, reload, expiração, acesso anônimo, logout e falhas de rede validados com autorização |
| 2 | Configurações ADOTANTE/ONG (RF-03/07): prévia visual parcial na Etapa 23.2 | Pendentes leitura/edição permitida, autorização, preferências/consentimento; novos contratos e possível ampliação de schema | Cada perfil edita somente o permitido; dados privados permanecem protegidos. Prévia somente leitura não conclui a entrega |
| 3 | Gerenciamento de pets (RF-08) | Modelo persistente, vínculo de propriedade à ONG, fotos/storage e endpoints a definir | ONG gerencia somente seus animais; disponibilidade consistente |
| 4 | Pesquisa/filtros (RF-01/02/04) | Listagens ONGs/pets, filtros combinados, localização e descoberta consentida de adotantes; contratos e índices/modelos a definir | Resultados reais, paginação, vazio e privacidade. Busca independente do quiz |
| 5 | Chat/comunicação (RF-05/06) | Conversas, participantes, mensagens, endpoints, autorização e atualização a definir | Histórico privado e envio/recebimento reais; não lidas posteriormente. UI atual não cumpre esta entrega |
| 6 | Quiz com dados reais (RF-09) | Perguntas, regras justificadas, catálogo, preferências/resultados e endpoints a definir | Recomendações verificáveis e detalhes; quiz opcional sem bloquear busca |
| 7 | Solicitações de adoção (RF-10) | Modelo/status, vínculos ADOTANTE/pet/ONG, transições e endpoints autorizados | Acompanhamento restrito às partes; impedir solicitações inconsistentes |
| 8 | Segurança, testes integrados e apresentação | HTTPS/WSS, sessão/privacidade, limites do plano, backups e ambiente autorizado | Evidências, dados minimizados, limites demonstrativos e roteiro acadêmico fiel |

Segurança/testes acompanham todas as etapas. Dependências são **propostas**, não nomes ou existência confirmada de tabelas/endpoints. O ambiente atual é Free sem branch isolada; não presumir staging nem realizar escritas live sem autorização.

Etapa 23.3.2 prepara GET próprio somente localmente, com snapshot separado e verificações estáticas. Permanecem pendentes revisão/autorização de publicação, testes controlados e integração Reflex (23.4). PATCH e dados específicos seguem 23.3.3/23.3.4. RF-03/RF-07 não concluídos. Ver [contrato e limitações](account-profile-read.md).

Etapa 21 entrega documentação, interface Chats e avisos visuais. Não inclui backend, integrações, commit, push ou deploy. Mudanças anteriores OpenSpec são preservadas, sem arquivamento automático.


## Atualizacao vigente - 26/11/2026 (continuacao autorizada)

A matriz manual 23.3.2.7 foi aprovada pelo responsavel: 23 verificacoes, zero reprovacoes, limitada as duas contas e respostas observadas. Etapa 23.4: leitura real em Configuracoes habilitada por padrao; estado protege respostas obsoletas, expiracao, logout e identidade. Testes offline nao substituem verificacao visual.

Lote A: PATCH /account/profile publicado seletivamente, ID 4138794, workspace 151970, branch v1, Authentication 434180. Backup: backups/xano-definitions/20261126T142933Z-batch-a-profile. Confirmados auth user, cache inativo, ausencia de draft, oito endpoints anteriores, incluindo GET 4113519 e schema user inalterados. Exportador removeu apenas parenteses redundantes da expressao de UF. Nenhum PATCH funcional foi executado; escrita frontend permanece desabilitada. Procedimento: docs/profile-edit-validation.md.

Avancos locais: sanitizacao real JPEG/PNG/WebP sem metadados (Pillow 13), politica e candidatas de revisoes imutaveis para concorrencia B/D, cliente estrito e UI de catalogo sob PETFINDER_CATALOG_ENABLED=0. Nenhum pet ficticio ou integracao remota presumida. Detalhes/limites em docs/revision-concurrency.md e docs/backend-batches-finalization.md.

Suites Python executadas: 136 aprovados, zero reprovados (110 anteriores preservados). Checagem integrada anterior: 126 aprovados, sete OpenSpec e duas compilacoes Reflex; checagem final com novas regressoes sera registrada abaixo. Candidatas de revisao: dez arquivos de APIs e quatro arquivos de schema/publicado/reversao validos sintaticamente; isso nao comprova runtime Xano.

B-E nao publicados e aguardam aprovacao apos fechar pendencias de contrato/seguranca. Chat/notificacoes, dashboard real, upload remoto seguro, projecao publica ONG, sessao duravel e recuperacao real continuam incompletos. Projeto nao finalizado. Sem testes de escrita real, commit, push ou deploy frontend.


## Continuacao funcional B/C - 26/11/2026

C publicado: quiz_response 918406, Quiz 441639, GET 4138878, PUT 4138879. B leitura publicado: pet 918407, pet_revision 918408, Pets 441640, GET pets 4138884, GET detalhe 4138886, GET ngo/pets 4138904 e GET ngo/dashboard 4138947. Backups e manifesto em docs/continuation-backend-20261126.md. Sem testes funcionais ou escritas de registros; flags continuam desligadas. Script manual de perfil pronto, importacao sem efeitos, confirmacoes ocultas e restauracao em memoria. D/E possuem agora schemas/APIs, clientes e telas locais, historico, mensagens/notificacoes e protecao de sessao; nao publicados. Gerenciamento ONG e diretorio publico preparados localmente. Ultima suite completa executada: 174 testes aprovados; validacao final sera atualizada no registro. Persistencia, recuperacao, upload seguro, ranking global e provas nativas de concorrencia ainda pendentes. Projeto nao finalizado; sem commit/push/deploy.

## Próximo gate — publicação institucional convencional

A tabela remota `ngo_public_profile` 918801 existe em 151970/v1 e está vazia. Próxima aprovação necessária: publicar somente GET/PUT perfil e atualizar os quatro leitores institucionais em lote, mantendo a fonte publicada de pets até migração separada. Não habilitar a feature global convencional para esta etapa; usar `PETFINDER_INSTITUTIONAL_PROFILE_ENABLED` independentemente.

## Sprint final — gates pós-publicação

Institucional e pets convencionais publicados e lidos por readback administrativo. Próxima etapa: jornadas reais autorizadas com contas existentes, criação sintética reversível de perfil/pet e validação visual. Adoção completa, chat/notificações, upload seguro e sessão durável continuam fora desta publicação.

## Próximos gates live

1. Confirmar adoção solicitada/aprovada/concluída sem concorrência com contas demonstrativas.
2. Testar chat, mensagens idempotentes e não lidas.
3. Completar seed quando o limite 429 permitir, sem apagar registros existentes.
4. Validar quiz e Match com dados reais.
5. Executar recuperação de senha, upload e sessão durável separadamente.
## Acompanhamento após a publicação acadêmica

Os próximos trabalhos estão nas cinco changes ativas, com a classificação
e os critérios pendentes no [histórico do OpenSpec](openspec-history.md).
A conclusão da adoção depende de prova de integridade sob concorrência.
O upload no cadastro, as fotos remotas no Xano e a atualização automática
das solicitações entre sessões permanecem pendentes.
