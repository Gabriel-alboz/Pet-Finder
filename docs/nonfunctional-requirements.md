# Requisitos não funcionais

| Área | Critério verificável | Estado |
|---|---|---|
| Privacidade | Token somente backend, mensagens sanitizadas, allowlists e documentos mascarados | Testes offline; matriz final live pendente |
| Autorização | Identidade pelo token e propriedade em cada operação Xano | Perfil existente; candidatos de outros domínios não publicados |
| Sessão | HttpOnly/Secure/SameSite, rotação, revogação e store compartilhado antes de persistência | Decisão arquitetural pendente; não implementado |
| Integridade | Uma adoção concluída por animal, estados válidos e concorrência controlada | Política local testada; mecanismo remoto pendente |
| Desempenho | Filtros no backend, páginas limitadas e polling com pausa fora da seção | Pets candidato; polling ainda não implementado |
| Upload | Validar conteúdo real, tamanho/dimensões, propriedade e descarte de metadados | Não implementado; não aceitar só MIME/extensão |
| UX | Carregamento, vazio, erro, falha de rede, expiração e preservação dos formulários | Perfil/quiz preparados; inspeção visual pendente |
| Responsividade | Reflex, Design System, navegação comum, viewport 320/375/768/1440 | Compile aprovado; teste visual atual pendente |
| Operação | Backups seletivos, hashes, drift e reversão por recurso | Aplicado a definições; não é backup de registros |
| Testes | Offline separado de live; nenhuma escrita real sem escopo/limpeza aprovados | Procedimentos e fixtures sintéticas |
| Documentação | Nenhuma funcionalidade demonstrativa marcada como operacional | Registro persistente e checklists |

## RNF candidato — transição convencional

RNF-S01: validadores locais e backend devem impedir owner_id, status crítico e campos desconhecidos em escritas convencionais.
RNF-S02: a feature convencional deve ser desligada por padrão e nunca substituir autorização backend.
RNF-S03: sintaxe XanoScript válida não comprova atomicidade, privacidade, migração ou operação live.
RNF-S04: rollback deve desativar leitores convencionais sem excluir tabelas ou registros de transição.

Medidas técnicas de minimização e proteção não equivalem a certificação LGPD.
Não há promessa de SLA/escala ou serviços pagos autorizados. Não contornar o plano Free.
