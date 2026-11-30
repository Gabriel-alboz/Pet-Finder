# Pet Finder

## Guia de uso

O manual ilustrado reúne os passos para adotantes e ONGs na versão acadêmica.
Consulte o [guia em Markdown](docs/guia-de-uso.md) ou baixe o
[Guia de Uso em PDF](docs/Guia_de_Uso_Pet_Finder.pdf).

## Versão acadêmica para apresentação

O [histórico do OpenSpec](docs/openspec-history.md) registra as oito changes
arquivadas, as seis especificações principais sincronizadas e os cinco
escopos ativos.

O ambiente de demonstração tem **38 pets, 29 disponíveis**, cinco ONGs e dois
adotantes demonstrativos com login confirmado. O navegador foi usado para
validar o chat antes e depois da solicitação, o envio de solicitações, a
aprovação, a recusa, o cancelamento e a edição de fotos locais. O histórico
do chat fica no Xano. O último ciclo registrou 342 testes offline, quatro
compilações Reflex e 13 validações OpenSpec strict.

```powershell
. .\scripts\local_photo_validation.ps1
.venv\Scripts\reflex.exe run --env prod --single-port 2>&1 | Tee-Object -FilePath (Join-Path $env:TEMP 'petfinder-reflex.log')
```

A conclusão da adoção permanece bloqueada no frontend e no backend. O upload
durante o cadastro, o armazenamento de imagens no Xano e a atualização
automática de solicitações entre sessões permanecem pendentes de validação.
As imagens locais dependem do disco do servidor Reflex. Os acessos e
snapshots privados ficam fora da distribuição. Os poucos arquivos de
`backups/` versionados são fontes e fixtures de contrato usadas pelos testes.

O preset local habilita conversa sobre um pet disponível antes da
solicitação. As mensagens e os recibos ficam no Xano. O preset opcional
`scripts/local_photo_validation.ps1` armazena fotos em disco na instalação
Reflex que executa o upload. Veja os testes e as pendências de entrega no
[status do projeto](docs/project-status.md).

A execução local usa o preset em `scripts/local_validated_features.ps1`.
O [guia de demonstração](docs/demo-guide.md) traz o procedimento de inventário e
seed. Os resultados de acesso desta rodada ficam no arquivo local
`ACESSOS_DEMONSTRACAO.md`, ignorado pelo Git.

## Evidência atual da apresentação

O responsável confirmou a listagem de pets da ONG, a disponibilização de um
animal no catálogo e o resultado do quiz. Uma alternativa de fotos em disco
local está preparada para teste, mas a validação na interface e após reinício
ainda está pendente; não é armazenamento Xano nem de produção. A sondagem Xano
retornou acesso negado. `GET /requests` ainda retornou HTTP 500 após correção de alias;
chat e isolamento entre duas ONGs ainda aguardam validação. Ver
[registro de progresso](docs/finalization-progress.md).

## Simplificacao arquitetural em andamento (27/11/2026)

Decisao aprovada conceitualmente: ngo_public_profile convencional e atributos
comuns do pet mutaveis; atualizacao comum do perfil usa ultima gravacao prevalece.
Estados criticos de disponibilidade/adocao permanecem separados. O schema
ngo_public_profile e aditivo, local e nao publicado. Os GETs atuais ainda consultam
revisoes, portanto nenhuma migracao ou nova escrita esta operacional.
Veja docs/simplified-data-model.md e a decisao registrada no OpenSpec.

Aplicação de adoção responsável para ADOTANTES e ONGs em **Python, Reflex 0.9.12 e Xano**.
O projeto ainda não está funcionalmente finalizado.

## Estado atual — 27/11/2026

- Login e cadastro existentes preservados; perfil privado integrado, com identidade pelo token.
- Edições e restaurações das duas contas aprovadas pelo responsável. Matriz final de campos extras:
  14/14, dois controles HTTP 200 e doze rejeições HTTP 400, encerramento seguro.
- B/C: 22 chamadas de leitura sem reprovação, com 13 lacunas de cobertura.
  Ausência de registros não comprova detalhes, filtros, paginação ou isolamento completo.
- Preset local libera edição do perfil, primeiro bloco de catálogo/diretório, dashboard,
  consultas próprias de pets/institucional e leitura do quiz. Detalhes, filtros avançados,
  próximos blocos e escritas B/C/D/E permanecem bloqueados.
