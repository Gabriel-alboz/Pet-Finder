"""Protected communication screens and session-scoped chat refresh."""
import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import time
from uuid import uuid4
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.services import communication as api
from Pet_Finder.services.xano import XanoSessionExpired, XanoCapacityError

NOTICE_LABELS = {"NOVA_MENSAGEM": "Nova mensagem", "NOVA_SOLICITACAO": "Nova solicitação de adoção", "EM_ANALISE": "Solicitação em análise",
                 "APROVADA": "Solicitação aprovada", "RECUSADA": "Solicitação recusada", "SOLICITACAO_CANCELADA": "Solicitação cancelada", "CONCLUIDA": "Adoção concluída"}


@dataclass
class Conversation:
    conversation_id: int
    title: str
    unread_count: int | None
    participant_name: str


@dataclass
class Message:
    message_id: int
    content: str
    own: bool
    sent_at: str


@dataclass
class Notice:
    notification_id: int
    kind: str
    conversation_id: int
    request_id: str
    read: bool
    label: str = ""


class CommunicationState(rx.State):
    conversations: list[Conversation] = []
    messages: list[Message] = []
    notifications: list[Notice] = []
    conversation_id: int = 0
    conversation_page: int = 1
    conversation_next: int = 0
    notification_page: int = 1
    notification_next: int = 0
    unread_count: int = 0
    chat_unread: int = 0
    unread_loaded: bool = False
    draft: str = ""
    send_pending: bool = False
    counterparty_name: str = ""
    loading: bool = False
    error: str = ""
    notice: str = ""
    _owner: int = 0
    _token: str = ""
    _generation: int = 0
    _last_refresh: float = 0
    _pending_id: str = ""
    _pending_content: str = ""
    _chat_poll_generation: int = 0

    @rx.event
    def clear_local(self):
        self._chat_poll_generation += 1
        self._generation += 1
        self.conversations, self.messages, self.notifications = [], [], []
        self.conversation_id = self.unread_count = self.chat_unread = 0
        self.unread_loaded = False
        self.conversation_page = self.notification_page = 1
        self.conversation_next = self.notification_next = 0
        self.draft = self.error = self.notice = ""
        self.counterparty_name = ""
        self._owner, self._token, self.loading = 0, "", False
        self._pending_id = self._pending_content = ""
        self.send_pending = False
        self._last_refresh = 0

    async def _context(self):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            return None
        if self._owner != auth._user_id or self._token != auth._auth_token:
            self.clear_local()
            self._owner, self._token = auth._user_id, auth._auth_token
        if os.getenv("PETFINDER_COMMUNICATION_ENABLED", "") != "1":
            self.error = "Comunicação ainda não está disponível."
            return None
        return auth

    def _accept(self, auth, token, generation):
        if token != auth._auth_token or generation != self._generation or self._owner != auth._user_id:
            return False
        if not auth.can_view_home:
            raise XanoSessionExpired()
        return True

    @rx.event
    def set_draft(self, value: str):
        if isinstance(value, str) and len(value) <= 2000:
            self.draft = value

    @rx.event
    async def load_conversations(self, page: int = 1):
        auth = await self._context()
        if not auth or self.loading:
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error = True, ""
        yield
        try:
            data = await api.conversations(token, page)
            if self._accept(auth, token, generation):
                self.conversations = [Conversation(item["id"], item["pet_name"], item["unread_count"], item["participant_name"]) for item in data["items"]]
                self.conversation_page, self.conversation_next = page, data["nextPage"] or 0
                for conversation in self.conversations:
                    if conversation.conversation_id == self.conversation_id:
                        self.counterparty_name = conversation.participant_name
                        break
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error, self.conversations = "Não foi possível carregar as conversas.", []
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event(background=True)
    async def poll_chat(self):
        from Pet_Finder.home import HomeState
        from Pet_Finder.Pet_Finder import app
        async with self:
            auth = await self._context()
            if not auth:
                return
            self._chat_poll_generation += 1
            poll_generation = self._chat_poll_generation
            token = auth._auth_token
        async with self:
            async for _ in self.load_conversations(1):
                pass
        refresh_list = False
        while True:
            await asyncio.sleep(30)
            follow_up = None
            async with self:
                auth = await self.get_state(LoginState)
                home = await self.get_state(HomeState)
                if (poll_generation != self._chat_poll_generation or home.active_section != "chats"
                        or not auth.can_view_home or auth._auth_token != token):
                    return
                if self.router.session.client_token not in app.event_namespace.token_to_sid:
                    return
                if self.conversation_id and not refresh_list:
                    refresh = self.refresh_messages("new")
                else:
                    refresh = self.load_conversations(self.conversation_page)
                async for event in refresh:
                    if event is not None:
                        follow_up = event
            if follow_up is not None:
                yield follow_up
            refresh_list = not refresh_list

    @rx.event
    async def select_conversation(self, conversation_id: int):
        auth = await self._context()
        if not auth or self.loading or type(conversation_id) is not int or not any(c.conversation_id == conversation_id for c in self.conversations):
            return
        if conversation_id == self.conversation_id:
            return
        if self._pending_id:
            self.error = "Confirme o envio pendente antes de trocar de conversa."
            return
        if self.draft.strip():
            self.error = "Envie ou apague o rascunho antes de trocar de conversa."
            return
        self._generation += 1
        self.conversation_id, self.messages, self.draft = conversation_id, [], ""
        self.counterparty_name = next(c.participant_name for c in self.conversations if c.conversation_id == conversation_id)
        self._pending_id = self._pending_content = ""
        self._last_refresh = 0
        async for event in self.refresh_messages():
            yield event

    @rx.event
    async def refresh_messages(self, mode: str = "new"):
        auth = await self._context()
        if not auth or not self.conversation_id or self.loading or mode not in {"new", "older", "latest"}:
            return
        # Applies to refreshes triggered by both the user and the chat timer.
        if time.monotonic() - self._last_refresh < 6:
            self.notice = "Aguarde alguns segundos para atualizar novamente."
            return
        self._last_refresh = time.monotonic()
        token, generation, conversation_id = auth._auth_token, self._generation, self.conversation_id
        after = self.messages[-1].message_id if self.messages and mode == "new" else 0
        before = self.messages[0].message_id if self.messages and mode == "older" else 0
        self.loading, self.error = True, ""
        yield
        try:
            items = await api.messages(token, conversation_id, after, before_id=before)
            if self._accept(auth, token, generation) and conversation_id == self.conversation_id:
                batch = [Message(item["id"], item["content"], item["sender_id"] == auth._user_id,
                                 datetime.fromtimestamp(item["created_at"] / 1000, timezone.utc).strftime("%d/%m %H:%M UTC")) for item in items]
                if mode == "latest":
                    self.messages = batch
                elif mode == "older":
                    self.messages = (batch + self.messages)[:100]
                else:
                    self.messages = (self.messages + batch)[-100:]
                self.notice = "Mais mensagens podem existir; atualize para carregar o próximo bloco." if len(batch) == 20 else "Histórico atualizado."
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível atualizar o histórico."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def send(self):
        async for event in self._send(False):
            yield event

    @rx.event
    async def retry_pending(self):
        async for event in self._send(True):
            yield event

    async def _send(self, reconcile):
        auth = await self._context()
        if not auth or not self.conversation_id or self.loading:
            return
        if self._pending_id:
            if not reconcile and self.draft.strip() != self._pending_content:
                self.error = "Confirme o envio pendente antes de enviar outro texto. Seu novo rascunho foi preservado."
                return
            content = self._pending_content
        else:
            if reconcile or not self.draft.strip():
                return
            content = self.draft.strip()
            if len(content) > 2000 or "\x00" in content:
                self.error = "Confira o texto da mensagem e o limite de 2.000 caracteres."
                return
            self._pending_id, self._pending_content = str(uuid4()), content
        self.send_pending = True
        token, generation, conversation_id = auth._auth_token, self._generation, self.conversation_id
        self.loading, self.error = True, ""
        yield
        try:
            await api.send_message(token, conversation_id, content, self._pending_id)
            if self._accept(auth, token, generation) and conversation_id == self.conversation_id:
                if self.draft.strip() == content:
                    self.draft = ""
                self._pending_id = self._pending_content = ""
                self.send_pending = False
                self.notice = "Mensagem recebida pelo serviço. Atualize o histórico."
        except XanoCapacityError as error:
            if token == auth._auth_token and generation == self._generation:
                # The fixed capacity error is a definite precondition rejection,
                # not an uncertain transport acknowledgement. Do not trap users
                # in an unsendable intent; the draft stays available for review.
                self._pending_id = self._pending_content = ""
                self.send_pending = False
                self.error = str(error)
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível confirmar o envio. O texto e o identificador foram preservados; consulte o histórico."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def load_notifications(self, page: int = 1):
        auth = await self._context()
        if not auth or self.loading:
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error = True, ""
        yield
        try:
            data = await api.notifications(token, page)
            if self._accept(auth, token, generation):
                self.notifications = [Notice(n["id"], n["kind"], n["conversation_id"] or 0, n["request_id"] or "", n["read"], NOTICE_LABELS[n["kind"]]) for n in data["items"]]
                self.notification_page, self.notification_next = page, data["nextPage"] or 0
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error, self.notifications = "Não foi possível carregar as notificações.", []
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def mark_read(self, notification_id: int = 0):
        auth = await self._context()
        if not auth or self.loading:
            return
        if notification_id and not any(n.notification_id == notification_id for n in self.notifications):
            return
        if not notification_id and not self.messages:
            return
        token, generation = auth._auth_token, self._generation
        self.loading = True
        yield
        try:
            if notification_id:
                await api.mark_notification_read(token, notification_id)
            else:
                await api.mark_conversation_read(token, self.conversation_id, self.messages[-1].message_id)
            if self._accept(auth, token, generation):
                self.notice = "Leitura confirmada."
                if notification_id:
                    self.notifications = [Notice(n.notification_id, n.kind, n.conversation_id, n.request_id, True, n.label) if n.notification_id == notification_id else n for n in self.notifications]
                    self.unread_loaded = False
                else:
                    self.conversations = [Conversation(c.conversation_id, c.title, None, c.participant_name) if c.conversation_id == self.conversation_id else c for c in self.conversations]
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível confirmar a leitura."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def refresh_count(self):
        auth = await self._context()
        if not auth or self.loading:
            return
        token, generation = auth._auth_token, self._generation
        self.unread_loaded = False
        try:
            count = await api.unread(token)
            if self._accept(auth, token, generation):
                self.unread_count = count
                self.unread_loaded = True
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                return rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar a contagem."

    @rx.event
    async def start_for_request(self, request_id: str):
        async for event in self._start_chat(request_id=request_id):
            yield event

    @rx.event
    async def start_for_pet(self, pet_id: int):
        if os.getenv("PETFINDER_PET_CHAT_ENABLED", "") != "1":
            return
        async for event in self._start_chat(pet_id=pet_id):
            yield event

    async def _start_chat(self, *, request_id=None, pet_id=None):
        auth = await self._context()
        if not auth or self.loading or (pet_id is not None and auth._account_type != "ADOTANTE"):
            return
        if self._pending_id or self.draft.strip():
            self.error = "Confirme o envio pendente ou limpe o rascunho antes de abrir outra conversa."
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error = True, ""
        refresh = False
        yield
        try:
            if pet_id is None:
                conversation_id = await api.start_conversation(token, request_id)
            else:
                conversation_id = await api.start_pet_conversation(token, pet_id)
            if self._accept(auth, token, generation):
                from Pet_Finder.home import HomeState
                if conversation_id != self.conversation_id:
                    self.conversation_id, self.messages = conversation_id, []
                    self.counterparty_name = ""
                    self._last_refresh = 0
                self.notice = "Conversa confirmada."
                refresh = True
                yield HomeState.open_section("chats")
        except XanoCapacityError as error:
            if token == auth._auth_token and generation == self._generation:
                self.error = str(error)
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível confirmar a conversa. Atualize antes de repetir."
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation and token == auth._auth_token:
            yield CommunicationState.load_conversations(1)
            yield CommunicationState.refresh_messages("latest")


