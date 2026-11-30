## Purpose

Adoption requests retain participant authorization and the existing state rules.

## ADDED Requirements

### Requirement: Adoption ownership and transitions
O backend SHALL derivar ator do token, validar proprietário e transições; aprovação
SHALL ser diferente de conclusão. Concorrência SHALL impedir adoções duplicadas.

#### Scenario: Third party changes request
- **WHEN** usuário sem vínculo tenta alterar uma solicitação
- **THEN** a operação é rejeitada no backend
