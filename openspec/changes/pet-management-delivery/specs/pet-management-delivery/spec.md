## Purpose

NGOs manage owned pets and the catalog uses paged discovery.

## ADDED Requirements

### Requirement: Owned pet management and paged discovery
Pets SHALL pertencer a uma ONG identificada pelo token. Catálogo SHALL filtrar
somente disponíveis, combinar critérios e limitar páginas a 20 itens, com ordem
estável. Administração SHALL rejeitar outra ONG e adotantes. Arquivamento SHALL
preservar histórico; ADOTADO SHALL não ser definido pela edição comum.

#### Scenario: Owner spoofing
- **WHEN** usuário fornece ID de proprietário ou tenta editar animal de terceiro
- **THEN** esse input não concede autorização no backend
