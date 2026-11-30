# Modelo relacional simplificado — candidato local

Status: aprovado conceitualmente em 27/11/2026. Em 27/11/2026 foi criada remotamente somente a tabela `ngo_public_profile` 918801 em 151970/v1; endpoints não publicados e backfill não executado.

```mermaid
erDiagram
    USER ||--o| NGO_PUBLIC_PROFILE : owns
    USER ||--o{ PET : owns
    USER ||--o| QUIZ_RESPONSE : answers
    PET ||--o{ ADOPTION_REQUEST : receives
    USER ||--o{ ADOPTION_REQUEST : submits
    ADOPTION_REQUEST ||--o| CONVERSATION : may_start
    CONVERSATION ||--o{ MESSAGE : contains
    USER ||--o{ CONVERSATION_PARTICIPANT : participates
    USER ||--o{ NOTIFICATION : receives
```

## Transitional mapping

| Existing resource | Role during transition | Proposed role |
|---|---|---|
| pet 918407 | Published root/owner row | Mutable canonical pet with typed fields |
| pet_revision 918408 | Current source consumed by published GETs and local B/D candidates | Retain untouched as historical/rollback data; no dual-write |
| ngo_public_revision 918440 | Current public directory source | Retain untouched; copy only after explicit consent and authorized backfill |
| ngo_public_profile | Does not exist remotely | New one-row-per-ONG profile, unique owner_id |
| quiz_response 918406 | Existing canonical quiz answers | Reuse GET/PUT 4138878/4138879 |

No data is copied automatically. Backfill requires separate authorization, sanitized counts, owner mapping, opt-in consent and verification. Do not start new writers until readers are switched as one selective release; otherwise two sources compete. Rollback disables new routes and restores old projections; new rows remain intact.

## Candidate API contract (not published)

| Method/path | Purpose | Security boundary |
|---|---|---|
| PUT ngo/public-profile | Create/update public fields and explicit publication state | ONG identity from authenticated context; never accept owner_id; unique owner |
| GET ngo/public-profile | Read own publication state | ONG, authenticated identity |
| GET organizations and detail routes | Public published projection and available pets | Explicit allowlist, no private user projection |
| POST ngo/pets | Create pet, initially PAUSADO | ONG from authenticated context; strict allowlist |
| PATCH ngo/pets/{id}/details | Change common typed fields | Owner from token; exclude owner/status/adoption fields |
| PATCH ngo/pets/{id}/availability | Critical state transition | Keep disabled until atomic predicate/constraint is verified |
| GET pets, detail and own-pets | Preserve current envelopes while querying mutable pet rows | Change together during selective cutover |

Published GET 4138884, 4138886, 4138904, 4138947, 4139043–4139046 currently depend on revision tables. Preserve response envelopes where feasible, then test projections, cache headers, filters, paging, ownership and empty results. Quiz endpoints remain unchanged. No remote schema/API migration is part of this proposal.

A query-then-insert is insufficient for simultaneous first profile creation without unique owner_id. Common pet updates must update only allowlisted columns; status is omitted. Adoption completion still needs an atomic primitive and an invariant preventing two completed adoptions.
