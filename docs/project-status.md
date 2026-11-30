## Estado vigente — recuperação pós-Codex em 27/11/2026

A suíte unittest alcançou 308 testes aprovados, sem falhas. A regressão do editor de pets foi corrigida, incluindo round-trip dos campos comuns, reconciliação explícita após timeout e ACK legado/conventional separado.

Os 13 arquivos em `staging/xano-conventional/` foram validados pelo validador oficial XanoScript local e estão sintaticamente válidos. Essa evidência não substitui publicação, backfill, teste live ou validação de concorrência.

A arquitetura convencional candidata mantém perfil institucional com `owner_id` único, PET com atributos comuns mutáveis e estados críticos fora do PATCH comum. Não há dual-write, migração ou corte remoto autorizado. A feature flag permanece desligada.

## Estado vigente — liberação local de 27/11/2026

Relatos do responsável registrados: perfil com edições/restaurações ADOTANTE/ONG
aprovadas e matriz final de campos extras **14/14**, encerramento seguro. B/C:
**22 chamadas, zero reprovações, 13 pendências**, sem comprovação de detalhes,
filtros, próxima página, registros privados, segunda conta do mesmo tipo ou quiz salvo.
Não houve repetição de testes reais pelo agente.

Preset opt-in `scripts/local_validated_features.ps1`: perfil READ/WRITE, catálogo,
diretório, dashboard, quiz READ e consultas próprias de pets/institucional em 1;
descoberta avançada e escritores B/C/D/E em 0. A ativação vale somente no processo
local, não altera defaults de deploy. Detalhes/filtros/paginação ficam bloqueados
inclusive em eventos diretos. Não usar listas vazias como aceite integral.

Correções locais: formulário de perfil remonta após GET, não disputa leitura com
PATCH, ignora resposta de geração anterior e agenda GET após ACK; editor de pet
preserva intenção e bloqueia reenvio após resultado ambíguo, com conferência
explícita de registro próprio. ACK inicial exige revisão zero. Dashboard é
atualizado após gravação confirmada quando o escritor for futuramente liberado.
Teste manual do primeiro quiz preparado com um PUT no máximo, confirmação
explícita de retenção, nenhuma exclusão ou repetição automática; não executado.

Verificação executada: **304 testes Python aprovados, zero falhas**, preservados
os 287 anteriores; sete OpenSpec estritos; quatro compilações Reflex (flags 0,
flags 1, quiz somente leitura e preset local); diff sem erros. Dezessete novos
testes; fixture existente de filtros adaptada à flag avançada, asserts preservados.
Nenhum XanoScript alterado nesta execução; não houve nova validação oficial
remota de fontes inalteradas. Compilação não substitui inspeção visual no navegador.

Publicações/escritas remotas: nenhuma. Backups/hashes existentes preservados.
Git main 5378618 com alterações locais e arquivos não rastreados preexistentes;
sem commit/push/deploy. Projeto ainda não finalizado: B-TESTE, PUT institucional,
primeiro quiz, D/E, upload remoto, sessão durável e recuperação real pendentes de
autorizações/provas específicas. Planos em backend-batches-finalization.md,
concurrency-manual-plan.md e quiz-write-validation.md.

OpenSpec `complete-pet-finder`: **39/48 concluídas**, nove pendentes. O perfil
está integrado localmente; inspeção visual no navegador ainda precisa ser feita.
Procedimento para executar e testar o frontend no README. O preset não inicia
operações HTTP e não altera um processo Reflex já aberto.

### Histórico anterior à validação final

Relato do responsável: edição, isolamento de campos e restauração ADOTANTE/ONG
aprovados, encerramento seguro; campos extras não autorizados e matriz global
pendente. Proteção de chaves raiz brutas publicada seletivamente no PATCH 4138794,
151970/v1, sem mudar as demais APIs ou schemas. O teste do novo guard no runtime
continua pendente; edição não ativada. Matriz direcionada --extra-fields preparada
com controle legítimo e seis negativos por conta, confirmação por PATCH e
originais em memória. Matriz B/C existente consolidada em procedimento PowerShell.

287 testes Python aprovados, zero falhas; 272 anteriores preservados. Evidências,
backup e próximos comandos em [profile-edit-validation.md](profile-edit-validation.md)
e [domain-functional-validation.md](domain-functional-validation.md). Sem escrita
funcional em usuários pelo agente, novas flags, commit, push ou deploy frontend.
Os registros abaixo são históricos e não substituem esta atualização.

