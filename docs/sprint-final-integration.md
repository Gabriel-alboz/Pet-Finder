# Sprint final — adoções e chat publicados

Status em 27/11/2026: tabelas e APIs remotas criadas no workspace 151970/v1; endpoints não tiveram jornada funcional live concluída.

## Recursos publicados

| Domínio | Grupo/API | Canonical | Recursos |
|---|---|---|---|
| Adoções | Adoptions | Xhkf5_4s | POST pets/{pet_id}/requests; GET requests; PATCH requests/{request_id}; GET histórico |
| Chat | Communication | Kl3Pu3OX | conversas, mensagens, recibos de leitura, notificações |

## Tabelas aditivas

adoption_request, adoption_request_history, adoption_completed, conversation, conversation_participant, message, message_read_receipt, notification e notification_read_receipt.

Adoption_completed possui índice único em pet_id e request_id, representando uma única conclusão por pet. Adoption_request possui índice único em adopter_id/pet_id e evita solicitações duplicadas.

## Atomicidade

A conclusão usa db.transaction no candidato publicado e atualiza status da solicitação, tabela de conclusão e status efetivo do pet. Isso não substitui uma prova nativa de concorrência no Xano. Antes de considerar a conclusão aprovada para apresentação, execute duas operações concorrentes e confirme apenas uma conclusão.

## Limites

Adoções independentes podem ser criadas e aprovadas, mas conclusão, chat e isolamento exigem jornadas live autorizadas. O plano Free foi submetido a limites 429 durante o seed; não repetir o seed automaticamente sem intervalo confirmado.

## Ambiente demonstrativo

Script: scripts/seed_demo_data.py. Modo padrão dry-run. Modo execute usa endpoints reais e preserva registros existentes. Credenciais ficam em `.demo-secrets.json`, ignorado pelo Git.

A demonstração usa SVG locais em assets/demo-pets/. Isso é imagem demonstrativa, não upload funcional de ONG.
