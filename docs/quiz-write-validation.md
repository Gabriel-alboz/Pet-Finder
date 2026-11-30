# Quiz — plano de escrita controlada, ainda não autorizado

## Conta atual sem resposta anterior

O responsável confirmou GET sem resposta salva. A leitura está liberada no preset
local (`PETFINDER_QUIZ_READ_ENABLED=1`), com salvamento desativado. O wizard,
cliente GET/PUT, cálculo determinístico, cobertura de atributos e impedimentos
permanecem implementados; recomendações usam somente pets consultados e a primeira
página, nunca um ranking global. Falta validar dados preenchidos e persistência.

Novo procedimento `scripts/validate_quiz_create_manual.py`: por padrão autentica
somente ADOTANTE, confirma identidade pelo perfil e consulta quiz, sem PUT. Importar
não faz HTTP. Credenciais ocultas, token em memória, saída apenas categórica.
Não foi executado pelo agente.

**Autorização necessária antes do modo de criação:** uma conta de teste existente,
um registro `quiz_response` sintético **retido**, no máximo um PUT e seis chamadas
(login, perfil, GET inicial, GET prévio, PUT e GET final). Nenhum DELETE. Fechar
outros editores: o PUT não tem CAS; a releitura não elimina concorrência. Não usar
conta com respostas reais. Se o quiz existir, a operação para sem alterar nada.
Exige frase oculta `CRIAR E MANTER QUIZ SINTETICO`. Timeout não repete PUT; um GET
que observa a fixture não transforma o ACK indeterminado em confirmação. Divergência
ou erro mantém resultado inconclusivo e não inicia recuperação por escrita.

```powershell
. .\scripts\local_validated_features.ps1
# Somente leitura (não é necessário repetir a consulta já aprovada):
.venv\Scripts\python.exe -B scripts/validate_quiz_create_manual.py
# SOMENTE após autorização específica de criação/retenção:
.venv\Scripts\python.exe -B scripts/validate_quiz_create_manual.py --create-and-retain
```

O plano abaixo para quiz preexistente é alternativo; não se aplica à ausência atual.

Preservar GET 4138878 e PUT 4138879. Nenhum PUT foi executado pelo agente. O script
de leitura B/C não contém o PUT no registro de endpoints e não testa gravação.

Leitura pode ser ativada separadamente, **após critérios de GET aprovados**, por
`PETFINDER_QUIZ_READ_ENABLED=1`, mantendo `PETFINDER_QUIZ_ENABLED=0`. A flag legada
continua sendo o quiz completo, incluindo salvamento, e exige aceitação de PUT.
O modo somente leitura reutiliza o cliente/estado, mostra respostas salvas ou
ausência e permite comparação na Home sem gravar. Somente leitura foi liberada no preset local; escrita permanece 0.
O estado agora rejeita respostas de uma geração anterior, mesmo se a sessão tiver
o mesmo ID/token sintético; ausência confirmada não é exibida como rascunho salvo.

## Impedimento de restauração

Se GET retorna `data: null`, um PUT criará um registro. Não existe DELETE aprovado
para desfazer essa criação. Logo, **não iniciar teste de escrita nesse cenário**
sem autorização explícita de criação/retenção de fixture sintética ou um plano
administrativo de limpeza aprovado separadamente. Não criar usuários novos.

Com quiz preexistente, pode-se restaurar respostas, mas `updated_at` será alterado
pela gravação/restauração. Não prometer restauração integral do registro ou reescrever
metadados administrativos para esconder o teste. Esse efeito deve constar na autorização.

## Escopo a aprovar

Uma conta ADOTANTE de teste existente, respostas originais em memória e até três
PUTs: uma alteração sintética mínima, a restauração e uma rejeição de enum inválido.
Não alterar user, dados de identidade ou preferências fora de quiz_response.
Autorizar uma repetição de restauração somente se a primeira ficar inconclusiva;
consultar antes de repetir. Usar terminal local, sem eco, logs ou transcrição.

1. Confirmar identidade pelo login/perfil e GET quiz; rejeitar legado não reversível.
2. Preservar respostas originais em memória e mostrar somente o caminho a alterar,
   por exemplo `$.data.answers.activity_level`, sem o valor.
3. Pedir consentimento antes de qualquer escrita; reler o original para detectar drift.
   Fechar outros editores. O PUT atual não oferece compare-and-swap: leitura anterior
   à escrita não elimina corrida com outro editor. Com edição concorrente, interromper.
4. Alterar um enum comportamental para outro valor permitido, mantendo o restante.
   Confirmar ack booleano, reler e comparar todas as respostas em memória.
5. Restaurar o original em finally e confirmar por GET. Após timeout, considerar
   que o servidor pode ter gravado. Restaurar somente se a alteração própria for
   reconhecível; divergência concorrente exige intervenção e não sobrescrita.
6. Testar enum inválido no backend somente no escopo aprovado, usando transporte
   direto porque o cliente local bloqueia esse payload. Esperar 400/422 e respostas
   inalteradas. Aceitação inesperada reprova e exige restauração controlada, sem
   imprimir a resposta inválida. Não usar campos de identidade como ataque.
7. Validar a Home com quiz ausente/presente e falta de atributos do pet. Explicitar
   cobertura, impedimentos e ordenação limitada à primeira página.

PUT com ONG pode criar um registro indevido se a autorização estiver defeituosa;
por isso a tentativa negativa exige escopo de escrita/limpeza próprio e payload
totalmente sintético. GET rejeitado para ONG não prova a rejeição do PUT.
Isolamento entre adotantes requer outra conta de teste existente autorizada; não
considerar uma única conta prova global. Não ativar C antes da matriz aprovada.
