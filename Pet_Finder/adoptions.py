"""Batch D UI; guarded until selective publication and functional approval."""
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.services.adoptions import list_requests, transition_request, create_request, request_history
from Pet_Finder.services.xano import XanoSessionExpired, XanoCapacityError


@dataclass
class RequestCard:
    request_id: str
    pet_id: int
    name: str
    status: str
    message: str
    revision: int
    created_at: str = ""


@dataclass
class HistoryEntry:
    status: str
    actor_type: str
    changed_at: str


class AdoptionState(rx.State):
    items: list[RequestCard] = []
    page: int = 1
    next_page: int = 0
    loading: bool = False
    error: str = ""
    notice: str = ""
    selected_request: str = ""
    selected_target: str = ""
    history: list[HistoryEntry] = []
    _generation: int = 0

    @rx.event
    def clear_local(self):
        self._generation += 1
        self.items, self.page, self.next_page = [], 1, 0
        self.loading, self.error, self.notice = False, "", ""
        self.selected_request = self.selected_target = ""
        self.history = []

    async def _auth(self):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            return None
        if os.getenv("PETFINDER_ADOPTIONS_ENABLED", "") != "1":
            self.error = "Solicitações de adoção ainda não estão disponíveis."
            return None
        return auth

    @rx.event
    async def load(self, page: int = 1):
        auth = await self._auth()
        if not auth:
            return
        self._generation += 1
        generation, token, owner = self._generation, auth._auth_token, auth._user_id
        self.items, self.error, self.loading = [], "", True
        yield
        try:
            result = await list_requests(token, page)
            if generation != self._generation or token != auth._auth_token or owner != auth._user_id:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            self.items = [RequestCard(r["id"], r["pet_id"], r["pet_name"], r["status"], r["message"], r["revision"], datetime.fromtimestamp(r["created_at"] / 1000, timezone.utc).strftime("%d/%m/%Y %H:%M UTC")) for r in result["items"]]
            self.page, self.next_page = page, result["nextPage"] or 0
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível carregar as solicitações."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    def prepare_transition(self, request_id: str, target: str):
        if any(r.request_id == request_id for r in self.items) and target in {"EM_ANALISE", "APROVADA", "RECUSADA", "CANCELADA"}:
            self.selected_request, self.selected_target = request_id, target

    @rx.event
    def cancel_confirmation(self):
        self.selected_request = self.selected_target = ""

    @rx.event
    async def confirm_transition(self):
        auth = await self._auth()
        selected = next((r for r in self.items if r.request_id == self.selected_request), None)
        if not auth or not selected or self.loading:
            return
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.loading, self.error = True, ""
        refresh = False
        yield
        try:
            await transition_request(token, selected.request_id, selected.pet_id, selected.revision, self.selected_target)
            if token != auth._auth_token or owner != auth._user_id or generation != self._generation:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            self.notice = "Alteração confirmada."
            self.items = []  # Never reuse stale aggregate versions for another action.
            self.cancel_confirmation()
            refresh = True
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível confirmar a alteração. Recarregue antes de repetir."
                self.items = []
                self.cancel_confirmation()
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation and auth._auth_token == token:
            yield AdoptionState.load(1)

    @rx.event
    async def submit_request(self, form_data: dict):
        auth = await self._auth()
        if not auth or auth._account_type != "ADOTANTE" or self.loading:
            return
        try:
            pet_id, expected = int(form_data.get("pet_id", "")), int(form_data.get("revision", ""))
            message = form_data.get("message", "")
        except (ValueError, TypeError):
            self.error = "Recarregue o animal antes de solicitar."
            return
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.loading, self.error, self.notice = True, "", ""
        refresh = False
        yield
        try:
            await create_request(token, pet_id, expected, message)
            if token == auth._auth_token and owner == auth._user_id and generation == self._generation and auth.can_view_home:
                self.notice = "Solicitação confirmada. Consulte Solicitações para acompanhar."
                refresh = True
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
                self.error = "Não foi possível confirmar. Recarregue o animal e consulte suas solicitações antes de repetir."
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation and auth._auth_token == token:
            yield AdoptionState.load(1)

    @rx.event
    async def load_history(self, request_id: str, pet_id: int):
        auth = await self._auth()
        if not auth or self.loading or not any(r.request_id == request_id and r.pet_id == pet_id for r in self.items):
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error, self.history = True, "", []
        yield
        try:
            entries = await request_history(token, request_id, pet_id)
            if token == auth._auth_token and generation == self._generation and auth.can_view_home:
                self.history = [HistoryEntry(e["status"], e["actor_type"], datetime.fromtimestamp(e["changed_at"] / 1000, timezone.utc).strftime("%d/%m %H:%M UTC")) for e in entries]
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível carregar o histórico."
        finally:
            if generation == self._generation:
                self.loading = False


