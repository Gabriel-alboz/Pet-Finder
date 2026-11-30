# Proposal

## Why

O produto só possui autenticação e leitura privada de perfil no backend; os demais
domínios ainda não são operacionais. Finalizar incrementalmente sem confundir código
local, implantação aprovada e evidência funcional.

## What Changes

- Permitir conversa por pet antes da solicitação, preservando o histórico e o
  acesso pela solicitação.

- Preparar a demonstração com inventário completo dos próprios pets antes do
  seed e manter credenciais demonstrativas em arquivos locais ignorados.

- Simplificar localmente os modelos de escrita: perfil institucional com uma linha por ONG e atributos comuns do pet mutaveis; estados criticos permanecem separados.
- Encerrar a proposta de endpoints-canario e preparar transicao aditiva, sem alteracoes remotas.

- Auditar e registrar os requisitos e dependências remotas.
- Preparar leitura de perfil com proteção por identidade e ativação após validação manual.
- Preparar atualização seletiva de perfil para aprovação remota.
- Implementar algoritmo determinístico de compatibilidade e regras de domínio testáveis.
- Evoluir pets, organizações, quiz, solicitações, chat, notificações e dashboards por lotes.
- Preservar as telas, navegação Reflex, Design System e trabalhos locais.

## Capabilities

### New Capabilities
- `product-completion`: finalização incremental, compatibilidade explicável e operação privada.

### Modified Capabilities
Nenhuma especificação principal consolidada existente; preservar mudanças anteriores.

## Impact

Python/Reflex, serviços Xano, XanoScripts locais, testes, documentação e snapshots.
Escritas remotas, testes com dados reais e arquitetura de sessão durável exigem
autorização específica. Não publicar, fazer commit ou push automaticamente.
