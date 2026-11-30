## Purpose

Pet images use ownership checks and validated storage.

## ADDED Requirements

### Requirement: Validated pet photos
Fotos SHALL ser decodificadas no servidor, limitadas a 5 MiB e 16 megapixels,
aceitas somente em JPEG/PNG/WebP estáticos e reencodificadas sem metadados.
Nome, extensão e MIME fornecidos pelo cliente SHALL não conceder aceitação.
Persistência e acesso SHALL exigir propriedade no Xano antes de ativar upload.

#### Scenario: Spoofed or malformed image
- **WHEN** arquivo não é uma imagem suportada, está truncado, animado ou excede limites
- **THEN** ele é rejeitado sem publicação e sem registrar seus bytes ou metadados