def request_form(pet_id, revision):
    pet_id_value = str(pet_id) if type(pet_id) is int else pet_id.to(str)
    revision_value = str(revision) if type(revision) is int else revision.to(str)
    return rx.cond(LoginState.account_type == "ADOTANTE", rx.form(
        rx.vstack(rx.input(name="pet_id", value=pet_id_value, type="hidden"),
                  rx.input(name="revision", value=revision_value, type="hidden"),
                  rx.text_area(name="message", placeholder="Conte à ONG sobre seu interesse e sua rotina", max_length=1000, required=True, width="100%"),
                  rx.button("Solicitar adoção", type="submit", loading=AdoptionState.loading, color_scheme="purple"),
                  rx.cond(AdoptionState.error != "", rx.text(AdoptionState.error, color="#B91C1C", role="alert")),
                  rx.cond(AdoptionState.notice != "", rx.text(AdoptionState.notice, color="#5B21B6", role="status")), width="100%"),
        on_submit=AdoptionState.submit_request, reset_on_submit=False, width="100%"))


def _request_tile(item: RequestCard):
    from Pet_Finder.communication import CommunicationState
    def action(label, target):
        return rx.button(label, on_click=AdoptionState.prepare_transition(item.request_id, target), disabled=AdoptionState.loading, variant="soft")
    return rx.vstack(
        rx.heading(item.name, size="4"), rx.badge(item.status, color_scheme="purple"), rx.text(item.created_at), rx.text(item.message),
        rx.button("Ver histórico", on_click=AdoptionState.load_history(item.request_id, item.pet_id), disabled=AdoptionState.loading, variant="soft"),
        *([rx.cond((item.status == "PENDENTE") | (item.status == "EM_ANALISE") | (item.status == "APROVADA") | (item.status == "CONCLUIDA"),
                   rx.button("Conversar", on_click=CommunicationState.start_for_request(item.request_id), variant="soft"))]
          if os.getenv("PETFINDER_COMMUNICATION_ENABLED", "") == "1" else []),
        rx.cond(LoginState.account_type == "ADOTANTE",
                rx.cond((item.status == "PENDENTE") | (item.status == "EM_ANALISE") | (item.status == "APROVADA"), action("Cancelar solicitação", "CANCELADA")),
                rx.flex(rx.cond(item.status == "PENDENTE", action("Iniciar análise", "EM_ANALISE")),
                        rx.cond(item.status == "EM_ANALISE", action("Aprovar", "APROVADA")),
                        rx.cond(item.status == "APROVADA", rx.text("Conclusão indisponível até validação de integridade.")),
                        rx.cond((item.status == "PENDENTE") | (item.status == "EM_ANALISE") | (item.status == "APROVADA"), action("Recusar", "RECUSADA")), gap="0.75rem", wrap="wrap")),
        background="#FFFFFF", border="1px solid #E5E7EB", border_radius="0.9rem", padding="1.5rem", spacing="3", align="start", width="100%")


def adoptions_view(heading):
    return rx.vstack(
        heading("Solicitações de adoção", "Aprovar uma solicitação é diferente de concluir a adoção."),
        rx.button("Atualizar solicitações", on_click=AdoptionState.load(1), loading=AdoptionState.loading, color_scheme="purple"),
        rx.cond(AdoptionState.error != "", rx.text(AdoptionState.error, color="#B91C1C", role="alert")),
        rx.cond(AdoptionState.notice != "", rx.text(AdoptionState.notice, color="#5B21B6", role="status")),
        rx.cond((AdoptionState.items.length() == 0) & ~AdoptionState.loading, rx.text("Nenhuma solicitação carregada.", color="#6B7280")),
        rx.foreach(AdoptionState.items, _request_tile),
        rx.foreach(AdoptionState.history, lambda entry: rx.text(entry.status, " · ", entry.actor_type, " · ", entry.changed_at)),
        rx.cond(AdoptionState.selected_request != "", rx.vstack(
            rx.text("Confirmar a alteração para ", AdoptionState.selected_target, "?"),
            rx.text("A conclusão retira o animal da disponibilidade e encerra outras solicitações ativas.", color="#6B7280"),
            rx.hstack(rx.button("Confirmar", on_click=AdoptionState.confirm_transition, disabled=AdoptionState.loading, color_scheme="purple"),
                      rx.button("Voltar", on_click=AdoptionState.cancel_confirmation, disabled=AdoptionState.loading, variant="soft")))),
        rx.hstack(rx.button("Anterior", on_click=AdoptionState.load(AdoptionState.page - 1), disabled=(AdoptionState.page <= 1) | AdoptionState.loading),
                  rx.text("Página ", AdoptionState.page),
                  rx.button("Próxima", on_click=AdoptionState.load(AdoptionState.next_page), disabled=(AdoptionState.next_page == 0) | AdoptionState.loading)),
        width="100%", spacing="4", align="stretch")