def feedback():
    return rx.vstack(rx.cond(CommunicationState.error != "", rx.text(CommunicationState.error, color="#B91C1C", role="alert")),
                     rx.cond(CommunicationState.notice != "", rx.text(CommunicationState.notice, color="#5B21B6", role="status")))


def chats_view(heading):
    return rx.vstack(heading("Chats", "Conversas privadas com participantes autorizados."),
        rx.button("Atualizar conversas", on_click=CommunicationState.load_conversations(1), loading=CommunicationState.loading, color_scheme="purple"), feedback(),
        rx.cond((CommunicationState.conversations.length() == 0) & ~CommunicationState.loading, rx.text("Nenhuma conversa carregada.", color="#6B7280")),
        rx.foreach(CommunicationState.conversations, lambda c: rx.button(rx.hstack(rx.text(c.title), rx.text(rx.cond(c.participant_name != "", c.participant_name, "Nome indisponível")), rx.cond(c.unread_count != None, rx.badge(c.unread_count.to(str), color_scheme="purple"))), on_click=CommunicationState.select_conversation(c.conversation_id), disabled=CommunicationState.loading, variant="soft")),
        rx.hstack(rx.button("Anterior", on_click=CommunicationState.load_conversations(CommunicationState.conversation_page - 1), disabled=(CommunicationState.conversation_page <= 1) | CommunicationState.loading),
                  rx.button("Próxima", on_click=CommunicationState.load_conversations(CommunicationState.conversation_next), disabled=(CommunicationState.conversation_next == 0) | CommunicationState.loading)),
        rx.cond(CommunicationState.conversation_id > 0, rx.vstack(
            rx.foreach(CommunicationState.messages, lambda m: rx.vstack(rx.text(rx.cond(m.own, "Você", rx.cond(CommunicationState.counterparty_name != "", CommunicationState.counterparty_name, "Participante da conversa")), font_weight="600"), rx.text(m.content, white_space="pre-wrap"), rx.text(m.sent_at, size="1", color="#6B7280"),
                background=rx.cond(m.own, "#F5F3FF", "#FFFFFF"), border="1px solid #E5E7EB", border_radius="0.9rem", padding="1rem", width="100%")),
            rx.hstack(rx.button("Atualizar / carregar mais", on_click=CommunicationState.refresh_messages("new"), disabled=CommunicationState.loading),
                      rx.button("Marcar histórico como lido", on_click=CommunicationState.mark_read(0), disabled=CommunicationState.loading | (CommunicationState.messages.length() == 0))),
            rx.hstack(rx.button("Mensagens anteriores", on_click=CommunicationState.refresh_messages("older"), disabled=CommunicationState.loading | (CommunicationState.messages.length() == 0)),
                      rx.button("Últimas mensagens", on_click=CommunicationState.refresh_messages("latest"), disabled=CommunicationState.loading)),
            rx.text_area(value=CommunicationState.draft, on_change=CommunicationState.set_draft, max_length=2000, placeholder="Escreva sua mensagem", width="100%"),
            rx.cond(CommunicationState.send_pending, rx.button("Confirmar envio pendente", on_click=CommunicationState.retry_pending, disabled=CommunicationState.loading, variant="soft", color_scheme="purple")),
            rx.button("Enviar", on_click=CommunicationState.send, disabled=CommunicationState.loading | (CommunicationState.draft == ""), color_scheme="purple"), width="100%", spacing="3")),
        width="100%", align="stretch", spacing="4")


