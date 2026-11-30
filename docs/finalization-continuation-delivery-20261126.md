# Continuação funcional — 26/11/2026

Projeto não finalizado. Este registro complementa a entrega anterior e distingue
implementação local, publicação de definição e validação funcional.

## Estado e preservação

Base `main`, commit `5378618`, com alterações locais anteriores preservadas.
Matriz manual GET de perfil: 23/23 aprovadas, relatadas pelo responsável, limitadas
às duas contas e respostas observadas. GET 4113519 permanece ativo no frontend.
PATCH 4138794 foi preservado; edição continua desativada até teste manual.
Não houve commit, push, deploy frontend ou escrita de registros de negócio.

## Publicações seletivas autorizadas B/C

| Domínio | Recurso | ID |
|---|---|---|
| C | quiz_response | 918406 |
| C | Grupo Quiz | 441639 |
| C | GET quiz | 4138878 |
| C | PUT quiz | 4138879 |
| B | pet | 918407 |
| B | pet_revision, UNIQUE(pet_id, revision) | 918408 |
| B | Grupo Pets | 441640 |
| B | GET pets | 4138884 |
| B | GET pets/{pet_id} | 4138886 |
| B | GET ngo/pets | 4138904 |
| B | GET ngo/dashboard | 4138947 |
| B | ngo_public_revision | 918440 |
| B | Grupo Organizations | 441647 |
| B | GET organizations | 4139043 |
| B | GET organizations/{ngo_id} | 4139044 |
| B | GET ngo/public-profile | 4139045 |
| B | GET organizations/{ngo_id}/pets | 4139046 |

Todos esses recursos tiveram definição conferida administrativamente. Isso não
comprova respostas funcionais, integridade sob concorrência ou testes com dados.
Os três GETs de pets receberam projeção explícita em atualização seletiva; campos
extras armazenados não ampliam a resposta. Detalhe deixa de carregar solicitações.
Autenticação, perfil, schema user e demais recursos anteriores foram preservados.

Backups com candidatas, publicados, manifesto, hashes e reversão, sem registros:

- `backups/xano-definitions/20261126T153802Z-batch-c-quiz`.
- `backups/xano-definitions/20261126T155742Z-batch-b-read`.
- `backups/xano-definitions/20261126T170816Z-batch-b-dashboard`.
- `backups/xano-definitions/20261126T180530Z-batch-b-projections`.
- Institucional: `20261126T181121Z-batch-b-organizations-read/manifest.json` confirma
  publicação e preservação dos recursos anteriores. Fonte inicial, schema nativo e
  reconciliação de default/predicado booleano preservados. Nenhum recurso repetido.

## Implementação local efetiva

- Perfil: script manual reversível, confirmação oculta antes de cada escrita,
  credenciais/originais somente em memória, identidade, isolamento, drift,
  restauração e teste separado de campo extra. Importar não autentica nem faz HTTP.
- ONG: editor de pets canônicos, disponibilidade/arquivo, revisão esperada,
  autorização por papel, preservação de formulário após falha e listagem paginada.
  Upload remoto não implementado; não há botão que simule envio.
- Catálogo: filtros combinados inclusive convivência, seletores em português,
  detalhes físicos/comportamentais/saúde e compatibilidade explicável, cobertura e
  impedimentos. Busca direta não depende de quiz. Ranking ordena somente a página;
  ranking global no backend continua pendente.
- Institucional: formulário opt-in separado do cadastro privado; diretório com
  cursor, nome/cidade/UF/disponibilidade e pets disponíveis relacionados. Bloco
  filtrado vazio permite continuar sem total fictício. Sem cópia automática de user.
- D: modelo agregado/revisões, índice de roteamento, quatro APIs candidatas,
  serviço Python, solicitações, confirmação das transições, histórico e interface.
  Aprovar não conclui adoção. Notificações derivadas são parte da transação proposta.
- E: seis tabelas e nove APIs candidatas; clientes e interfaces de conversas,
  envio preparado para API sem conversas fictícias, histórico com cursores, janela limitada, envio com UUID
  reutilizado após timeout, recibos monotônicos, contadores e notificações lidas.
  Atualização manual limitada; não há polling em segundo plano que consuma o Free.
- Dashboard: cinco indicadores de pets lidos da API, desconhecido não vira zero.
  Home do adotante consulta até seis cards da primeira página real e, opcionalmente,
  quiz salvo da própria sessão. Exibe cobertura/impedimentos, sem ranking global.
  Indicadores de solicitações e jornadas completas ainda dependem de D/E.
