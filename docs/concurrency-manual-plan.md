# Concorrência B/D — plano de teste sintético, não executado

## Verificação administrativa — 27/11/2026

`xano workspace pull -d <diretorio-temporario> -w 151970 -b v1` foi executado
somente para leitura (38 documentos, sem `--records`). A definição retornada confirma
índice `btree|unique` composto `(owner_id, revision)` em `ngo_public_revision`
918440 e `(pet_id, revision)` em `pet_revision` 918408, além do índice de leitura
por proprietário/pet/revisão. Isso comprova que os índices estão declarados no
schema publicado; não comprova comportamento de contenção/rollback em disputa real.
O pull não gravou no Xano. As definições permaneceram em diretório temporário local.

Plano Free: a documentação oficial do Xano CLI informa que o Sandbox pessoal é
somente para planos pagos; portanto não serve como clone isolado deste workspace
Free. Unit/workflow tests são definidos no dashboard e podem testar funções/fluxos,
mas não foi encontrada garantia documentada de que executem rascunhos de API com
duas requisições simultâneas, nem isolamento de registros do branch publicado.
`workspace pull` é leitura. `workspace push` altera o workspace e não é mecanismo
de teste isolado. Uma rota de debug publicada com negação por padrão ainda toca o
ambiente compartilhado e não constitui isolamento. Conclusão: não há mecanismo
Free comprovadamente isolado para provar concorrência de escritores sem antes
publicar recursos de teste restritos no ambiente compartilhado.

Alternativa segura a propor: criar somente endpoints-canário com autenticação
normal, allowlist estrita de duas contas de teste existentes, IDs/capacidade
sintéticos fixos e guarda de execução; sem leitura ou escrita para usuários comuns.
Validar primeiro as definições/índices, backup e hashes. A publicação dos canários
e os registros de teste precisam de autorizações distintas. Executar dois pedidos
barrier-synchronized nos endpoints de teste, conferir estado por leitura restrita,
arquivar/despublicar as fixtures e desativar os canários após aceite. Como o plano
Free não oferece ambiente isolado, há exposição residual ao workspace e ao tráfego
real; se esse risco não for aceito, a alternativa segura é não executar até haver
ambiente isolado (upgrade temporário ou workspace/branch de teste oficialmente
disponível), sem mudar a produção para forçar evidência.

Os testes abaixo foram consolidados em duas pistas independentes: institucional
(máx. 2 ONGs existentes, 6 revisões sintéticas, 24 chamadas funcionais) e pets
(máx. 2 ONGs + 1 adotante existentes, 4 pets pausados, 40 revisões, 60 chamadas).
O máximo do plano combinado é 84 chamadas e 46 revisões sintéticas. Não executar
as pistas em paralelo. Sem endpoints-canário isolados e autorizados, ambas param
após leitura de schema; nenhum escritor normal é publicado por esta autorização.

É necessária autorização específica para criar registros sintéticos. A aprovação
de publicação B/C não concede essa permissão. Nenhum teste abaixo foi executado
no Xano. SQLite comprova somente a política local.

## Autorização consolidada solicitada: B-TESTE, sem publicação de escritores ativos

**Ainda não autorizada nem executada.** Esta solicitação prioriza pets e independe
de publicar D/E. Uma aprovação precisa abranger explicitamente os itens abaixo;
não interpretar autorização de leitura ou de definições B/C como escrita de fixtures.

| Item | Escopo fechado proposto |
|---|---|
| Ambiente | Workspace 151970, branch v1, Free; sem novo ambiente ou branch |
| Recursos existentes | Pets 441640, pet 918407, pet_revision 918408; user apenas para autenticação/relacionamento, sem alteração |
| Definições novas | Somente duas rotas de mutação B: POST ngo/pets e PATCH ngo/pets/{pet_id}; criar inicialmente com auth=user, history=0 e negação incondicional publicada |
| Rascunhos | Aplicar candidatas existentes de staging somente com publish=false; não publicar a escrita antes dos critérios nativos |
| Runner | Confirmar com probe sintético sem banco que executa o rascunho esperado, preserva auth e não expõe credenciais em traces; sem essa prova, parar antes da fixture |
| Contas | Duas ONGs e um adotante de teste existentes, autorizados; não criar contas; credenciais obtidas localmente sem eco |
| Fixtures máximas | Até quatro pets PAUSADOS identificados por UUID de execução e 40 revisões; orçamento inclui erros inesperados e arquivamento; zero solicitações, mensagens ou imagens nesta fase |
| Operações | Criação, edição concorrente na mesma revisão, versão obsoleta, pausa/disponibilidade, arquivamento e rejeição de proprietário/papel |
| Leituras de confirmação | GET pets 4138884, detalhe 4138886 e próprios 4138904; inspeção administrativa restrita às definições e, se aprovada, contagens dos IDs sintéticos do inventário |
| Limite de chamadas | Até 60 chamadas funcionais de preparação/disputa/confirmação/limpeza, no máximo um par concorrente; controles administrativos espaçados e interrompidos em 429 |
| Resultado exigido | Uma próxima revisão por disputa; nenhum estado híbrido/root órfão; perdedor e versão antiga rejeitados; proprietário sempre derivado do token |
| Limpeza | Arquivar somente IDs/UUIDs sintéticos conhecidos e autorizados; conservar histórico. Se não houver operação segura, conservar PAUSADO e registrar pendência. Nenhum DELETE |
| Publicação final | Não incluída nesta solicitação. Apresentar resultados e fontes exatas para liberação dos escritores após prova |

