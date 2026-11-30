# Histórico do OpenSpec

Em 30/11/2026, foram revisadas as 13 changes ativas da versão acadêmica
publicada em `d09ee1a`. O OpenSpec 1.13.2 sincronizou seis deltas com
`openspec/specs/` e arquivou oito changes. Propostas, designs, tarefas e
deltas históricos permanecem nos respectivos diretórios sob
`openspec/changes/archive/`.

## Concluídas e arquivadas

| Change | Spec principal | Evidência e escopo |
|---|---|---|
| `formalize-design-system` | Sem delta | Design System documentado e referenciado pelo contexto do projeto. |
| `petfinder-home` | `petfinder-home` | Estrutura responsiva e navegação da Home, com estados para contratos indisponíveis. |
| `consolidate-project-and-chat-preview` | `chat-preview` | Navegação protegida e prévia de Chats. A versão acadêmica usa o chat integrado quando a flag está habilitada. |
| `account-settings-preview` | `account-settings-preview` | Prévia protegida e somente leitura, usada quando a integração de perfil está desabilitada. |
| `own-account-profile-read` | `own-account-profile-read` | Consulta privada e validação manual relatada em duas contas, com 23 aprovações. As garantias mais amplas de identidade e sessão continuam na change correspondente. |
| `pet-chat-delivery` | `pet-chat-delivery` | Contrato publicado com readback, reutilização em chamadas simultâneas, troca e persistência de mensagens, isolamento e chegada automática confirmada no navegador. |
| `demo-data-delivery` | `demo-data-delivery` | Inventário de 38 pets, 29 disponíveis, e login confirmado em cinco ONGs e dois adotantes demonstrativos. |
| `project-release-delivery` | Sem delta | Entrega em `origin/main` no commit `d09ee1a`, com 342 testes, quatro compilações Reflex e 13 validações strict. |

## Ativas

| Change | Classificação | Critério pendente |
|---|---|---|
| `adoption-request-delivery` | Parcialmente concluída | Confirmar atualização automática entre sessões. A conclusão definitiva depende da garantia de atomicidade registrada em `complete-pet-finder`. |
| `complete-pet-finder` | Parcialmente concluída | Comprovar integridade concorrente e concluir os demais critérios transversais de integração, segurança, sessão e recuperação. |
| `identity-and-authentication` | Parcialmente concluída | Comprovar o ciclo de identidade completo, incluindo unicidade, revogação após logout e sessão durável. |
| `pet-management-delivery` | Parcialmente concluída | O gerenciamento está implementado. A tarefa de verificação completa no navegador permanece aberta. |
| `pet-photo-delivery` | Parcialmente concluída | Validar upload durante o cadastro e completar cobertura e persistência no Xano. A edição local e a exibição após reinício já foram verificadas. |

Os escopos entregues de chat e dados demonstrativos já estavam separados
em changes próprias. Os cinco escopos ativos preservam seus deltas e
critérios pendentes.
