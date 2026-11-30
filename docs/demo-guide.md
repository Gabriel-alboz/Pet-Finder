# Guia de demonstração acadêmica — Pet Finder

## Evidência atual para apresentação

Para validar fotos apenas no computador da apresentação: dot-source
`scripts/local_photo_validation.ps1` e execute Reflex em modo prod. As fotos e
suas referências ficam em `.local-pet-photos/` e não são compartilhadas com
outras máquinas nem com o Xano. A validação visual e após reinício ainda está
pendente; não afirmar persistência funcional até o responsável confirmá-la.

Foi confirmada pelo responsável a exibição de pets da ONG, a mudança para
disponível, o aparecimento no catálogo e a comparação pelo quiz. Fotos reais
persistentes ainda não estão habilitadas. A listagem de solicitações apresentou
HTTP 500; chat e isolamento entre duas ONGs não têm aceite funcional. Não
apresentar essas funções pendentes como concluídas.

## Estado da demonstração

Os lotes institucionais, pets, adoções e chat foram publicados no workspace 151970/v1. O ambiente demonstrativo foi iniciado por seed idempotente sintético. A execução remota pode ficar limitada por 429; credenciais nunca ficam neste documento nem no repositório.

## Estado observado em 30/11/2026

Instituto Patas do Bem e Projeto Novo Lar autenticaram como ONG. O Instituto
tinha 15 pets próprios, todos fora do conjunto de disponíveis. O Novo Lar
começou com inventário vazio e recebeu cinco pets. Quatro apareceram na
primeira página do catálogo e um ficou pausado.

O perfil do Novo Lar e a lista de conversas responderam HTTP 200.
`GET /requests` respondeu HTTP 500. Nenhuma solicitação ou mensagem foi
criada nesta rodada. Os demais logins demonstrativos continuam sem confirmação.

## Contas sintéticas

O script usa os nomes demonstrativos predefinidos e lê as credenciais locais em
`.demo-secrets.json`, que está ignorado pelo Git.

- 4 ONGs: nomes prefixados `DEMO —` em São Paulo, Campinas, Curitiba e Belo Horizonte.
- 2 adotantes: contas prefixadas `DEMO — Adotante`.
- Contatos usam `example.test` ou endereços sintéticos.

Não compartilhe `.demo-secrets.json`; use o arquivo somente no terminal local autorizado.

## Imagens

Catálogo e detalhes usam SVG locais de demonstração em `assets/demo-pets/`. Essa exibição não comprova upload funcional de ONG. Upload remoto continua pendente.

## Roteiro

1. Inicie: `.` scripts/local_validated_features.ps1 seguido de `reflex run --env prod --single-port`.
2. Faça login com uma conta adotante de `.demo-secrets.json`.
3. Abra Quiz, responda e salve. Compare pets na página do catálogo.
4. Abra um pet demonstrativo disponível e solicite adoção.
5. Faça login com a ONG proprietária.
6. Abra Solicitações, aprove o fluxo até aprovada.
7. Abra Conversar e troque mensagens simples com o adotante.
8. Reabra como ONG e conclua uma adoção em um pet previamente reservado para teste; não use o pet reservado para apresentação viva.
9. Confirme catálogo, dashboard e estado efetivo do pet após a conclusão.

## Limites

- Não usar pet reservado à apresentação em testes prévios.
- Não afirmar upload remoto por usar SVG local.
- Não afirmar conclusão até verificar a adoção real por GET/catalogo.
- Limites 429 do plano Free podem impedir o seed ou jornadas.
- Recuperação de senha e persistência durável continuam fora do fluxo principal.

## Verificação de limitação realizada

Uma única sondagem sintética ao login recebeu HTTP 403 e não informou `Retry-After`, `X-RateLimit-Reset` ou `RateLimit`. A API também informou anteriormente 429/25 solicitações por 20 segundos em chamadas administrativas. O seed foi ajustado para detectar 429 e encerrar sem retry automático. Não realizar execução live até o limite liberar.

## Dados atualmente confirmados

A leitura administrativa confirmou 10 pets remotos e 1 perfil institucional publicado. Não foi confirmada uma conta adotante utilizável nem uma jornada live completa. O número final de ONGs/pets não será apresentado como concluído além do mínimo observado.
## Inventário e seed de demonstração

Confira os acessos em `ACESSOS_DEMONSTRACAO.md` no ambiente local. As
credenciais utilizadas pelo seed vêm de `.demo-secrets.json`. Ambos os arquivos
ficam fora do Git.

O comando abaixo mostra o planejamento sem chamar o Xano.

```powershell
.venv\Scripts\python.exe -B scripts/seed_demo_data.py
```

Para retomar uma ONG fictícia com login confirmado, execute uma organização por
vez. O script lê todas as páginas dos pets próprios, valida o proprietário e
preenche o inventário até cinco registros demonstrativos, preservando os
existentes. Execute apenas uma instância por vez. Em caso de HTTP 429, respeite
o intervalo de `Retry-After` quando informado. Em caso de timeout, confira o
inventário antes de retomar.

```powershell
.venv\Scripts\python.exe -B scripts/seed_demo_data.py --execute --ngo-email demo.novolar@example.test
```

O script autentica contas existentes. Cadastro de novas contas exige
identificadores sintéticos aprovados. Uma senha rejeitada requer confirmação
da conta ou recuperação autorizada antes de retomar. Uma tentativa parcial
pode deixar o pet recém-criado pausado. Confira o vínculo e o estado no painel
da ONG antes de mudar a disponibilidade.
