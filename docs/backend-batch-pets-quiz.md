# Lotes B/C — candidatas locais de pets e quiz

Não publicados. O inventário remoto ainda contém somente user e event_log. Não
executar workspace push global: há recursos anteriores e rascunhos locais com
estados diferentes. A aprovação do lote A não autoriza estes lotes.

## Recursos preparados

| Lote | Artefatos | Situação |
|---|---|---|
| B | pet.xs, grupo Pets, GET pets, GET pets/{pet_id}, GET ngo/pets, POST ngo/pets, PATCH ngo/pets/{pet_id} | Sintaxe aprovada; execução remota pendente |
| C | quiz_response.xs, grupo Quiz, GET quiz e PUT quiz | Sintaxe aprovada; dependências de implantação pendentes |

Pets inclui características físicas, comportamentais e saúde; bools nullable
representam desconhecido. Status PAUSADO, DISPONIVEL, ARQUIVADO e ADOTADO; o último
não pode ser enviado na edição comum. Referência owner_id a user. Os campos públicos
não incluem contato privado da ONG. Filtros combinam nome, espécie, raça, sexo,
porte, idade, cidade, UF, energia e convivência. Páginas 1–20 itens, ordem data/ID.
POST/PATCH validam entradas no backend e proprietário pelo token. Arquivar usa
status, sem DELETE. Idade numérica é em meses; peso em kg. Taxonomia em
Pet_Finder/domain/pets.py. Sem fotos fictícias.

## Bloqueios antes de aprovar publicação B

- Edição concorrente com conclusão de adoção: db.transaction foi validado, mas
  isolamento serializable/UPDATE condicional não foi aceito na forma consultada.
  Não declarar proteção contra corrida comprovada. PATCH está marcado BLOCKED.
- Fotos: ainda faltam pet_image, validação real de conteúdo/tamanho, upload e
  remoção autorizada. Nenhum upload inseguro foi ativado como substituição.
- ONGs: definir consentimento e dados institucionais públicos; não reutilizar
  telefone/email/endereço privado automaticamente. Diretório não implementado.
- Contrato de paginação/output e nullable precisa de teste runtime autorizado.

## Lote C

quiz_response tem user_id único, versão e answers JSON. GET consulta $auth.id e
projeta somente chaves conhecidas. PUT exige ADOTANTE, valida opções e faz upsert
por user_id. Sem alterar user.adopter_profile; as preferências de compatibilidade
são derivadas das respostas com função pura, sem inferir atributos dos pets.
Localmente há wizard Reflex com 14 etapas (localização cidade/UF separadas),
voltar/avançar/refazer, leitura e salvamento, mensagens reais de resultado e
preservação em falha. Não é exibido por padrão nem afirma persistência sem API.

Ativação somente após aprovação/publicação e teste: configurar a URL HTTPS real do
grupo em XANO_QUIZ_API_BASE_URL e PETFINDER_QUIZ_ENABLED=1. Não inventar canonical.
Resultados com pets reais ainda dependem do catálogo e da integração do algoritmo.

## Procedimento de publicação futura

Novo inventário para colisões/drift; backup seletivo; validar versão exata; criar
tabelas/grupos/endpoints individualmente; verificar schema, índices e referência a
user; reler e comparar. Reversão desativa rotas novas, sem apagar tabelas/records.
Criação de registros em testes, sua restauração e limpeza requerem autorização
separada. Índice único é necessário ao upsert; não removê-lo por conveniência.
