# Arquitetura do Pet Finder

## Fotos — proposta local aprovada, não publicada

Alternativa local de apresentação autorizada: arquivo JPEG sanitizado com nome
aleatório e índice SQLite em `.local-pet-photos/` ignorado pelo Git. O Reflex
revalida token, tipo de conta e proprietário do pet no Xano antes de gravar;
as leituras são limitadas a pets disponíveis ou da conta. Esse diretório não é
replicado nem recuperado após perda da máquina; não usar como storage de produção.

O Reflex valida e reencodifica a imagem e emite atestação assinada vinculada ao
proprietário, pet, prazo e hash dos dados. Os candidatos Xano verificam esses
vínculos e nonce, e separam metadados de foto do pet. A sondagem sintética no
depurador retornou acesso negado; a cadeia de bytes e a persistência não foram
comprovadas. A flag de fotos permanece desligada. Detalhes em
[photo-upload-proposal.md](photo-upload-proposal.md).

## Decisao arquitetural — simplificacao aditiva (27/11/2026)

O plano de endpoints-canario foi encerrado. Perfil institucional convencional
ngo_public_profile (owner_id unico) e pet com atributos tipados mutaveis sao a
direcao aprovada conceitualmente; os schemas locais sao candidatos, nao estado live.
Ultima gravacao prevalece vale somente para campos comuns do perfil; uma edicao
simultanea pode sobrescrever outra. Publicacao explicita continua autorizada no backend.

Antes: ngo_public_revision/pet_revision guardavam snapshots imutaveis e sustentavam
projecoes; isso travava alteracoes comuns por uma garantia global ainda nao provada.
Proposta: uma linha convencional por perfil e uma linha pet mutavel, com status
critico fora do PATCH comum. Beneficio: menos estados e fluxo de formulario simples.
Limitacao: sem historico automatico; alteracoes comuns podem perder edicao concorrente.

Impactos: tabela nova com unique owner_id; pet com campos tipados. GETs publicados
trocam consultas latest-revision por linhas atuais, preservando envelopes quando
possivel. Servicos removem expected_revision de campos comuns sem aceitar status,
owner ou requests. Adocao/disponibilidade/conclusao exigem mecanismo atomico. Riscos
de fonte divergente/backfill incompleto mitigados por migracao aditiva, backfill
autorizado e corte seletivo sem dual-write. Rollback desativa novas APIs e retorna
leitores ao modelo anterior, preservando todas as tabelas/linhas. Nenhuma migracao
remota nesta fase. A secao historica abaixo ainda descreve a arquitetura anterior.
Ver docs/simplified-data-model.md.

## Decisao arquitetural — simplificacao aditiva (27/11/2026)

O plano de endpoints-canario foi encerrado. Perfil institucional convencional
ngo_public_profile (owner_id unico) e pet com atributos tipados mutaveis sao a
direcao aprovada conceitualmente e os schemas locais sao candidatos, nao estado
live. Ultima gravacao prevalece vale somente para campos comuns do perfil; perda de
edicao concorrente e possivel. Publicacao explicita continua autorizada no backend.

Antes: ngo_public_revision/pet_revision guardavam snapshots imutaveis e eram fontes
de leitura/escrita propostas; isso espalhava revisoes, limitava edicoes comuns e
travava cadastro por uma garantia global ainda nao provada. Proposta: uma linha
convencional por perfil e uma linha pet mutavel; estado/status critico fica fora do
PATCH comum. Beneficio: menos estados e fluxo simples de formulario. Limitacao:
nao ha historico automatico e uma edicao publica pode sobrescrever outra.

Impactos: nova tabela com unique owner_id; pet usa campos tipados. APIs de leitura
trocam consultas latest-revision por linhas atuais, preservando envelopes quando
possivel. Servicos removem expected_revision dos campos comuns, sem permitir
status/owner/requests. Adocao, disponibilidade, propriedade e conclusao permanecem
protegidas por mecanismo atomico. Riscos de fontes divergentes/backfill incompleto
sao mitigados por transicao aditiva, backfill autorizado e corte seletivo sem
dual-write. Reversao desativa novas APIs e retorna leitores ao modelo antigo,
preservando tabelas e linhas. Sem migracao remota nesta fase.