- Editor de pets, perfil institucional opt-in, quiz/match, adoções, chat e notificações
  têm implementações locais. Isso não significa publicação ou operação real dos escritores.
- Upload sanitiza imagens localmente; armazenamento remoto seguro não está liberado.
- Token privado no backend, logout e guardas ativos. Sessão persistente, Mantenha-me conectado
  e recuperação real de senha dependem das decisões documentadas; nenhum e-mail é simulado.

Evidências manuais são relatos do responsável, limitados às contas/respostas observadas.
Não constituem garantia global de ausência de dados pessoais em textos livres.
Nesta execução o agente não fez chamadas funcionais, publicações ou escritas remotas.

## Executar localmente no Windows

Com o ambiente existente preparado conforme AGENTS.md:

```powershell
. .\scripts\local_validated_features.ps1
.venv\Scripts\reflex.exe run --env prod --single-port 2>&1 | Tee-Object -FilePath (Join-Path $env:TEMP 'petfinder-reflex.log')
```

O preset configura URLs públicas e flags somente no processo PowerShell. Não contém credenciais,
não executa HTTP, não inicia servidor nem faz deploy. Reinicie manualmente o servidor local
para carregar alterações; não inicie outra instância na mesma porta. Leia a URL no terminal.
Login/cadastro são públicos; Home e suas seções são protegidas, com navegação desktop/mobile compartilhada.
O modo prod local não faz hot reload. A conferência visual local permanece pendente.

`.env.example` é referência, não configuração carregada automaticamente.
Para instalação em ambiente novo, siga a skill setup-python-env, sem recriar este projeto.
Dependências estão em requirements.txt. Nunca colocar Bearer em cookie Reflex, localStorage,
frontend, logs ou arquivos versionados. Credenciais de contas são informadas somente localmente.

## Testar

```powershell
powershell -NoProfile -File scripts/run_offline_checks.ps1
```

Resultado executado: **304 testes Python aprovados**, preservados os 287 anteriores;
sete OpenSpec estritos; quatro compilações Reflex aprovadas (flags desligadas, ligadas,
quiz somente leitura e preset local); git diff --check aprovado.
Nenhum XanoScript foi alterado nesta execução; não houve nova validação oficial remota de fonte inalterada.
Testes offline e compilação não comprovam concorrência Xano ou jornada real.

## Flags locais

| Flag no preset | Valor | Limite |
|---|---|---|
| PETFINDER_PROFILE_READ_ENABLED / PETFINDER_PROFILE_WRITE_ENABLED | 1 / 1 | Própria conta; campos imutáveis protegidos |
| PETFINDER_CATALOG_ENABLED / PETFINDER_ORGANIZATIONS_ENABLED | 1 / 1 | Primeiro bloco sem filtros |
| PETFINDER_DASHBOARD_ENABLED | 1 | Indicadores e dados reais, inclusive estados vazios |
| PETFINDER_QUIZ_READ_ENABLED | 1 | Sem gravação |
| PETFINDER_PET_MANAGEMENT_READ_ENABLED / PETFINDER_ORGANIZATION_READ_ENABLED | 1 / 1 | Consulta própria exclusiva ONG |
| PETFINDER_DISCOVERY_ADVANCED_ENABLED | 0 | Detalhes, filtros, próxima página aguardam cobertura |
| PETFINDER_QUIZ_ENABLED / PETFINDER_PET_MANAGEMENT_ENABLED / PETFINDER_ORGANIZATION_WRITE_ENABLED | 0 | Escrita não liberada |
| PETFINDER_ADOPTIONS_ENABLED / PETFINDER_COMMUNICATION_ENABLED | 0 | Recursos locais, ainda não publicados |

Defaults de escrita do código continuam desligados. O preset é uma liberação local explícita.

## Backend existente

Workspace 151970, branch v1, Xano Free. GET perfil 4113519 e PATCH perfil 4138794.
Pets: catálogo 4138884, detalhe 4138886, próprios 4138904, dashboard 4138947.
ONGs: diretório 4139043, detalhe 4139044, próprio 4139045, pets relacionados 4139046.
Quiz: GET 4138878 e PUT 4138879. Escrita de quiz publicada não significa aceite funcional.

