# Lote remoto A - PATCH publicado; validacao funcional de escrita pendente

## Artefato revisável

`xano/api/authentication/account/profile_PATCH.xs`, novo PATCH account/profile no
grupo Authentication 434180, workspace 151970, v1. Não sobrescreve o GET 4113519.
Sintaxe conferida pelo validador oficial; execução runtime ainda não validada.
Cliente/UI locais preparados com escrita desativada por padrão.

## Alteração proposta

Não altera schema ou registros durante publicação. Quando chamado com Bearer, consulta
user por $auth.id, aceita ADOTANTE/ONG e atualiza somente name, phone, address, city,
uf e apresentação/preferências do perfil correspondente. ONG exige description;
ADOTANTE envia about_me e adoption_preferences. Não aceita ID de proprietário,
email, documento, role, account_type ou consentimento como campo editável.
Campos desconhecidos de preferências não são copiados. Preserva demais chaves do
JSON armazenado, incluindo documento; JSON legado não objeto falha sem reescrever.

Telefone deve ser ASCII 10/11 dígitos; UF válida; limites nome 200, endereço 300,
cidade 120, about_me 1000, descrição ONG 2000 e descrição de preferência 1000.
Listas limitadas a 20 textos, cada um até 50. Resposta fixa `data.updated=true`.
Headers no-store/private e Vary Authorization, history=0 para minimizar intermediários.
Configurações efetivas de histórico/cache devem ser conferidas após publicação.

## Limitações e risco de concorrência

O PATCH expressa substituição do conjunto editável enviado, não atualização de
campos omitidos. JSON é lido e reconstruído em memória; requisições concorrentes
podem sobrescrever alterações de apresentação/preferências por última escrita.
Uma alteração administrativa simultânea de identidade no mesmo JSON também exige
coordenação; não executar manutenção de identidade durante edição de perfil.
Não se declara controle otimista de versão, lock ou teste de concorrência aprovado.
Esse lote não publica contatos nem implementa edição de identidade/consentimento.

## Procedimento antes de escrever remotamente

1. Obter autorização explícita exclusivamente para criar/publicar esse PATCH.
2. Novo GET administrativo: confirmar workspace/grupo/branch, ausência de colisão
   PATCH, user schema compatível e nenhuma alteração concorrente nos contratos.
3. Preservar definições atuais afetadas em snapshot com hashes, sem dados/segredos.
4. Validar a versão exata e criar somente o novo endpoint pela Meta API seletiva,
   com cache desligado; conferir GET existente e demais endpoints inalterados.
5. Reler publicado e comparar código/configurações; não executar PATCH funcional
   sem autorização separada para teste de escrita.

## Reversão e teste

Reversão de publicação: desativar seletivamente o novo endpoint, se autorizado,
preservando registros. Não restaurar banco ou sobrescrever GET. Se PATCH já foi
executado, definições não revertem registros: teste deve usar contas autorizadas,
valores não identitários conhecidos e restauração manual previamente aprovada.

Matriz necessária: ambos os perfis, dados persistidos após nova consulta, tipo
incompatível, token ausente/inválido, injeção de role/email/documento/owner, UF e
telefone inválidos, limite de texto/listas, preservação de JSON/documentos e ausência
de exposição na resposta. Offline e sintaxe não substituem esses testes.

## Ativação local posterior

Após matriz GET aprovada: `PETFINDER_PROFILE_READ_ENABLED=1` habilita a nova leitura
em Configurações; sem a variável a prévia anterior continua. Após publicação e teste
PATCH aprovados: `PETFINDER_PROFILE_WRITE_ENABLED=1` habilita edição. Reiniciar o
Reflex prod local. Não ativado automaticamente nesta etapa. Formulário não limpa os
campos após erro; mensagem não presume falha definitiva quando há timeout depois
de uma possível gravação. Consultar o perfil antes de repetir para evitar ambiguidades.


## Publicacao efetiva em 26/11/2026

Autorizacao explicita recebida para este lote. PATCH publicado: 4138794. Snapshot e confirmacao em backups/xano-definitions/20261126T142933Z-batch-a-profile. GET, outros endpoints e schema preservados. Nenhum teste funcional de escrita executado. Leitura ativa por padrao; escrita desativada ate matriz autorizada. Ver docs/profile-edit-validation.md. Esta secao atualiza os gates historicos acima.