O texto abaixo sobre revisoes imutaveis descreve a arquitetura anterior e candidatas
legadas; nao e requisito da nova proposta para campos comuns. Ver
docs/simplified-data-model.md.

## Atualização de finalização incremental

Proteção local de saída de headers agora usa os serializers suportados do Reflex
no ponto de entrada, sem editar framework ou trocar arquitetura. Estado bruto
de requisição continua no servidor; hidratação/eventos são filtrados. Quiz ganhou
gate de leitura independente do salvamento, ainda desligado. Evidências e limites
estão na atualização inicial de `functional-validation-followup-20261126.md`.

Revisão local posterior em [functional-validation-followup-20261126.md](functional-validation-followup-20261126.md):
matriz de leitura preparada, intenção pendente de mensagem protegida e decisões de
segurança detalhadas. Nenhuma mudança arquitetural, de dependência ou remota foi
aplicada; HttpOnly/cofre/upload/recuperação continuam sujeitos aos critérios.

O backend publicado inclui autenticação/perfil/auditoria, persistência de quiz e
leituras B de pets/dashboard. A leitura de perfil está ativa; edição e funcionalidades
novas ficam sob flags desligadas até validação funcional. Clientes e interfaces
Reflex de adoção/comunicação/institucional existem localmente; `domain/` mantém
políticas sem I/O. Publicação não é prova funcional. Nada cria backend ao iniciar
Reflex. Ver `finalization-continuation-delivery-20261126.md` para IDs e limites atuais.
Sessão persistente segue pendente de decisão arquitetural; o histórico abaixo
descreve a base anterior e não implica que os domínios novos estejam publicados.

## Visão e limites

O navegador apresenta componentes gerados pelo Reflex. Eventos são tratados pelo backend Python Reflex, que chama o Xano via HTTP assíncrono. O Xano mantém persistência e autenticação. Catálogo e quiz possuem clientes reais sob flags; chat/notificações usam contratos locais aguardando publicação. A operação ponta a ponta desses domínios ainda não foi validada.

```mermaid
flowchart LR
    Browser[Navegador / interface Reflex] -->|Eventos| Reflex[Backend Python Reflex]
    Reflex -->|POST auth/login e auth/signup| Xano[Xano Authentication v1]
    Reflex -->|GET auth/me com Bearer privado| Xano
    Xano -->|Identidade e account_type| Reflex
    Reflex -->|Nome, tipo e interface| Browser
```

O token Xano permanece no backend. O diagrama não representa persistência entre acessos nem endpoints futuros.

## Organização física existente

| Arquivo / diretório | Responsabilidade |
|---|---|
| `Pet_Finder/Pet_Finder.py` | App, registro de rotas, tela de login |
| `Pet_Finder/auth.py` | `LoginState`, sessão privada transitória, guarda e logout |
| `Pet_Finder/home.py` | `HomeState`, menu desktop/mobile compartilhado e seções |
| `Pet_Finder/account_settings.py` | Componentes compartilhados da prévia somente leitura de configurações, sem novo estado ou HTTP |
| `Pet_Finder/register.py` | Formulários, estado e validações de cadastro |
| `Pet_Finder/services/xano.py` | Cliente assíncrono de login, identidade e cadastro |
| `rxconfig.py`, `requirements.txt` | Configuração Reflex e dependências |
| `xano/` | Cópias XanoScript; não publicadas ao iniciar o Reflex |
| `tests/` | Testes offline com mocks/estados locais |
| `docs/`, `openspec/` | Referências e planejamento, separados da implementação |

## Rotas e navegação

| Rota | Acesso | Comportamento |
|---|---|---|
| `/`, `/login` | Público | Tela de login existente |
| `/register` | Público | Cadastro com seleção ADOTANTE/ONG |
| `/home` | Protegido | `LoginState.require_auth` em `on_load`; conteúdo condicionado a `can_view_home` |