> Desbloqueio local: 224 testes Python aprovados, zero reprovações; sete OpenSpec, 70 XanoScripts sintaticamente válidos, três compilações Reflex e diff aprovados. Saída de headers protegida em hidratação/eventos; quiz somente leitura separado da gravação, ainda desligado. Resultados manuais não recebidos; nenhuma nova flag de negócio ou alteração remota. OpenSpec: 27/37 tarefas. Projeto não finalizado. Estado e autorizações consolidadas: functional-validation-followup-20261126.md. Registros anteriores mantêm contexto histórico.

# Estado do projeto — Etapa 23.3.2 (somente local)

## Finalização incremental em andamento

Estado atual consolidado em [finalization-progress.md](finalization-progress.md).
Perfil/quiz têm código local sob flags; pets e quiz têm candidatas Xano não publicadas;
segurança de cadastro corrigida. Nenhuma escrita remota nesta execução. O projeto
não está finalizado e os gates manuais/remotos continuam pendentes. O restante desta
página é histórico, não a descrição operacional dos novos rascunhos.

## Atualização — Etapa 23.3.2.7

Ferramenta local de validação corrigida com tratamento contextual de phone, sem
alteração Xano ou frontend nesta etapa. Publicação/correção do header confirmadas
na Etapa 23.3.2.4. O responsável informou HTTP 200 nos dois perfis e diagnóstico
exclusivo de falso positivo em `$.data.phone`. Repetição funcional final ainda
pendente; Etapa 23.4 não liberada. Critérios, limites e comando em
[validação de perfil](profile-validation.md). O restante deste documento é o
histórico anterior e conserva as evidências originalmente locais.

## Etapa 23.3.2 — consulta de perfil preparada somente localmente

Criado `xano/api/authentication/account/profile_GET.xs` com Bearer obrigatório, consulta por `$auth.id`, projeções por tipo, documentos mascarados e defaults para JSON legado. **Não publicado e não integrado ao Reflex.** Sem PATCH, alteração de schema ou escrita/auditoria. RF-03/RF-07 continuam parciais. [Contrato e limites](account-profile-read.md).

Nova conferência administrativa de user/Authentication e login/me/signup, sem registros ou execução de APIs da aplicação. Snapshot separado em `backups/xano-definitions/20261030T230124178457Z-account-profile`, com manifesto/IDs/horário/hashes; não é backup de registros nem exportação completa do grupo. Sintaxe XanoScript aprovada sem avisos; testes estáticos/offline e publicação futura possuem limites descritos no contrato.

Validação: **53 testes Python aprovados**, incluindo 11 verificações novas estáticas/aritméticas do contrato; sintaxe Python válida; XanoScript validado oficialmente com zero avisos; `reflex compile --dry` aprovado; seis mudanças OpenSpec aprovadas em modo estrito; `git diff --check` sem erros, com avisos LF/CRLF no Windows. Snapshot verificado por hashes. Os XanoScripts anteriores e todos os arquivos do frontend/autenticação/cadastro/serviços permaneceram idênticos ao início. Nenhum teste funcional live, publicação, commit, push ou deploy. Cabeçalhos HTTP efetivos, filtros em runtime, cache e políticas de histórico ainda dependem de revisão/teste controlado autorizado.

Atualização em 30/10/2026: Configurações possui prévias somente leitura para ADOTANTE e ONG, integradas à seção `account` da Home. Somente nome seguro da sessão é preenchido; e-mail e demais campos ficam vazios. Não há consulta detalhada, edição, salvamento, publicação de contato ou consentimento operacional. RF-03/RF-07 têm entrega visual parcial. Ver [limites e validação](account-settings-preview.md). O histórico da Etapa 21 abaixo permanece identificado como tal.

## Validação da Etapa 23.2

### Correção 23.2.1 — exibição do nome

O responsável relatou layout correto e nome ausente no teste visual. A inspeção offline confirmou nome em `LoginState`, serialização e `value` reativo; não há uso de `default_value`. Foi identificada regra Radix que aplica cor e WebkitTextFillColor ao input interno somente leitura, independentemente da cor do contêiner. A correção explicita essas propriedades somente no campo de nome, seguindo o tratamento do login e preservando o Design System. Não altera autenticação ou outros campos. A causa visual específica relatada não foi reproduzida em navegador; confirmar exibição após carregar a versão corrigida.

