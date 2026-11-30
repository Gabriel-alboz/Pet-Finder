# Proposta para fotos persistentes de pets

## Objetivo

Uma foto por pet, enviada pela ONG proprietária, processada no backend Reflex e
armazenada no Xano. A foto permanece disponível após recarregar a aplicação;
pets sem foto usam a imagem padrão. Cadastro e catálogo mantêm o filtro por dono
e a projeção pública explícita.

## Limite de confiança proposto

1. O Reflex recebe no máximo 5 MiB, decodifica JPEG/PNG/WebP estático, limita a
   16 megapixels, remove metadados e reencodifica com a rotina já existente.
2. O servidor Reflex atesta criptograficamente o hash dos bytes processados,
   `pet_id`, identidade autenticada, prazo curto e nonce. A chave permanece em
   variáveis de ambiente dos servidores; não vai ao navegador nem ao Git.
3. Um endpoint Xano autenticado verifica a assinatura, o vínculo aos bytes e à
   sessão, a validade, o nonce e a propriedade do pet antes de aceitar o arquivo.
   A leitura pública retorna somente a foto associada ao pet e campos permitidos.
4. Armazenar metadados da foto em recurso de dados próprio, com unicidade por
   pet, sem apagar fotos anteriores ou alterar outros atributos do animal.

## Trabalho e critérios para publicação

- Confirmar no plano disponível que o Xano consegue calcular o hash dos bytes
  de um upload, verificar assinatura e impor nonce único. A documentação
  consultada descreve arquivos, SHA-256 de texto e verificação JWS, mas ainda
  não comprova essa cadeia para bytes de arquivo.
- Criar e validar localmente o schema e endpoints, com backups das definições
  existentes e publicação seletiva apenas dos recursos autorizados.
- Testar arquivo inválido, truncado, animado e com metadados, limites, assinatura
  alterada, reutilização de nonce e tentativa de alteração por outra ONG.
- Com uma imagem e um pet demonstrativos autorizados, conferir upload, troca,
  visualização no catálogo e persistência após nova sessão e recarga.
- Tratar falha entre storage e gravação como resultado pendente; não apagar
  arquivos automaticamente. Definir limpeza de órfãos separadamente.

O responsável aprovou a arquitetura. Há candidatos locais em
`staging/photo-upload/`, uma assinatura de curta duração no Reflex e um cliente
e seletor protegidos pela flag `PETFINDER_PET_PHOTOS_ENABLED=0`. O validador
oficial aceitou os candidatos sintaticamente. Após autorização expressa do
responsável, a sondagem sintética foi executada no depurador administrativo:
HTTP 200, mas status `exception` e mensagem classificada como acesso negado.
Não foi possível comprovar gravação/leitura de arquivo nem determinar se um
recurso temporário chegou a ser criado. Nenhum endpoint, tabela ou chave foi
publicado por esta implementação.

Não está comprovado que `base64_decode` preserve bytes arbitrários no recurso
de arquivo, nem que a verificação JWS, expiração, nonce e operação de storage
funcionem no plano atual. O cliente local prepara uma consulta agrupada para o
catálogo e a gestão, mas ela ainda não foi publicada ou validada em execução.
Até validar toda a cadeia, manter a
flag desligada; a compilação e a validação de sintaxe não comprovam operação.