- Sessão: limpeza direta dos estados no servidor no login/logout, descarte de
  respostas de outra sessão, redirecionamento por expiração e token somente privado.

Código novo em `Pet_Finder/{adoptions,communication,organizations,dashboard,
pet_management,pet_controls,catalog}.py`, serviços correspondentes e `domain/`.
Candidatas/generadores em `staging/` e `scripts/build_*_candidates.py`.
Todos os arquivos novos e modificados aparecem em `git status --short`; não foram
adicionados ao índice ou commitados nesta continuação.

## Testes e limites de evidência

Última checagem integrada executada: **197 testes Python aprovados, zero reprovados**,
preservando os 139 anteriores; sete mudanças OpenSpec estritas aprovadas; compilação
Reflex com flags desligadas e ligadas aprovada; `git diff --check` aprovado.
Validação XanoScript: 35 arquivos em `xano/` e 35 em `staging/`, todos válidos
sintaticamente. Não houve inspeção visual nem validação ponta a ponta nesta execução.

Regressões cobrem máscara/documentos/telefone, allowlists, identidade e expiração,
troca de sessão na árvore Reflex, permissões, revisão obsoleta, disputas de edição e
conclusão em modelo SQLite, limites de crescimento, paginação/cursor, envio ambíguo,
projeções públicas e defaults exportados. SQLite não prova isolamento do Xano.

## Impedimentos e autorização necessária

1. **Perfil:** responsável executar script abaixo e fornecer resultado sanitizado.
   Não ativar edição antes disso. Campo extra ignorado pelo servidor é reprovação
   do teste de rejeição, não motivo para falsear o resultado ou alterar PATCH sozinho.
2. **Mutações B/D/institucional:** precisam de prova nativa de unicidade/rollback,
   falhas parciais e concorrência com registros sintéticos especificamente autorizados.
   Não publicar operações inseguras para conseguir testá-las. Ver plano de rascunho
   administrativo em `concurrency-manual-plan.md`; a disponibilidade precisa ser provada.
3. **C:** PUT publicado, mas nenhum quiz foi salvo por este agente. Escrita sintética,
   recarga, atualização, isolamento e ONG rejeitada precisam de autorização específica.
4. **D/E:** publicação não autorizada; dependência conjunta de notification/revisões
   deve ser revisada antes de liberar mutações e respectivas transações.
5. **Imagens:** sanitizador Pillow local existe; falta validar armazenamento e impedir
   upload direto que contorne a sanitização no limite de confiança Xano. Não considerar
   extensão/MIME como validação de conteúdo. Segredo compartilhado/configuração ou
   recurso nativo equivalente requer revisão/aprovação, não disponível por suposição.
6. **Sessão persistente:** arquitetura HttpOnly/cofre compartilhado protegido e
   revogação precisam de decisão aprovada. Não colocar Bearer no estado público,
   Cookie JavaScript ou localStorage. Logout atual não revoga o Bearer Xano.
7. **Recuperação:** provedor de email e fluxo real seguro não confirmados; endpoints
   existentes não foram chamados nem modificados. Não simular envio. Mudanças de
   autenticação estão fora da autorização B/C.
8. **Free:** medir queries, limites efetivos e custo de snapshots/recibos/imagens;
   sem sandbox isolado. Anti-join, consultas por organização e consistência entre
   contagens exigem validação nativa. Não prometer escala ou isolamento sem evidência.

## Execução e validação manual

```powershell
& scripts/run_offline_checks.ps1
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
.venv\Scripts\python.exe -B scripts/validate_profile_edit_manual.py
```

O segundo comando de Python é interativo: só executá-lo no terminal local, com as
duas contas existentes. Antes de cada alteração, exige consentimento oculto; nunca
colocar credenciais em argumentos/env/arquivos. Compartilhar somente categorias de
resultado e caminhos seguros; manter o processo aberto se a restauração falhar.

Para executar Reflex localmente, definir URLs públicas de `.env.example` no processo
PowerShell e usar `.venv\Scripts\reflex.exe run --env prod --single-port`.
O arquivo de exemplo não é um mecanismo automático de configuração. Flags novas
continuam 0; não ativar escritores/publicações por conveniência de demonstração.

Próxima rodada funcional: leitura do catálogo/diretório/dashboard com ambas as
contas, detalhes próprios/indisponíveis, headers, autorização de ONG e sessão.
Se vazios, comprova somente estrutura vazia; filtros, galeria e jornadas precisam
de dados sintéticos autorizados. Depois testar C e concorrência B/D conforme plano,
publicar mutações seguras e só então ativar as funcionalidades validadas.
