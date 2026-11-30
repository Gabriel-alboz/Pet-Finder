# Sessão durável e recuperação — decisão pendente

Complemento da revisão: [decisões de segurança](remaining-security-decisions.md).
Inclui a correção local dos serializers de saída e sete regressões sintéticas.
Headers não alcançam hidratação/eventos/pacotes codificados nos cenários cobertos;
os originais ficam no servidor. Nenhum cookie real ou token foi coletado. Isso
não é uma sessão durável nem autorização para colocar Bearer em cookie/localStorage.

A sessão atual permanece privada no servidor Reflex, limitada pela expiração local
e por auth/me. Logout limpa o acesso local, não revoga o token Xano. Não habilitar
"Mantenha-me conectado" colocando Bearer em rx.Cookie ou localStorage.

Para sessão durável, a mudança arquitetural proposta requer cookie de identificador
aleatório opaco HttpOnly/Secure/SameSite, armazenamento compartilhado protegido no
servidor, expiração absoluta e inatividade, rotação no login, revogação no logout,
proteção CSRF e verificação de origem. Persistir Bearer exigiria criptografia e chave
somente no ambiente backend. Definir armazenamento e integração HTTP do Reflex
antes da implementação; o prompt exige aprovação de mudança arquitetural relevante.
Sem decisão aprovada, persistência não foi implementada nem simulada.

| Alternativa | Impacto e dependência |
|---|---|
| Manter sessão privada em memória | Disponível agora; recarga/reconexão não garante continuidade e reinício do servidor perde a sessão. Não oferece Mantenha-me conectado. |
| Identificador HttpOnly com cofre compartilhado | Viável como proposta; requer backend HTTP de cookie/CSRF, armazenamento protegido aprovado, chave backend, rotação e expiração. Nova tabela/configuração fora do escopo B/C. |
| Renovação/revogação no Xano | Depende de recursos e novos contratos de autenticação; não alterar os endpoints atuais sob autorização B/C. Não estender artificialmente a validade do Bearer. |

O `AGENTS.md` exige aprovação explícita de alteração arquitetural. Esse é o motivo
para não introduzir um novo armazenamento de sessão silenciosamente. A limpeza
direta dos estados Reflex e o descarte de respostas antigas já foram implementados
e testados; não equivalem a persistência durável ou revogação global.

Os XanoScripts de reset existentes geram token e atualizam password_reset; a rota
GET request-reset-link tem efeitos, distingue usuário inexistente e constrói URL
de página demo. Não foi chamada nem alterada. Não presumir configuração de entrega
de e-mail só porque util.send_email existe no código. A UI informa indisponibilidade
em vez de link # sem ação ou mensagem fictícia de envio.

Lote futuro: POST com email no corpo; resposta genérica igual para conta existente
e ausente; limite por origem/conta compatível com Free; token aleatório de uso único,
expiração curta, armazenamento protegido, link para rota de reset real, sem email ou
token nos logs; tela nova de troca de senha e invalidação de sessões. E-mail somente
por provedor já autorizado e confirmado, sem contratação paga. Testar entrega,
reuso, expiração, enumeração e revogação com autorização específica antes de ativar.