Validação desta correção: **42 testes offline aprovados** (três novos), incluindo nomes de ADOTANTE/ONG, atualização por revalidação simulada, ausência de sessão, expiração, tipo inválido, logout, vínculo reativo, somente leitura e proibição de HTTP real. `reflex compile --dry` aprovado; cinco mudanças OpenSpec válidas; `git diff --check` sem erros (somente avisos LF/CRLF). Alterações preexistentes preservadas; nenhuma consulta/alteração Xano, commit, push ou deploy.

### Resultado anterior da Etapa 23.2

- Sintaxe: quatro arquivos Python alterados/criados analisados com AST, sem erros.
- Testes offline: **39 aprovados**, incluindo oito testes novos de Configurações. Um teste antigo de avisos foi substituído pela cobertura dos blocos reais. HTTP simulado/proibido, sem testes live.
- `reflex compile --dry`: aprovado em Reflex 0.9.12.
- `openspec validate --all --strict`: cinco mudanças aprovadas, sem arquivamento.
- `git diff --check`: sem erros de whitespace; avisos LF/CRLF de normalização no Windows.
- Rotas, login, cadastro, estado de sessão, cliente Xano, dependências e XanoScripts sem alterações no diff.
- Responsividade validada estruturalmente por estilos gerados, sem inspeção visual de pixels. Roteiro desktop/tablet/mobile pendente em [Configurações](account-settings-preview.md).
- Sem consulta funcional ou alteração Xano, commit, push ou deploy.

## Histórico consolidado da Etapa 21

Referência consolidada em 24/10/2026, baseada no código e no histórico informado pelo responsável. Nenhuma consulta funcional ao Xano live nesta etapa. Ver [arquitetura](architecture.md), [requisitos](functional-requirements.md) e [roadmap](roadmap.md).

## Implementação e evidências

| Módulo | Implementação observada | Evidência e limite |
|---|---|---|
| Login | Formulário, e-mail/senha, POST login, GET me, erros seguros, redirecionamento | Testes offline com mocks. **Teste manual informado pelo responsável:** conta existente autenticou e acessou a Home. Não é teste executado pelo agente |
| Sessão/proteção | Estado privado servidor, validade local, guarda `/home`, bloqueio de eventos, logout local | Testes offline; recarga, logout, acesso direto e expiração no navegador não estão integralmente validados manualmente |
| Cadastro ADOTANTE/ONG | Formulários/validações, POST signup, aviso para login | Cadastros bem-sucedidos foram informados no histórico pelo responsável. Nenhum usuário criado nesta etapa; sem nova prova ponta a ponta nem suíte dedicada completa de cadastro |
| Home | Layout responsivo, menu comum desktop/mobile, nome/tipo e sair | Componentes preservados; compilação/testes estruturais não substituem inspeção visual autenticada |
| Chats | Item selecionável, seção vazia e aviso demonstrativo | Somente interface e navegação local, sem backend, mensagens ou histórico |
| ONGs/Pets | Seções vazias e avisos de futura pesquisa | Sem listagens/filtros reais ou resultados fictícios |
| Quiz | Seção demonstrativa e acesso pelo banner | Sem perguntas, algoritmo, resultados ou persistência; será opcional |
| Configurações | Prévia somente leitura por tipo autenticado, blocos de dados, descrição, segurança e preferências/privacidade ou pets | Etapa 23.2: sem leitura detalhada Xano, edição, salvamento ou consentimento; somente nome da sessão |
| Auditoria Xano | Cópias locais com metadados restritos e leitura histórica protegida | Seis publicações e validação estrutural informadas como concluídas na Etapa 17; não reexecutadas aqui |

## Login: concluído e parcial

O cliente usa `authToken` apenas no servidor para buscar identidade e validar `user_id`/`account_type`. Tipos aceitos: ADOTANTE/ONG; `role` não define perfil. Credenciais inválidas, respostas inesperadas, conta não classificada, limite e indisponibilidade recebem mensagens controladas. Home existente é o destino após sucesso.

“Mantenha-me conectado” está desabilitado e desmarcado. Não existe sessão durável entre acessos, abas, workers ou reinícios. Reload pode funcionar se o estado for conservado e revalidado, sem garantia. Logout é local, sem revogar o token Xano. “Esqueceu sua senha?” ainda não possui fluxo operacional no frontend.

O teste manual informado comprova somente o cenário relatado: autenticação e chegada à Home. Não generalizar para logout, proteção de todas as rotas ou reconexão.

## Cadastro

