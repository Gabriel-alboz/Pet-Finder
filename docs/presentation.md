# Roteiro acadêmico e portfólio — estado parcial verificável

## Problema e objetivo
Conectar adotantes e ONGs para descoberta e adoção responsável, reduzindo fragmentação
de informações e preservando privacidade, histórico e autorização por conta.
Público: interessados em adotar e organizações responsáveis pelos animais.

## Tecnologias e arquitetura
Reflex/Python → REST HTTPS → Xano/user e event_log. Git e OpenSpec para histórico e
contratos. Frontend exclusivamente Reflex, Design System roxo e menu responsivo.
Diagrama e limites em architecture.md; modelo conceitual não é banco já existente.

## Demonstração autorizada hoje
1. Mostrar as telas existentes de login/cadastro sem criar usuários reais automaticamente.
2. Entrar com conta existente somente pelo responsável; mostrar Home e navegação.
3. Mostrar logout e proteção de rota, identificando que revogação remota ainda não existe.
4. Executar a matriz manual de perfil com ambas as contas; apresentar somente resultados
   sanitizados. Ativar leitura na interface apenas após essa matriz ser aprovada.
5. Mostrar testes sintéticos do algoritmo com score/cobertura e motivos, claramente como
   testes unitários, sem apresentar fixtures como animais de ONGs reais.
6. Explicar lotes pendentes. Não demonstrar chat, solicitações, upload, notificações ou
   dashboard com conteúdo fabricado ou números fixos.

## Demonstração completa futura (ainda não validada)
ADOTANTE: cadastro autorizado → login → quiz opcional → catálogo real → match com
cobertura → detalhes → solicitação → chat → acompanhamento. ONG: login → pets/fotos →
solicitações → análise → comunicação → conclusão atômica e indicadores reais.
Essas jornadas dependem de contratos/publicações e dados de demonstração autorizados.

## Quiz e algoritmo
Wizard local por etapas, versão única por adotante no modelo candidato. Espécie,
porte, energia, residência, convivência, idade e localização somam 100 pontos.
Ausência de evidência reduz cobertura; impedimentos explícitos impedem recomendação.
Não é garantia de sucesso da adoção. Ver matching.md para fórmula e limitações.

## Segurança e resultados
Tokens privados, campos mascarados, estado de senha de cadastro privado, allowlists,
erros sanitizados, checks de propriedade e testes offline. Resultados executados e
limitações atuais estão em finalization-progress.md. Não afirmar inspeção visual,
concorrência ou operação ponta a ponta que ainda não tenham evidência.

## Limitações e próximos passos
Free/v1 sem isolamento, aprovação remota por lote, concorrência de adoção, upload seguro,
consentimento público, persistência/revogação de sessão, recuperação de senha real,
catálogo integrado, chat e notificações. Não incluir credenciais ou dados pessoais
nos slides, vídeo, prints ou repositório. Dados de demo somente em fixtures locais
ou carga remota previamente autorizada com plano de limpeza.