Início, ONGs, Pets, Quiz, Chats e Configurações são seções locais de `/home`, selecionadas por `HomeState.active_section`. Não existem rotas `/chats`, `/pets` ou `/ongs`. A navegação verifica a sessão privada no servidor e fecha o menu mobile. Ambos os menus reutilizam `_sidebar` e `_nav_item`, incluindo seleção, foco e hover. Chats herda essa proteção.

## Autenticação e sessão

1. O formulário envia e-mail/senha ao evento Reflex; senha não é variável pública de estado de login.
2. `authenticate` normaliza o e-mail, chama `POST auth/login` e valida `authToken`/`user_id`.
3. Consulta `GET auth/me` com Bearer e verifica identidade e `account_type` ADOTANTE/ONG.
4. Token, validade e identidade de autoridade ficam em variáveis privadas de `LoginState`; nome e tipo para UI são derivados da sessão válida.
5. Redireciona à Home existente; a guarda reconsulta `auth/me` ao entrar. Mostra carregamento até concluir a validação.
6. Eventos da Home verificam sessão local e expiração; não há revalidação remota em cada troca de seção nem polling.
7. Logout limpa a sessão local e redireciona ao login; não revoga o token remoto.

Validade local limitada a 24 horas desde o início do login; `auth/me` não prolonga o prazo. Falhas na guarda bloqueiam acesso. Mensagens de erro são sanitizadas; corpo HTTP, senha, cabeçalhos e token não devem ir para logs.

Não há token em cookie Reflex, localStorage ou JavaScript. Não há infraestrutura persistente com cookie opaco HttpOnly/Secure/SameSite e armazenamento compartilhado. Continuidade após reload depende da conservação do estado Reflex e sua revalidação, sem garantia entre abas, processos ou reinícios. Produção precisa de HTTPS/WSS e proteção do estado. Ver [login](login-integration.md).

## Perfis e cadastro

`account_type` vem da identidade autenticada; frontend e `role` não concedem permissões. Tipo ausente/inválido bloqueia o login, sem conversão automática de conta antiga. A Home usa a classificação para selecionar a prévia visual de Configurações de ADOTANTE/ONG, protegida também por `can_view_home`. Somente nome da sessão é preenchido; sem novo estado, armazenamento ou HTTP. Autorização de novas operações deverá existir no backend. Ver [prévia de configurações](account-settings-preview.md).

Cadastro envia campos comuns/específicos a `auth/signup`; sucesso não cria sessão Reflex automaticamente e informa que é necessário fazer login. Perfis JSON em `user` não significam edição de perfil ou busca pública implementada. Ver [contratos](xano-authentication-setup.md).

## Backend e evolução

Na Etapa 23.3.2 foi preparado **somente localmente** o contrato `GET account/profile`, em `xano/api/authentication/account/profile_GET.xs`, sem publicação nem integração ao frontend. Usa auth user/$auth.id e projeção privada sem efeitos persistentes; não amplia auth/me. Ver [contrato de leitura](account-profile-read.md). A existência do arquivo não indica endpoint operacional.

Workspace 151970, live `v1`, plano Free sem branch isolada no ambiente atual. A publicação seletiva de autenticação/auditoria foi informada como concluída na Etapa 17; a Etapa 21 não consulta nem modifica recursos remotamente. Os contratos refletem código local e histórico informado, não nova certificação live.

RF-01 a RF-10 dependem de contratos aprovados, registrados em [requisitos](functional-requirements.md). Conceitos do [modelo de dominio](domain-model.md) não equivalem a tabelas existentes. Evoluir incrementalmente com componentes e [Design System](design-system.md) existentes.

## Estado remoto publicado — 27/11/2026

Em 151970/v1 foram publicados os cinco contratos convencionais institucionais e os contratos convencionais de catálogo, detalhe, pets próprios, dashboard, cadastro, edição comum e disponibilidade. `ngo_public_profile` é a fonte institucional única. `pet` é a fonte convencional dos pets. Não houve migração nem dual-write. Disponibilidade é separada da edição comum; conclusão de adoção e chat permanecem bloqueados.