Dados comuns: nome, e-mail, senha/confirmação, telefone e endereço (endereço, cidade, UF). ADOTANTE acrescenta CPF e nascimento; ONG acrescenta CNPJ e descrição institucional. Campos específicos compõem os perfis correspondentes no contrato Xano. Há validações locais de obrigatoriedade, e-mail, dígitos verificadores CPF/CNPJ, telefone, UF, data, senha e confirmação.

Após sucesso, informa a necessidade de login e limpa senhas; não autentica automaticamente. Erros de duplicidade não revelam qual conta existe. O backend é a autoridade das validações. Pendências: consistência de política de senha (local admite letras acentuadas; backend exige letra ASCII), privacidade dos estados de cadastro e unicidade de documentos sob concorrência. Nenhuma alteração nesses fluxos nesta etapa.

## Limitações

- Apenas cadastro e identidade/sessão têm integração frontend com Xano; os demais módulos são demonstrações ou planejamento.
- Até `auth/me` grava auditoria: consulta funcional não é teste sem efeitos remotos.
- Contas antigas sem classificação válida precisam de tratamento administrativo autorizado, sem inferir ADOTANTE/ONG.
- URL base é pública; runtime não requer credenciais administrativas. Não versionar segredos.
- Plano Free sem branches isoladas no ambiente atual: novas mudanças exigem autorização, backup, verificação de concorrência e reversão analisada.
- Não há chat real, notificações, gestão de pets, filtros operacionais ou solicitações.
- Alterações locais herdadas foram preservadas; o diff global não representa apenas a Etapa 21.

## Validação da Etapa 21

- Sintaxe Python: aprovada nos dois arquivos Python desta etapa.
- Testes offline: **32 aprovados** (24 anteriores e 8 novos), sem acesso ao live.
- `reflex compile --dry`: aprovado na versão instalada.
- OpenSpec: **4 mudanças aprovadas** em `validate --all --strict`; nenhum arquivamento.
- `git diff --check`: o diff global ainda acusa whitespace preexistente em XanoScripts, com saída idêntica ao inventário inicial. Não foi corrigido porque `.xs` está fora do escopo. Verificação dos arquivos alterados nesta etapa sem novos erros.
- Comparação de hashes com o início: login, cadastro, autenticação, serviço Xano, `.gitignore`, testes anteriores e todos os XanoScripts preservados.

Navegação foi validada com estados locais dos dois perfis e sessões inválidas; UI por árvore de componentes/compilação, sem inspeção visual de pixels no navegador. O servidor prod eventualmente já aberto precisa ser reiniciado para carregar os arquivos novos; não foi reiniciado nem houve deploy nesta etapa.

Teste manual posterior: observar desktop/mobile; abrir Chats e voltar; conferir seleção/hover; recarregar `/home`; acesso anônimo direto; logout. Não executar automaticamente contra live. Usar conta existente com autorização, sem registrar credenciais.

## Prioridades

Finalizar matriz manual de autenticação e decidir infraestrutura de sessão persistente. Depois, integrar configurações, gestão de pets e pesquisa com contratos aprovados; chat, quiz real e solicitações seguem o [roadmap](roadmap.md). RF-01 a RF-10 dependem de integração futura; RF-06 e, após a Etapa 23.2, RF-03/RF-07 têm apenas entrega visual parcial.

## Integração institucional seletiva — 27/11/2026

Verificação administrativa concluída no workspace 151970/v1. A tabela `ngo_public_profile` não existia e foi criada somente com esquema aditivo, ID remoto 918801. Reexportação confirmou `owner_id` único/referenciado ao user, campos públicos, `published` e timestamps. Contagens consultadas sem registros: 0 na revisão institucional legada e 0 na tabela convencional. Portanto, não há necessidade atual de backfill observada.

Nenhum endpoint publicado foi alterado nesta etapa. Os IDs 4139043–4139046 continuam no modelo legado. Não houve publicação, migração de pets, gravação dupla, ativação da feature convencional global ou testes funcionais live.

## Publicação seletiva final — 27/11/2026

Publicados no workspace 151970/v1 os cinco recursos institucionais convencionais e sete recursos de pets convencionais, incluindo quatro GETs atualizados, cadastro, edição comum e disponibilidade. Readback confirmou as definições; testes negativos com Bearer sintético confirmaram proteção remota. Não houve registros migrados, adoções, chat ou conclusão funcional live. 310 testes Python aprovados.

## Publicação final adoções/chat — 27/11/2026

