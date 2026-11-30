# Tasks

As entregas por responsabilidade foram desdobradas nas changes `adoption-request-delivery`, `pet-chat-delivery`, `pet-photo-delivery`, `pet-management-delivery`, `demo-data-delivery` e `project-release-delivery`. Os itens abaixo preservam o contexto e os marcos transversais.

## 1. Auditoria e preservação
- [x] 1.1 Registrar inventário remoto somente leitura e trabalhos locais em docs/execution-plan.md; verificar snapshot.
- [x] 1.2 Concluir matriz manual de perfil das duas contas; exigir tabela sanitizada aprovada.

## 2. Perfil e autenticação
- [x] 2.17 Registrar os relatos 14/14 e B/C 22/0/13; liberar somente flags locais elegíveis, separar descoberta avançada, leitura própria e escrita; revisar UI/sessão sem repetir chamadas reais.
- [x] 2.18 Endurecer gerações e carregamento do formulário de perfil antes da liberação local; preservar erros/privacidade e verificar offline.
- [x] 2.1 Implementar cliente privado de leitura e testes de identidade/erros sem HTTP live.
- [x] 2.2 Preparar UI Reflex protegida e carregar somente após ativação; testar e compilar.
- [x] 2.3 Preparar atualização de perfil local, validar XanoScript e apresentar lote seletivo.
- [x] 2.4 Publicar lote de perfil após autorização, testar escrita com contas autorizadas e integrar edição.
- [ ] 2.5 Decidir sessão durável HttpOnly/armazenamento compartilhado e recuperação real de senha; testar antes de ativar.
- [x] 2.6 Remover senhas de cadastro do estado público, alinhar política ASCII e adicionar testes offline de ambos os cadastros.

- [x] 2.7 Registrar matriz manual 23/23 relatada pelo responsavel e ativar leitura de perfil apos revisao e regressao offline.
- [x] 2.8 Publicar seletivamente PATCH 4138794 autorizado, preservar backup e confirmar GET/schema/outros endpoints inalterados; testes reais de escrita pendentes.
- [x] 2.9 Preparar script manual reversível de perfil, sem efeitos ao importar, com confirmações ocultas e regressões offline; não executar escrita.
- [x] 2.10 Bloquear headers de entrada na serialização de estados/eventos do navegador por extensão local suportada; testar hidratação, deltas, encadeamento, pacotes Socket.IO e preservação dos valores no servidor com dados sintéticos.
- [x] 2.11 Diagnosticar a interrupção genérica do teste manual de perfil com etapas/categorias/status e estados de escrita/restauração; oferecer modo padrão somente leitura e regressões offline sem executar Xano.
- [x] 2.12 Auditar PATCH ONG somente por leitura administrativa e distinguir rejeição HTTP, originais observados e restauração; adicionar recuperação por consulta sem alterar o processo aberto ou executar escrita real.
- [x] 2.13 Preparar correção mínima dos opcionais, matriz omitido/null/vazio e retenção CLI de pendência; validar offline sem escrita real. Publicação segue reconciliação manual obrigatória e tarefa 2.4 pendente.
- [x] 2.14 Após reconciliação confirmada, publicar somente três declarações opcionais no PATCH 4138794, conferir schema nativo e demais endpoints, preservar backups/hashes e validar regressões sem escrever usuários.
- [x] 2.15 Preparar candidata local de rejeição de chaves desconhecidas na entrada bruta, validar sintaxe e testes sem publicar ou declarar suporte runtime comprovado.
- [x] 2.16 Registrar validação parcial relatada das duas contas, publicar seletivamente o guard bruto autorizado e preparar matriz negativa independente com confirmação por caso, isolamento e retenção de originais; não ativar edição sem teste final.

