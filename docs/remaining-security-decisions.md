# Pendências de segurança — soluções a revisar, não ativadas

Atualização: a arquitetura de atestação foi aprovada pelo responsável e há
candidatos locais. A sondagem sintética autorizada obteve `access denied` no
depurador; não há prova runtime da assinatura, do nonce ou dos bytes. A flag
permanece desligada e os recursos não foram publicados. Ver
[proposta](photo-upload-proposal.md).

Para a apresentação local, foi autorizada alternativa separada: o servidor
Reflex grava somente JPEG reencodificado em diretório ignorado pelo Git, com
nomes aleatórios, índice SQLite e verificação de hash. A gravação reconsulta
identidade e proprietário no Xano; a leitura de fotos indisponíveis exige a
conta proprietária. As fotos transitam como dados de imagem no estado do
navegador já autorizado; a solução depende de um único servidor, disco local,
permissões do sistema e backup externo, não é storage de produção. O teste
real após reinício e o isolamento entre contas ainda estão pendentes.

## Fotos: limite de confiança e armazenamento

`services/images.py` já decodifica/reencoda em Pillow, limita bytes/pixels e remove
metadados. Extensão, MIME ou metadata de upload não comprovam sanitização. O guia
oficial de Xano explica criação de metadata e armazenamento, mas não comprova a
remoção de EXIF ou a impossibilidade de upload direto no contrato deste projeto.
[Referência](https://www.xano.com/learn/content-upload-images-videos-audio-pdfs/).

Alternativas a validar antes de publicar upload:

1. Executar validação/decodificação/reencodificação equivalente no próprio limite
   Xano, se houver recurso comprovado no Free. Testar arquivos truncados, animação,
   MIME falso, limites e metadados; não presumir que criar metadata faça tudo isso.
2. Manter processamento no Reflex e exigir atestação autenticada no Xano. Proposta:
   assinatura/HMAC de digest dos bytes finais, auth.id, pet_id, revisão esperada,
   validade curta e nonce de uso único. O Xano verifica token, proprietário, bytes,
   assinatura e nonce antes do armazenamento. Não aceitar assinatura sem vínculo
   aos bytes nem identidade enviada pelo navegador como autoridade.

A segunda opção requer configuração segura de segredo nos dois servidores,
verificação criptográfica nativa comprovada, schema de uploads/imagens e decisão
arquitetural. Isso não está aprovado pelo simples lote B/C. Não criar chaves em
arquivos nem introduzir upload que possa contornar a assinatura.

Plano de integridade: operações de storage não devem ser presumidas transacionais
com o banco. Definir estado pendente, vínculo por revisão/nonce único, confirmação
e tratamento de órfãos em falhas parciais. Exclusão de órfãos precisa de escopo
explícito, sem apagar fotos/histórico existentes. Testes de upload criam dados e
também exigem autorização. Validar se o input de arquivo já persiste bytes antes
da Function Stack. Até isso ser comprovado, não publicar nem ativar upload.

O Free anuncia 1 GB de imagens com marca d'água e 100 mil registros; não contornar
marca d'água nem presumir storage privado disponível. Sanitização técnica não
remove informações pessoais que façam parte visual da própria fotografia.
[Limites anunciados](https://www.xano.com/pricing/).

## Sessão: evidência específica de Reflex 0.9.12

**Atualização: proteção de saída implementada localmente.** A investigação foi
estendida ao caminho real de serialização: os marcadores sintéticos alcançavam
hidratação e eventos encadeados. No ponto de entrada `Pet_Finder/Pet_Finder.py`,
dois `rx.serializer(..., overwrite=True)` filtram HeaderData e Event. Headers
enviados ao navegador ficam vazios, preservando o formato; eventos mantêm somente
as chaves de navegação previstas pelo framework. Os objetos originais no servidor
não são alterados. O projeto não usa valores de headers no frontend.

Sete regressões verificam hidratação, deltas/reconexão, eventos on-load, pacote
Socket.IO codificado pelo formatter de produção, router aninhado/literal, payloads
e Bearer privado. Nenhum marcador foi encontrado na saída após a correção. Todos
os dados eram sintéticos; não foi observado vazamento de credenciais reais nem
executada inspeção de tráfego de usuário. A extensão usa o mecanismo do Reflex
instalado; não altera código da `.venv`, versão/dependência ou arquitetura. Uma atualização
futura deve repetir esses testes e revisar o ponto de extensão.

Isso remove o bloqueio local identificado na saída do router. Não implementa
cookie HttpOnly, armazenamento de sessão, CSRF, revogação ou persistência durável.
A constatação abaixo descreve o serializer padrão da biblioteca, anterior ao
filtro da aplicação; não deve ser usada como se a aplicação continuasse sem filtro.

Leitura local de `.venv/Lib/site-packages/reflex/istate/storage.py` confirmou que
`rx.Cookie` é armazenamento acessível ao cliente e não oferece argumento HttpOnly.
Não colocar Bearer nele. O código instalado em `reflex/istate/data.py`, função
`_serialize_header_data`, retorna todos os campos de HeaderData, incluindo cookie
e raw_headers. Um probe exclusivamente sintético confirmou retenção de cookie e
Authorization nesse serializador. Nenhum header real foi consultado.

Isso **não comprova vazamento real de credenciais do Pet Finder**: o Bearer atual
fica privado no backend e não foi colocado nesses headers de entrada/cookies pela
aplicação. Porém bloqueia a adoção ingênua de cofre HttpOnly sem revisar o caminho
completo de serialização. A documentação atual descreve exclusão de headers
sensíveis; não transferir essa garantia para a versão instalada sem verificar.
[Documentação atual](https://reflex.dev/docs/utility-methods/router-attributes/),
[client storage](https://reflex.dev/docs/client-storage/overview/).

Antes de sessão durável: aprovar mecanismo HTTP de cookie opaco, cofre compartilhado
criptografado e segredo backend, rotação, CSRF/origem, validade absoluta/inatividade,
revogação e proteção dos headers na hidratação/deltas. Se exigir versão diferente
do framework, revisar a atualização e seus impactos; não alterar dependência ou
vendor silenciosamente. Testar com marcadores sintéticos em todas as saídas,
sem usar cookies ou tokens reais como evidência de depuração.

Logout atual limpa estados e acesso local; não revoga o Bearer Xano. Revogar cookie
de um futuro cofre também não invalida um Bearer já obtido fora dele. Revogação
efetiva de credenciais requer política de tokens no backend e verificação em todos
os endpoints privados, em lote de autenticação separado. Não mudar GET/PATCH de
perfil ou auth existentes dentro de B/C.

## Recuperação de senha

Preservar os endpoints existentes; não chamar o GET de reset com efeito colateral.
Proposta para aprovação separada: POST, resposta indistinguível para conta ausente,
limites compatíveis com Free, token aleatório forte de uso único, hash armazenado,
expiração curta, link real autorizado e consumo atômico. Entrega precisa de provedor
de e-mail já autorizado e comprovado, sem contratar serviço ou simular envio.

Planejar troca de senha e invalidação dos tokens/sessões existentes como uma mesma
política verificável. Não inferir revogação só pela mudança da senha. Testar envio,
enumeração, expiração, reuso, consumo concorrente e logout de outros dispositivos
somente com contas autorizadas. Sem aprovação/configuração, manter indisponível.
