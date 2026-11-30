# Matriz funcional B/C somente leitura

## Resultado relatado pelo responsável — 27/11/2026

**22 chamadas, zero reprovações, 13 pendências**;
`LEITURAS_SEM_REPROVACOES_COM_COBERTURA_PENDENTE`. Leitura e headers aprovados nos
GETs 4138884 (catálogo), 4139043 (diretório), 4138904 (pets próprios), 4138947
(dashboard), 4139045 (institucional próprio), 4138878 (quiz); restrições de acesso
verificadas aprovadas. O agente não repetiu essas chamadas.

Não comprovados: detalhes/filtros sem pets, ONG publicada, próximo bloco, pet
privado, segunda ONG, segundo adotante, quiz preenchido e qualquer escrita do quiz.
O preset local libera primeiro bloco sem filtros, dashboard e leituras próprias,
mantendo descoberta avançada e escritores desativados. Eventos diretos também
respeitam os bloqueios, além dos botões. A UI mostra ausência real; não cria fixtures.

Para ampliar cobertura, aprovar B-TESTE e publicação institucional controlada,
usar contas de teste existentes adicionais e o plano de quiz abaixo. Não é
necessário repetir agora a matriz vazia ou as edições de perfil aprovadas.
As instruções históricas abaixo permanecem disponíveis para a futura ampliação.

Atualização de 27/11/2026: reutilizado o script existente, sem recriar endpoints
ou fazer chamadas funcionais. O procedimento PowerShell abaixo já configura as
quatro URLs e executa toda a matriz. Digitar VALIDAR LEITURAS na confirmação oculta
e informar apenas credenciais locais das contas existentes. Não é necessário
rodar --edit ou --extra-fields para executar esta matriz de leitura.

O script agora emite RESUMO_LEITURAS com números de chamadas/reprovações/pendências
e retorna código 1 se houver reprovação. Código 0 não significa cobertura integral:
consultar os eventos PENDENTE e o resumo. Ausência de pets/ONGs/quiz salvo não
aprova filtros, detalhes, paginação, persistência ou isolamento de mesma categoria.
Outra ONG e outro adotante continuam necessários para ampliar a prova de
isolamento desses domínios. Não há escrita de quiz, perfil institucional ou pets.
Resultados reais ainda precisam ser enviados pelo responsável de forma sanitizada.

Regressões e verificações locais desta continuação: suíte completa com 287 testes
aprovados, zero falhas; sete OpenSpec estritos e três compilações Reflex aprovados.
Os testes do harness usam MockTransport e fixtures sintéticas; não representam
execução real dos endpoints. Nenhuma credencial, token ou resposta foi persistida.

Não houve autenticação de contas ou chamada funcional nesta continuação. Executar
somente com autorização específica e as duas contas de teste existentes. Não
ativar flags por resultado offline, publicação ou resposta vazia.

## Procedimento seguro

O script `scripts/validate_domain_reads_manual.py` não executa HTTP, autenticação
ou prompts ao importar com `runpy.run_path()`. Exige argumento de autorização e
confirmação oculta antes de pedir credenciais. O login reutiliza o procedimento
existente: POST auth/login e GET account/profile para identidade/tipo/e-mail,
sem auth/me. Essas chamadas podem gerar auditoria nativa.

Depois disso, chamadas de domínio são exclusivamente GET, em uma lista fixa de
IDs/rotas dos grupos publicados. URLs são conferidas contra as quatro canonicals
conhecidas de 151970/v1. Não seguem redirecionamentos. Não há escrita em arquivos,
respostas completas, valores pessoais, hashes de dados ou tokens na saída.

O relatório contém apenas ID de endpoint, categoria e caminho fixo `$.data`.
Listagens de catálogo/diretório são executadas primeiro com ADOTANTE e depois com
ONG, nessa ordem; as demais verificações seguem a tabela abaixo. Não inferir papel
ou identidade a partir de valores pessoais nem incluir esses valores no relatório.
Valores continuam em memória, inclusive filtros derivados de registros observados.
Há intervalo de três segundos e teto de 64 GETs; 429/5xx interrompem sem retry.
Evitar outros clientes durante a validação. O Free anuncia 10 chamadas/20 segundos;
isso não garante capacidade para todas as chamadas concorrentes de uma aplicação.
[Fonte oficial](https://www.xano.com/pricing/).

```powershell
$env:XANO_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1'
$env:XANO_PETS_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:Taw_TLZq:v1'
$env:XANO_ORGANIZATIONS_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:A7eXLPWX:v1'
$env:XANO_QUIZ_API_BASE_URL = 'https://x8ki-letl-twmt.n7.xano.io/api:NRr6mqHV:v1'
.venv\Scripts\python.exe -B scripts/validate_domain_reads_manual.py --authorized-read-only
```

Não usar transcrição do terminal nem logs HTTP. Compartilhar somente as categorias.
Nenhuma credencial administrativa é necessária. O script não modifica flags.

## Cobertura preparada

| Endpoint | Verificação | Limite |
|---|---|---|
| 4138884 GET pets | Projeção fechada, disponíveis, filtros espécie/UF, próxima página, entrada inválida | Falta de registros ou segunda página deixa cobertura pendente |
| 4138886 GET pets/{pet_id} | ID observado, disponível; adotante rejeitado em pet privado conhecido da ONG | Não adivinhar IDs, não prova isolamento entre duas ONGs |
| 4138904 GET ngo/pets | Todos os proprietários correspondem à ONG autenticada; adotante/sem token rejeitados | Segunda ONG é necessária para ampliar isolamento |
| 4138947 GET ngo/dashboard | Cinco inteiros, partição consistente; acesso somente ONG | Zero não prova contagem sob dados/concorrência |
| 4139043 GET organizations | Campos públicos, cursor, disponibilidade, filtros cidade/UF, cursor inválido | Blocos vazios e alterações concorrentes limitam a conclusão |
| 4139044 GET organizations/{ngo_id} | ID observado e apresentação pública estrita | Sem publicação opt-in, detalhe não é exercitado |
| 4139045 GET ngo/public-profile | Contrato próprio, defaults e controle de papel | Outra ONG é necessária para comparação de dados privados |
| 4139046 GET organizations/{ngo_id}/pets | Disponibilidade e vínculo dos pets | Sem dados relacionados, vínculo funcional não é comprovado |
| 4138878 GET quiz | Contrato versionado do adotante, null explícito, ONG/sem token rejeitados | Persistência/escrita e segundo adotante não são exercitados |

Respostas positivas também exigem Cache-Control private/no-store e
Vary: Authorization. O script não lê corpos de rejeição para imprimir diagnósticos.
Rejeição de papel exige 403; um 401 de sessão expirada não comprova autorização
correta do papel. Mudança concorrente pode tornar detalhe/filtro inconclusivo.

Saída sem reprovações permanece **com cobertura pendente**. Não é uma aprovação
de jornadas, upload, ranking global ou todos os cenários de isolamento. A inspeção
visual da Home, filtros, sessão, erros e navegação continua manual, após critérios
de ativação. Ver também `quiz-write-validation.md` e `concurrency-manual-plan.md`.
