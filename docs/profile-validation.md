# Validação local de perfil — Etapa 23.3.2.7

O responsável informou HTTP 200 para login/perfil ADOTANTE e ONG, isolamento,
estrutura, allowlist, máscaras e headers aprovados. O diagnóstico manual informado
identificou exclusivamente `$.data.phone` na reprovação conservadora da ONG.
Isso é relato do responsável, não nova execução live nesta etapa.

O script anterior aplicava a mesma expressão documental a todos os textos. Uma
sequência de 11 dígitos no telefone acionava a expressão de CPF. A referência exata
está em `backups/local-validation/23327/profile_check_before.py`, com SHA-256 no
manifesto adjacente. O script temporário original e o backup da correção do header
permanecem preservados. A referência não é o comando de validação atual.

## Critérios separados

`scripts/profile_validation.py` é puro, sem HTTP ou persistência, e retorna somente
categoria/caminho. `scripts/profile_check.py` usa esse mesmo validador.

- `ESTRUTURA_JSON`: objetos, tipos, limites, consentimentos e perfil oposto null.
- `ALLOWLIST`: campos exatos por nível, incluindo campos ausentes; nomes extras
  são substituídos por `<campo_nao_permitido>` no relatório.
- `MASCARAS`: null ou formato integral CPF/CNPJ com somente dois dígitos expostos.
- `PADROES_DOCUMENTAIS`: sequências de 11/14 dígitos e formatos tradicionais em
  textos, incluindo description, about_me, preferências e campos inesperados.
- `TELEFONE`: apenas o caminho exato `$.data.phone`, vazio para legado ou 10/11
  dígitos ASCII, conforme normalização do cadastro. Não aceita texto arbitrário,
  documento pontuado, número JSON, Unicode numérico ou 14 dígitos como telefone.

A regra de telefone não altera o contrato/schema do Xano nem comprova DDD ativo,
existência ou titularidade. Uma sequência de 11 dígitos pode ser ambígua; seu
tratamento depende do contexto do campo. Textos livres continuam sob heurística
conservadora, sem exigir dígitos verificadores válidos para sinalizar ocorrência.
Não há exceção para uma chave chamada phone em outro nível da resposta.

## Repetição manual pendente

Validação offline nesta etapa: 66 testes aprovados, sendo 13 regressões novas,
incluindo execução das duas contas com HTTP simulado e erros sanitizados. Sintaxe
Python aprovada nos três arquivos novos; seis mudanças OpenSpec aprovadas em modo
estrito; diff sem erros de whitespace (avisos de normalização LF/CRLF). Hashes da
referência e do backup da correção anterior conferidos. Compile Reflex não repetido:
nenhum componente, estado, serviço ou configuração Reflex foi modificado.

Na raiz do projeto, executar diretamente no PowerShell, sem redirecionar entrada:

```powershell
.venv\Scripts\python.exe -B scripts\profile_check.py
```

Usar somente as duas contas de teste existentes, primeiro ADOTANTE e depois ONG.
E-mail e senha são solicitados sem eco; interrupção ou terminal sem entrada segura
bloqueia a execução. O script faz somente um POST auth/login e um GET account/profile
por conta. Não chama auth/me nem cria/edita registros. Login pode produzir auditoria
nativa existente; não se afirma ausência de efeitos internos da autenticação.
Tokens e respostas ficam em memória; o relatório contém categorias, caminhos seguros,
status HTTP e resultados, sem valores pessoais, documentos, hashes pessoais ou erros
brutos. Não usar transcrição de terminal nem compartilhar credenciais.

A comparação entre contas continua usando IDs somente em memória, com verificação
da identidade correspondente ao login. Headers e todas as categorias precisam passar
nas duas contas. Compartilhar somente a tabela sanitizada. Não executado live pelo
agente nesta etapa; a Etapa 23.4 permanece pendente dessa validação e da revisão da
proposta de integração. Fixtures offline não comprovam funcionamento live, todos
os dados legados ou ausência global de informações pessoais em textos livres.
