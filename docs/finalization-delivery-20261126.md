# Entrega incremental — 26/11/2026

Registro da entrega anterior. A continuação está em
[finalization-continuation-delivery-20261126.md](finalization-continuation-delivery-20261126.md),
com publicações B/C, novos clientes/interfaces e testes adicionais.

## Resultado

Etapa 23.3.2.7 encerrada pelo relato do responsável: 23 verificações aprovadas,
zero reprovadas, limitadas às duas contas e respostas observadas. Leitura da
Etapa 23.4 revisada e ativada por padrão; edição ainda depende de teste real.
Projeto completo **não finalizado**.

## Publicação autorizada

Criado e publicado somente PATCH `/account/profile`, **4138794**, Authentication
434180, workspace 151970, branch v1. Autorização explícita no pedido desta execução.
GET 4113519 e os oito endpoints anteriores (incluindo esse GET) preservados,
assim como schema de user. Nenhuma tabela, usuário ou registro alterado.
Nenhuma chamada funcional de login/perfil ou teste de escrita foi feita pelo agente.

Snapshot sem credenciais/registros:
`backups/xano-definitions/20261126T142933Z-batch-a-profile`.
Manifesto contém assinaturas das definições, candidata, publicada e reversão.
Autenticação user, cache inativo e ausência de draft conferidos remotamente.
Exportação reformata o fonte e remove um agrupamento redundante na expressão de
UF; comparação preserva literais e não elimina agrupamentos arbitrários. Dois
testes adicionais verificam essa comparação contra o snapshot efetivo.

Reversão preparada: negar acesso somente ao novo PATCH; não aplicada. Definição
não restaura dados após futuras escritas. Procedimento de validação funcional:
[profile-edit-validation.md](profile-edit-validation.md). Requer autorização
específica para alteração/restauração nas contas e credenciais digitadas localmente.

## Implementação local deste ciclo

- Perfil: leitura real em Configurações, carregamento, erros sanitizados, máscaras,
  consentimentos somente leitura, expiração durante consulta, descarte de resposta
  obsoleta e limpeza no logout. Escrita preparada continua desativada por padrão.
- Fotos: decodificação real com Pillow 13.0.0, limites, rejeição de animação/corrupção,
  redução de dimensões e JPEG novo sem metadados, somente em memória; decodificação
  assíncrona fora do event loop. Upload/armazenamento remoto ainda não integrado.
- Concorrência: política de agregado imutável e índice único por pet/revisão;
  testes locais de disputa. Candidatas B/D em staging, sem publicação. Não há prova
  de isolamento Xano: exige teste runtime de unicidade, rollback e consultas.
- Catálogo: cliente estrito, filtros combinados, paginação, detalhes, UI responsiva,
  erros, expiração, descarte de respostas de outra sessão. Comparação da página com
  quiz da própria sessão, cobertura e impedimentos. Flag desativada até lote B.
- Documentação/OpenSpec: evidência manual, gates, plano de edição, lotes A–E,
  concorrência e distinção entre candidato local e integração real.

## Arquivos principais

Novos neste ciclo: `features.py`, `catalog.py`, serviços `images.py`/`pets.py`,
domínio `revisions.py`, publicador seletivo, gerador de candidatas B/D, tabelas
`pet_revision.xs`/`adoption_request_index.xs`, staging B/D, cinco arquivos de testes
de imagens/revisões/catálogo/cliente/comparação e documentação dos lotes/reteste.
Modificados: auth, home, profile_view, testes de perfil, flags de exemplo,
requirements, runner de checks, README, progresso/plano/status/roadmap e OpenSpec.
Arquivos do trabalho anterior foram preservados, incluindo GET local e backups.
O inventário Git completo está em `backups/local-validation/20261126-final-state.json`.

## Evidência e limites

Resultados finais exatos no inventário de validação. A suíte anterior de 110 testes
foi preservada; novos testes não fazem HTTP real nem usam credenciais reais.
Validador oficial: 35 fontes em xano, dez candidatas staging e quatro artefatos de
schemas/publicado/reversão válidos. Sintaxe não comprova comportamento runtime.
Compilação não comprova inspeção visual: repetir navegação desktop/mobile,
carregamento, expiração e logout no navegador com as duas contas existentes.

## Checklist funcional

| Área | Estado |
|---|---|
| Login/perfil GET das duas contas | HTTP 200 relatado; matriz 23/23 aprovada |
| Perfil frontend | Leitura integrada/ativa; visual manual pendente |
| Edição de conta | PATCH publicado; cliente/UI preparados, teste e flag pendentes |
| Cadastro | Preservado, regressões offline; novos testes de escrita não executados |
| Pets/concorrência | Políticas e candidatas locais; backend B/D não publicado |
| Catálogo/detalhes | Implementado local sob flag; sem integração remota B |
| ONGs públicas | Contrato de projeção/publicação ainda incompleto |
| Quiz/match | Wizard/cliente/algoritmo e comparação local; persistência C não publicada |
| Solicitações | Política e candidatas D; UI/jornada real ainda incompletas |
| Chat/notificações | Políticas locais; integração E ainda ausente |
| Dashboard real | Pendente de dados/endpoints publicados |
| Fotos | Sanitização local testada; upload remoto seguro bloqueado |
| Sessão durável/recuperação | Pendentes de decisão segura e recursos remotos confirmados |

B–E aguardam preparação restante e autorização por lote, conforme
[backend-batches-finalization.md](backend-batches-finalization.md). Não são todos
prontos para publicação. Histórico agregado e queries JSON exigem medir custos e
limites no Free; não há ambiente isolado. Sessão durável exige decisão arquitetural
conforme [session-and-recovery-decision.md](session-and-recovery-decision.md).

## Execução

Configurar `XANO_API_BASE_URL` no processo usando `.env.example` como referência
(Reflex não presume carregar esse arquivo). Não colocar segredos no repositório.

```powershell
& scripts/run_offline_checks.ps1
.venv\Scripts\reflex.exe run --env prod --single-port
```

Não habilitar escrita, catálogo ou quiz contra grupos não validados. Não executar
publicador novamente: endpoint já existe. Não houve commit, push ou deploy frontend;
branch main continua no commit 5378618 com alterações locais preservadas.