Backups, hashes e manifestos preservados em backups/xano-definitions; IDs e limites
em [lotes remotos](docs/backend-batches-finalization.md). Nenhum commit, push ou deploy nesta execução.

## Atualização da transferência Codex → GitHub Copilot — 27/11/2026

- 308 testes unittest aprovados localmente após corrigir regressões do editor e dos serviços de pets.
- 13 candidatos XanoScript convencionais validados oficialmente pelo validador local: 13 válidos, 0 inválidos.
- Modelos convencional/legado separados em serviços e testes; status crítico não participa do PATCH comum.
- `PETFINDER_CONVENTIONAL_DATA_MODEL` permanece desligada; nenhum endpoint convencional foi publicado ou migrado.
- Nenhuma operação remota, commit, push ou deploy foi executado nesta transferência.

## Próximas etapas autorizáveis

1. Conferir visualmente o preset local com as contas existentes, sem repetir a matriz de edição aprovada.
2. Aprovar [B-TESTE](docs/concurrency-manual-plan.md): quatro pets PAUSADOS, até 40 revisões,
   60 chamadas e um par concorrente, duas ONGs e adotante existentes, sem DELETE.
3. Após prova nativa, autorizar escritores B e PUT institucional opt-in com teste próprio.
4. Autorizar primeiro quiz sintético retido: um PUT e até seis chamadas; não há restauração à ausência.
5. Aprovar D/E e testes sintéticos de propriedade, idempotência e concorrência.
6. Resolver validação/storage de imagens, cofre HttpOnly e entrega real de recuperação.

Não publicar operações bloqueadas nem criar registros sem autorização específica.
Índice único, teste SQLite e sintaxe isoladamente não comprovam comportamento do runtime.

## Documentação

- [Estado e evidências](docs/project-status.md), [progresso](docs/finalization-progress.md),
  [plano](docs/execution-plan.md), [roadmap](docs/roadmap.md).
- [Perfil](docs/profile-edit-validation.md), [leitura B/C](docs/domain-functional-validation.md),
  [primeiro quiz](docs/quiz-write-validation.md), [match](docs/matching.md).
- [Arquitetura](docs/architecture.md), [requisitos](docs/functional-requirements.md),
  [Design System](docs/design-system.md), [segurança pendente](docs/remaining-security-decisions.md).
- [OpenSpec complete-pet-finder](openspec/changes/complete-pet-finder/tasks.md).

Não alegar conformidade jurídica integral pela presença de medidas técnicas.

## Integração institucional remota — 27/11/2026

No workspace 151970/v1 foi criada somente a tabela aditiva `ngo_public_profile` (ID 918801), vazia e com índice único em `owner_id`. Nenhum endpoint foi publicado ou alterado; os IDs 4139043–4139046 permanecem legados. Não houve backfill, migração de pets ou gravação dupla. O lote e os bloqueios estão em `docs/institutional-integration-lot.md`.

## Sprint final — adoções e chat — 27/11/2026

Publicados Adoptions (canonical Xhkf5_4s) e Communication (canonical Kl3Pu3OX), com tabelas aditivas e endpoints convencionais. 313 testes Python aprovados. Jornada live, conclusão concorrente e seed completo continuam pendentes de validação; o seed foi limitado por 429 do plano Free. Fotos locais SVG são demonstração, não upload remoto.

## Sprint final remota — 27/11/2026

Perfil institucional convencional publicado em 151970/v1: GET/PUT próprio, diretório, detalhe e pets associados. Pets convencionais publicados: catálogo, detalhe, próprios, dashboard, cadastro, edição comum e controle isolado de disponibilidade. Readbacks administrativos e testes live negativos confirmaram recursos protegidos. Nenhuma adoção, conclusão, chat ou operação com dados reais foi executada. Nenhum commit, push ou deploy foi realizado nesta entrega.

## Entrega final — 27/11/2026

313 testes aprovados, 24 XanoScripts do lote final validados e quatro compilações Reflex aprovadas. Institucional, pets, adoções e comunicação estão publicados. Adoções/chat não têm jornada live completa comprovada. O seed demonstrativo tem modo dry-run e interrompe em 429; não foi concluído por limite do plano Free. A conta adotante utilizável e a jornada completa aguardam teste manual com credenciais demonstrativas. Nenhum commit, push ou deploy foi executado.