**Interromper** em conflito de rota/nome, drift de definição, resposta de criação
inconclusiva, runner sem garantia de rascunho, trace com credencial, 429, timeout,
erro de banco, violação do limite, mais de um vencedor ou alteração fora dos IDs
sintéticos. Após timeout, somente reconciliar por leitura; não repetir criação.
Uma falha de limpeza mantém o caso pendente, não uma falsa aprovação.

Riscos: Free publicado sem isolamento, efeitos de auditoria, consumo de registros,
falhas parciais e semântica de unicidade ainda não provada. Não usar lock Python,
SQLite, transaction simples ou syntax check como substituto do teste nativo.
Um teste de disponibilidade pode tornar uma fixture sintética temporariamente
visível a usuários autenticados no catálogo publicado; essa janela deve limitar-se
à confirmação e retorno a PAUSADO/ARQUIVADO, e fazer parte da autorização. Auditoria
produzida pelo fluxo de autenticação não será apagada nem considerada fixture limpa.
Backups/hash das definições afetadas, manifesto com tentativa/ID/resultado e
reversão por negação seletiva devem ser preservados antes de cada escrita Meta.
Não alterar endpoints anteriores de autenticação/perfil, GETs B/C ou schema user.

PUT institucional fica numa aprovação complementar do mesmo runner: até seis
revisões sintéticas de ngo_public_revision, duas ONGs autorizadas e restauração
dos campos/publicação por nova revisão. Se não existir projeção original, isso
retém histórico e não restaura ausência: exigir consentimento explícito ou não
executar. Não copiar dados privados para a projeção. D/E usam a proposta consolidada
em `backend-batches-finalization.md`, não são implicitamente incluídos em B-TESTE.

## Escopo a autorizar

Workspace 151970/v1, tabelas novas pet/pet_revision/adoption_request_index e, se
aprovado junto, notification do lote E. Usar contas de teste autorizadas. Para
propriedade e dupla conclusão de solicitações diferentes são necessárias duas ONGs
e dois adotantes distintos autorizados; não criar usuários automaticamente.
Registros de pets e mensagens devem ser totalmente sintéticos e identificáveis por
um UUID aleatório de execução, sem documentos, dados pessoais ou nomes reais.

Escopo ampliado B/D, distinto de B-TESTE: quatro pets, oito solicitações e até 40
revisões, somente após aprovação dos recursos D/E necessários. Limpeza exclusivamente
por arquivamento/inativação preservando histórico; nenhuma exclusão de tabela ou
registro está incluída. Não incluir qualquer registro preexistente como fixture.
Nenhum script deve apagar dados por prefixo de nome.

## Pré-condições

1. Confirmar tabelas/índices e candidatos exatos via leitura; preservar manifesto.
2. Obter duas sessões localmente com entrada oculta, memória exclusiva, sem logs.
3. Confirmar identidade/tipo sem imprimir valores; respeitar 10 chamadas/20 s.
4. Não publicar uma operação insegura para conseguir testá-la. O contrato nativo
   de atualização seletiva aceita `publish=false` (rascunho); criação por POST
   não oferece essa garantia. Uma alternativa a revisar é criar uma operação
   nova que sempre nega acesso, adicionar a candidata somente como rascunho e
   confirmar se a execução administrativa usa esse rascunho antes de qualquer
   teste autorizado. Existência de uma rota de debug não comprova acesso no Free,
   isolamento ou ausência de efeitos. Sem mecanismo seguro, manter bloqueado.

## Matriz

| Caso | Disputa | Critério |
|---|---|---|
| Edição de pet | Duas edições, mesma revisão esperada | Um vencedor; outro rejeitado; nenhuma revisão duplicada ou estado híbrido |
| Versão obsoleta | Reenviar comando antigo após vitória | Rejeição sem alteração |
| Solicitação versus pausa | Criar interesse e pausar na mesma revisão | Somente um comando aceito; recarregar antes de nova decisão |
| Duplicidade ativa | Mesmo adotante/pet em duas requisições | Uma solicitação ativa; índice e revisão íntegros |
| Dupla conclusão | Duas solicitações APROVADAS do mesmo pet | Uma CONCLUIDA, pet ADOTADO, outras ativas RECUSADAS no mesmo snapshot |
| Cancelar versus concluir | Mesmo snapshot, atores legítimos | Um comando aceito; perdedor não reaplicado automaticamente |
| Falha parcial | Erro de INSERT controlado após revisão antes de roteamento/notificação | Nenhuma revisão órfã; nenhuma notificação ou índice sem alteração canônica |
| Propriedade | Outra ONG e adotante em edição administrativa | Rejeição e zero alterações |
| Leitura | Catálogo, detalhe e histórico após cada disputa | Última revisão aceita, disponibilidade e projeção restrita consistentes |