Publicados no workspace 151970/v1 Adoptions (Xhkf5_4s) e Communication (Kl3Pu3OX): 9 tabelas aditivas, 13 endpoints e índices únicos para solicitação/conclusão/chat. O readback administrativo confirmou recursos presentes e tabelas vazias. Testes negativos sintéticos confirmaram rejeição sem Bearer. Não foi comprovada uma jornada live completa, transação concorrente ou isolamento global. O seed foi limitado por 429 e ficou parcialmente incompleto.

## Entrega final — 27/11/2026

Observados administrativamente 10 pets e 1 perfil institucional; não confirmadas uma conta adotante utilizável nem dados completos das quatro ONGs/20 pets. Adoções e comunicação estão publicadas, mas jornadas live permanecem pendentes. HTTP 429 limitou o seed; nenhuma recuperação foi tentada com retry repetido. Upload, recuperação de senha e sessão durável não estão concluídos.
## Verificação de demonstração em 30/11/2026

**Correção posterior na mesma data.** O rastreamento do endpoint 4140870
identificou `Invalid name: ===` em `db.query adoption_request`. As duas
comparações de perfil da cláusula `where` passaram a usar `==`. A correção
foi validada oficialmente, publicada seletivamente e conferida por readback.
As contas ONG e adotante receberam HTTP 200, respectivamente com zero
e uma solicitação. O cliente validou ambos os envelopes. Os relatos de HTTP
500 abaixo precedem essa publicação.

A jornada via API criou uma solicitação demonstrativa no Projeto Novo Lar.
Os dois participantes a consultaram como pendente. A ONG mudou para
em análise e aprovou, o adotante confirmou a aprovação e cancelou,
e a ONG confirmou o cancelamento. A conclusão permanece bloqueada.
Uma segunda solicitação demonstrativa foi recusada pela ONG e o adotante
confirmou o estado. A primeira página da Pet Feliz não continha os dois
pedidos do Novo Lar.

Na Pet Feliz, o inventário passou de três para oito pets. Os cinco novos
registros demonstrativos foram confirmados na conta autenticada, quatro
disponíveis e um pausado. As senhas da Pet Feliz e do adotante usado nos
testes foram omitidas. A criação de conversa antes de uma solicitação
continua pendente. O endpoint atual de criação de conversa requer o
identificador de uma solicitação existente.
Os quatro novos pets disponíveis da Pet Feliz apareceram na primeira página
do catálogo com o proprietário correto.

Na verificação adicional com uma conta adotante autorizada, login, catálogo,
detalhe de pet demonstrativo, leitura de quiz e listagem de conversas
responderam HTTP 200. O proprietário do pet no detalhe coincidiu com o
identificador do catálogo. A listagem de solicitações voltou a responder
HTTP 500 também para a conta adotante. O teste não gravou dados de quiz,
solicitações nem mensagens. Credenciais e identidade da conta foram omitidas.

- Instituto Patas do Bem e Projeto Novo Lar autenticaram como ONG. O inventário
  próprio confirmou 15 pets no Instituto e cinco no Novo Lar. Os cinco do Novo
  Lar foram criados nesta rodada em duas execuções devido ao HTTP 429.
- No Novo Lar, quatro pets foram conferidos entre os disponíveis na primeira
  página do catálogo e um ficou pausado. Perfil próprio e lista de conversas
  responderam HTTP 200. A listagem de solicitações ainda respondeu HTTP 500 com
  a correção de alias publicada. Nenhuma solicitação ou mensagem foi criada.
- Os logins das outras duas ONGs e dos dois adotantes foram rejeitados. A
  identidade autenticada da ONG Pet Feliz continua pendente.
- Os acessos demonstrativos ficam em arquivo local ignorado pelo Git. A
  validação completa de fotos, adoções e chat continua pendente.
## Sprint de chat por pet — 30/11/2026

O Reflex tem uma ação de início de conversa por pet atrás de
`PETFINDER_PET_CHAT_ENABLED`. O código reutiliza Chats e o histórico
existente e abre a conversa confirmada pelo servidor. A tela de Chats
agenda uma atualização a cada 30 segundos enquanto permanece selecionada
na mesma sessão. O contrato aditivo está em `staging/pet-chat` e aguarda
prova de unicidade, isolamento e troca de mensagens no Xano.

A leitura do Instituto Patas do Bem confirmou 15 pets demonstrativos
pausados e elegíveis pelas validações locais. A revisão automática negou
a alteração em lote e nenhum estado foi alterado nesta etapa.