def notifications_view(heading):
    from Pet_Finder.home import HomeState
    return rx.vstack(heading("Notificações", "Atualizações destinadas exclusivamente à sua conta."),
        rx.hstack(rx.button("Atualizar notificações", on_click=CommunicationState.load_notifications(1), loading=CommunicationState.loading, color_scheme="purple"),
                  rx.button("Consultar não lidas", on_click=CommunicationState.refresh_count), rx.cond(CommunicationState.unread_loaded, rx.badge(CommunicationState.unread_count, color_scheme="purple"))), feedback(),
        rx.foreach(CommunicationState.notifications, lambda n: rx.vstack(rx.text(n.label),
            rx.hstack(rx.button(rx.cond(n.read, "Lida", "Marcar como lida"), on_click=CommunicationState.mark_read(n.notification_id), disabled=CommunicationState.loading | n.read),
                      rx.cond(n.conversation_id > 0, rx.button("Ir para Chats", on_click=HomeState.open_section("chats")),
                              rx.button("Ir para Solicitações", on_click=HomeState.open_section("requests")))),
            background="#FFFFFF", border="1px solid #E5E7EB", border_radius="0.9rem", padding="1rem", width="100%")),
        rx.hstack(rx.button("Anterior", on_click=CommunicationState.load_notifications(CommunicationState.notification_page - 1), disabled=(CommunicationState.notification_page <= 1) | CommunicationState.loading),
                  rx.button("Próxima", on_click=CommunicationState.load_notifications(CommunicationState.notification_next), disabled=(CommunicationState.notification_next == 0) | CommunicationState.loading)),
        width="100%", align="stretch", spacing="4")