Não provocar falha parcial modificando índices ou registros existentes. O mecanismo
de falha controlada deve ser previamente revisado e restrito ao cenário sintético.
Sem mecanismo seguro e autorizado, esse caso permanece bloqueado.

## Execução nativa proposta por cenário

Ainda não executada. A aprovação deve nomear o mecanismo de execução, fontes/hashes,
contas e orçamento de fixtures. A rota administrativa de debug precisa comprovar
uso do rascunho, ausência de exposição/persistência de tokens em traces e escopo do
auth. Sem essas garantias, não criar canário nem executar um runner por suposição.

Para cada disputa: ler a revisão inicial, iniciar exatamente duas requisições
com o mesmo expected_revision usando uma barreira, aguardar ambos os resultados e
reconciliar por GET. Espaçar preparação/leituras e não executar outros pares em
paralelo. Rate limit não é prova de rejeição por conflito; 429/timeout deixam o caso
inconclusivo e exigem leitura, sem repetição automática da escrita.

| Operação | Fixture e oráculo nativo exigidos para liberação |
|---|---|
| Criar pet | PAUSADO, marcador sintético, root e revisão 0 aceitos juntos; erro de segunda inserção não deixa root órfão |
| Editar/disponibilizar/arquivar | Mesma revisão, duas intenções distintas; uma linha (pet_id, revisão+1), nenhum estado híbrido, perdedor rejeitado |
| Perfil institucional | Duas criações com expected_revision -1 e duas edições posteriores; uma revisão por proprietário/versão, retirada continua prevalecendo na leitura |
| Criar solicitação | Mesmo adotante/pet em disputa e disputa com pausa; uma intenção ativa e roteamento consistente |
| Concluir adoção | Dois interesses APROVADOS; um CONCLUIDO, demais ativos RECUSADOS e pet ADOTADO na mesma revisão |
| Iniciar conversa | Disputa com cancelamento; estado aceito e participantes correspondem à revisão vencedora |
| Mensagem e evento | Mesmo client_id/conteúdo, depois client_id com outro conteúdo; um efeito ou rejeição, nunca duas mensagens/notificações |
| Recibo | Cursores fora de ordem e iguais em paralelo; MAX não regride e colisão só confirma após leitura |

Falha parcial controlada: em rascunho exclusivamente de teste, provocar colisão de
uma chave única já reservada para a fixture sintética. Testar erro após revisão e
após roteamento, antes da conclusão da transação. Contar apenas linhas dos IDs
autorizados antes/depois: nenhuma revisão, índice ou notificação parcial deve
persistir. Não editar constraints, funções/recursos produtivos ou registros reais
para provocar erro. O injetor e o inventário exatos precisam de aprovação prévia.

O orçamento base de quatro pets/oito solicitações/40 revisões não inclui fixtures
E. Uma extensão proposta é até duas conversas, seis mensagens e doze recibos/
notificações, apenas após aprovação D/E e contabilização do schema. Não executar
testes de limiar 200/1000 com centenas de registros sem outro orçamento aprovado.
Para testar ramos de limite com sementes artificiais, registrar que isso não
comprova o custo do histórico completo nem o comportamento em escala.

Reversão: interromper novas chamadas, manter flags desligadas e definições de
negação publicadas; conservar rastreabilidade. Arquivar somente fixtures sintéticas
identificadas e previamente autorizadas, sem apagar histórico. Se não existir
operação segura para arquivar, conservar a fixture com status PAUSADO e informar a
pendência. Rollback de definição não desfaz dados; não marcar limpeza como concluída
por apenas restaurar uma Function Stack.

## Evidência sanitizada

Registrar categoria, HTTP, contagem de vencedores, unicidade/consistência e resultado
de limpeza. IDs podem ficar no inventário de limpeza local autorizado; nunca imprimir
tokens, credenciais, textos ou respostas completas. Não guardar hashes de dados
pessoais. Exceção, timeout ou limite de plano exige reconciliar por leitura antes de
repetir qualquer escrita. Não ativar mutações B/D enquanto casos críticos não passarem.

## Crescimento e Free

Cada revisão contém snapshot. As candidatas limitam novas edições, solicitações e
conversas a revisão inferior a 200, com até 100 solicitações históricas por pet.
Um arquivamento posterior e as transições finitas das solicitações existentes
continuam permitidos para não congelar uma adoção em andamento. Conversas têm
até 1000 mensagens e sequência única; recibos não podem regredir. Esses limites
não são uma política de retenção nem prova do comportamento nativo. Medir bytes e custo de
queries/anti-join no workspace e definir orçamento antes da ativação. Não apagar
histórico automaticamente. Leituras e receipts E também consomem registros. Limite
de plataforma ou falha de INSERT deve rejeitar a operação sem sucesso aparente.