O Xano documenta armazenamento persistente por File Resource e Create
Image Metadata. Esse caminho ainda precisa de verificação no workspace
com as regras de assinatura, sanitização e propriedade da aplicação.
O modo local Reflex grava JPEG e referências em disco por servidor.
A aceitação visual e após reinício continua pendente.

A conclusão de adoção permanece bloqueada até comprovar atomicidade
entre o estado do pet e as solicitações concorrentes.
## Desbloqueio de entrega — 30/11/2026

O Instituto Patas do Bem tem 12 pets disponíveis e três pausados. A sessão
da ONG confirmou a propriedade e a leitura de solicitações excluiu
incompatibilidades antes da alteração. Os estados anteriores ficaram
registrados no backup local, e os 12 registros foram encontrados no catálogo.

O POST de conversas passou a aceitar pet disponível como origem. A tabela
de conversas recebeu campo opcional de pet e índice único por adotante,
pet e ONG. A tabela de notificações passou a aceitar solicitação ausente.
As definições tiveram backup, validação oficial e readback. Duas chamadas
simultâneas devolveram a mesma conversa antes de qualquer solicitação.
Adotante e ONG demonstrativos trocaram mensagens. Novo login confirmou o
histórico e a contagem de não lidas, e outro adotante recebeu HTTP 404.
O preset local habilita o botão. A verificação de atualização automática
no navegador consta na change `pet-chat-delivery`.

Dois adotantes e duas ONGs fictícias tiveram login confirmado. Amigos de
Quatro Patas e Refúgio Amor Animal receberam cinco pets cada, com quatro
mudanças para disponível confirmadas em cada ONG pelo endpoint.
Foram usados documentos de demonstração do [Serpro](https://apicenter.estaleiro.serpro.gov.br/documentacao/consulta-cpf/pt/quick_start/)
e do [simulador da Receita Federal](https://servicos.receitafederal.gov.br/servico/cnpj-alfa/simula).
As credenciais ficam no arquivo local ignorado pelo Git.

Em Meus pets, a ONG de teste pré-visualizou e salvou um JPEG sintético
pela interface. Uma sessão nova encontrou a imagem após reiniciar o
Reflex. O arquivo de teste pertence à instalação local e não é
compartilhado entre servidores.

O Pet 9 do Novo Lar recebeu pelo navegador uma imagem ilustrativa de cão
de [Dominik Kempf](https://unsplash.com/photos/a-brown-and-white-dog-sitting-on-top-of-a-grass-covered-field-qrQZLUOvEOA),
sob a [licença Unsplash](https://unsplash.com/license).
A imagem apareceu no catálogo e no detalhe em uma sessão adotante
depois de reiniciar o Reflex.
O teste negativo com outra ONG confirmou a rejeição pela regra de
proprietário antes de qualquer chamada de gravação. O inventário local
contém duas referências, uma de foto licenciada e outra de JPEG sintético.

Uma solicitação enviada pelo navegador com o segundo adotante
demonstrativo apareceu nas listas das duas contas. A ONG confirmou
análise e aprovação pela interface. O adotante viu o estado aprovado,
abriu Chats pela solicitação, retornou e confirmou o cancelamento.
Uma segunda solicitação criada no navegador foi recusada pela ONG e a
lista da ONG exibiu `RECUSADA`.
O botão no detalhe do pet também abriu Chats com o histórico. Depois do
ajuste do temporizador, uma nova mensagem enviada pela ONG apareceu no
navegador do adotante sem atualização manual.
## Congelamento acadêmico

A revisão posterior do OpenSpec arquivou oito changes concluídas e
sincronizou seis especificações principais. Cinco changes continuam ativas
com os respectivos critérios pendentes. Consulte o [histórico do OpenSpec](openspec-history.md).

A demonstração tem 38 pets cadastrados, 29 disponíveis, cinco ONGs e dois
adotantes demonstrativos com login confirmado. Foram validados no navegador
o chat antes da solicitação, o fluxo de envio e acompanhamento de
solicitações, a aprovação, a recusa, o cancelamento e a edição de imagens.
O último ciclo registrou 342 testes offline, quatro compilações Reflex e 13
validações OpenSpec strict.

A conclusão da adoção está bloqueada no frontend e no backend. A validação
do upload no cadastro e da atualização automática de solicitações entre
sessões continua pendente. O armazenamento remoto de fotos no Xano segue
pendente. O preset local de fotos depende do disco da instalação Reflex.
As seis changes mantêm suas tarefas pendentes. A versão acadêmica pode
ser distribuída com essas limitações documentadas.
