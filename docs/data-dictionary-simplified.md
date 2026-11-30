# Dicionario de dados simplificado (candidato local)

Status: modelos e contratos preparados localmente em 27/11/2026; nenhum recurso
foi criado, migrado ou publicado no Xano nesta etapa.

## ngo_public_profile

| Campo | Tipo | Regra | Visibilidade |
|---|---|---|---|
| id | integer | PK | interno |
| owner_id | integer FK user.id, unico | uma linha institucional por ONG | interno; derivado do token nas escritas |
| name, description, city, uf | texto | limites e normalizacao no servidor | publico somente quando published |
| public_phone, public_email | texto nullable | contato voluntariamente informado | publico somente quando published |
| published | boolean | publicacao explicita | diretorio |
| created_at, updated_at | timestamp | servidor | `updated_at` descreve a ultima gravacao, nao e controle de concorrencia |

Dados de cadastro, CNPJ/documentos, endereco privado, senha, tokens e campos de
`user` nao pertencem a esta projecao.

## pet (modelo fisico candidato)

| Grupo | Campos | Regras |
|---|---|---|
| Identidade | id, owner_id, created_at, updated_at | owner FK user.id; nunca aceito do cliente |
| Descritivo | name, species, breed, sex, age_months, age_range, size, weight_kg, color, description, personality, energy_level, suitable_home_types | allowlist e validacao de dominio no backend |
| Bem-estar | compatible_children, compatible_animals, vaccinated, neutered, dewormed, special_needs, special_needs_description | valores desconhecidos permanecem nulos/desconhecidos |
| Localizacao | city, uf | publica conforme projecao do pet |
| Estado critico | status | novo registro nasce PAUSADO; fora do PATCH de informacoes comuns |
| Fotos | photo_ids (candidato) | upload remoto nao implementado; nao guardar URLs arbitrarias como prova de upload seguro |

`pet_revision` e `ngo_public_revision` sao legadas e permanecem sem exclusao ou
dual-write. A mudanca da fonte de leitura exige backfill aditivo autorizado e corte
coordenado. Nao manter as revisoes antigas como segunda fonte de verdade apos o
corte; durante a transicao, leitores legados permanecem apontados para o legado.

## Estado remoto confirmado — 27/11/2026

A tabela `ngo_public_profile` foi criada no workspace 151970/v1 com ID 918801. Reexportação administrativa confirmou `owner_id` referenciado ao user, índice único em `owner_id`, campos públicos, `published`, timestamps e índice composto de publicação/localização. A contagem remota consultada foi zero. Nenhum dado foi migrado e os endpoints publicados permanecem no modelo legado.

## Relacionamentos

```mermaid
erDiagram
  USER ||--o| NGO_PUBLIC_PROFILE : owns
  USER ||--o{ PET : owns
  USER ||--o| QUIZ_RESPONSE : answers
  PET ||--o{ ADOPTION_REQUEST : receives
  USER ||--o{ ADOPTION_REQUEST : submits
  ADOPTION_REQUEST ||--o{ MESSAGE : relates
```

O diagrama e conceitual/fisico proposto, nao um retrato do schema publicado.