## 3. Domínio e catálogo
- [x] 3.16 Bloquear repetição de gravação ambígua de pet, preservar formulário e exigir reconciliação explícita com animal próprio; não liberar escritores B.
- [x] 3.17 Preparar teste manual de primeiro quiz com confirmação explícita de criação/retenção, ausência relida antes do único PUT, sem exclusão/restauração fictícia.
- [x] 3.15 Consolidar procedimento PowerShell das quatro URLs com matriz B/C existente, resumo sanitizado e código de saída coerente; não executar leitura funcional nem inferir cobertura sem dados.
- [x] 3.1 Implementar compatibilidade determinística, cobertura e impedimentos com testes e documentação.
- [x] 3.2 Implementar regras de transição/propriedade de adoção com testes; distinguir regras locais de transação remota.
- [ ] 3.3 Preparar tabelas/APIs pets/imagens/ONGs, validar e apresentar lote de aprovação.
- [ ] 3.4 Após publicação aprovada, integrar gestão ONG, filtros, paginação, detalhes e uploads; testes isolados e live autorizados.
- [ ] 3.5 Implementar quiz por etapas, persistência idempotente e resultados reais após contratos publicados; testes e compile.
- [x] 3.6 Preparar wizard/serviço de quiz sob flag, schema e GET/PUT candidatos; verificar sintaxe, mocks de salvar/recarregar e compile sem declarar publicação.
- [x] 3.8 Preparar cliente e UI de catálogo/detalhes, filtros, paginação e comparação com quiz da própria sessão sob flag desativada; testar sem HTTP live.

- [x] 3.7 Implementar sanitizacao local real de imagens e regressao; upload remoto permanece bloqueado.
- [x] 3.9 Publicar seletivamente schemas e leituras seguras B e persistência C autorizados; preservar manifestos/hashes e confirmar definições por leitura administrativa, sem testes funcionais de escrita.
- [x] 3.10 Implementar editor ONG local de pets, perfil institucional opt-in e dashboard sob flags; testes offline e compilação não equivalem a ativação operacional.
- [x] 3.11 Publicar somente tabela/grupo e quatro leituras institucionais B, confirmar IDs, projeções e recursos anteriores; manter PUT bloqueado e diretório sob flag até validação funcional.
- [x] 3.12 Preparar Home do adotante com cards reais da primeira página e quiz próprio opcional, cobertura/impedimentos e proteção contra respostas obsoletas; testar e compilar sem declarar ranking global.
- [x] 3.13 Preparar matriz manual B/C somente leitura com credenciais ocultas, escopo limitado, headers, permissões e cobertura explícita; testar offline sem executar contas reais.
- [x] 3.14 Separar ativação de leitura do quiz da gravação, reutilizar Home/cliente/estado e testar modo somente leitura sem ativar flags reais.

## 4. Adoção, comunicação e finalização
- [ ] 4.1 Preparar e aprovar lote adoção com unicidade/transações; testar concorrência e propriedade.
- [ ] 4.2 Integrar solicitações, transições e histórico com testes e documentação.
- [ ] 4.3 Preparar e aprovar lote chat/notificações com participantes, paginação e leitura; testar isolamento.
- [ ] 4.4 Integrar chat, polling limitado e notificações/dashboard reais; testes e compile.
- [ ] 4.5 Executar jornadas completas autorizadas, revisão de segurança e roteiro acadêmico; registrar evidências reais.
- [x] 4.6 Atualizar README/status e relatório persistente com testes, limitações, Git e próximas ações.
- [x] 4.7 Implementar políticas locais de participantes/remetente e destinatário de notificações, com testes, sem declarar chat/entrega operacional.

- [x] 4.8 Preparar candidatas de revisoes imutaveis B/D e testes locais de disputa; validacao de concorrencia Xano pendente.
- [x] 4.9 Implementar cliente e UI locais de solicitações/transições com revisão esperada e confirmação, sob flag desativada; testar erros e permissões offline.
- [x] 4.10 Implementar schemas/APIs candidatos, clientes e UI de chat/notificações sob flag, com testes de conteúdo, sessão e reconciliação de envio; não publicar E.
- [x] 4.11 Corrigir preservação da intenção de mensagem após timeout, edição de rascunho e troca de conversa; testar sem chamadas remotas.

## 5. Simplificacao arquitetural local
- [x] 5.1 Preparar ngo_public_profile mutavel e endpoints candidatos de leitura, atualizacao e publicacao; sem publicar.
- [x] 5.2 Usar pet como fonte proposta de atributos comuns; separar PATCH comum dos estados criticos e evitar dual-write.
- [x] 5.3 Mapear compatibilidade dos GETs publicados, backfill aditivo e reversao.
- [x] 5.4 Atualizar modelo, dicionario, APIs, requisitos, arquitetura, seguranca, testes e documentacao.
- [ ] 5.5 Verificar primitiva atomica Xano antes de liberar disponibilidade ou conclusao de adocao.
