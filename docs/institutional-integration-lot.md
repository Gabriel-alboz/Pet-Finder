# Lote institucional convencional — preparação 27/11/2026

Status: tabela remota criada no workspace 151970/v1; endpoints não publicados; nenhuma migração executada.

## Recursos remotos existentes

| Recurso | ID | Estado |
|---|---:|---|
| Workspace | 151970 | Presente, branch v1 |
| ngo_public_revision | 918440 | Presente, legado, sem registros encontrados pelo endpoint de contagem |
| pet | 918407 | Presente, fonte publicada ainda dependente da migração de pets |
| Organizations | 441647 | Presente |
| GET organizations | 4139043 | Publicado, continua legado |
| GET organizations/{ngo_id} | 4139044 | Publicado, continua legado |
| GET ngo/public-profile | 4139045 | Publicado, continua legado |
| GET organizations/{ngo_id}/pets | 4139046 | Publicado, continua legado |

## Recurso criado nesta execução

| Recurso | ID | Verificação |
|---|---:|---|
| ngo_public_profile | 918801 | Criada em v1; schema completo, owner_id referenciado ao user e índice único owner_id confirmados por reexportação; contagem 0 |

Nenhuma tabela existente foi excluída ou modificada. A tabela institucional criada está vazia. Não houve backfill.

## Lote futuro de endpoints

Não publicar nesta execução.

| Ordem | Método/rota | Tipo | Dependência | Estado |
|---:|---|---|---|---|
| 1 | GET ngo/public-profile | Novo/atualização de 4139045 | owner_id = auth.id, tabela nova | candidato |
| 2 | PUT ngo/public-profile | Novo | tabela nova, índice único owner_id | candidato |
| 3 | GET organizations | Atualização de 4139043 | tabela nova; pets continuam na fonte publicada até migração | candidato |
| 4 | GET organizations/{ngo_id} | Atualização de 4139044 | tabela nova + fonte de pets publicada | candidato |
| 5 | GET organizations/{ngo_id}/pets | Atualização de 4139046 | tabela nova publicadora + pet_revision/published pets | candidato |

## Compatibilidade de pets

Os leitores institucionais dependentes da disponibilidade deverão continuar consultando a fonte publicada de pets existente até que a migração convencional de pets seja autorizada. Não haverá gravação dupla.

## Estratégia de reversão

Preservar definições existentes 4139043–4139046 e retornar os leitores ao `ngo_public_revision`/`pet_revision` caso a integração convencional falhe. Manter a tabela `ngo_public_profile` vazia ou reconciliada; não excluir tabelas nem dados.

## Ativação independente

Criar a flag `PETFINDER_INSTITUTIONAL_PROFILE_ENABLED`, desligada por padrão. Separar a escritora `PETFINDER_ORGANIZATION_WRITE_ENABLED`. Não ativar `PETFINDER_CONVENTIONAL_DATA_MODEL` por essa integração.

## Próxima autorização

Aguardam autorização separada: publicação dos endpoints, testes live, backfill (não necessário atualmente por contagem zero), atualização dos leitores publicados e ativação do preset institucional.

## Estado publicado — 27/11/2026

Os cinco endpoints convencionais foram publicados em 151970/v1: GET próprio 4139045, PUT próprio novo, diretório 4139043, detalhe 4139044 e pets associados 4139046. Readback administrativo confirmou `ngo_public_profile` e os cinco recursos. Teste live negativo confirmou rotas protegidas com Bearer sintético inválido. Nenhum perfil foi criado nesta validação.
