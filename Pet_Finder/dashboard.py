"""Real-data dashboard. Empty data is not rendered as a zero metric."""
import os
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.features import quiz_read_enabled, discovery_advanced_enabled, pet_management_read_enabled
from Pet_Finder.services.domain_api import request_domain
from Pet_Finder.services.xano import XanoServiceUnavailable, XanoSessionExpired
from Pet_Finder.services.pets import list_pets
from Pet_Finder.services.quiz import quiz_request
from Pet_Finder.domain.quiz import preferences_from_answers
from Pet_Finder.domain.matching import rank_page
from Pet_Finder.catalog import PetCard, _card

COUNTERS = {"total_pets", "available_pets", "adopted_pets", "archived_pets", "paused_pets"}


async def fetch_ngo_dashboard(token):
    data = await request_domain("XANO_PETS_API_BASE_URL", token, "GET", "ngo/dashboard")
    return dashboard_data(data)


def dashboard_data(data):
    if (not isinstance(data, dict) or set(data) != COUNTERS or any(type(value) is not int or value < 0 for value in data.values()) or
            data["total_pets"] != sum(value for key, value in data.items() if key != "total_pets")):
        raise XanoServiceUnavailable("Indicadores inconsistentes; atualize novamente.")
    return data


class DashboardState(rx.State):
    counters: dict[str, int] = {}
    pets: list[PetCard] = []
    adopter_loaded: bool = False
    loading: bool = False
    error: str = ""
    _generation: int = 0

    @rx.event
    def clear_local(self):
        self._generation += 1
        self.counters, self.loading, self.error = {}, False, ""
        self.pets = []
        self.adopter_loaded = False

    @rx.event
    async def load_adopter(self):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home or auth._account_type != "ADOTANTE":
            self.clear_local()
            return
        if (self.loading or os.getenv("PETFINDER_DASHBOARD_ENABLED", "") != "1" or
                os.getenv("PETFINDER_CATALOG_ENABLED", "") != "1"):
            return
        self._generation += 1
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.pets, self.loading, self.error = [], True, ""
        self.adopter_loaded = False
        yield
        try:
            result = await list_pets(token, page=1, filters={})
            if token != auth._auth_token or owner != auth._user_id or generation != self._generation:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            preferences = None
            quiz_failed = False
            if quiz_read_enabled():
                try:
                    answers = await quiz_request(token)
                    if answers is not None:
                        preferences = preferences_from_answers(answers)
                except XanoSessionExpired:
                    raise
                except Exception:
                    quiz_failed = True
            if token != auth._auth_token or owner != auth._user_id or generation != self._generation:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            values = rank_page(preferences, result["items"]) if preferences is not None else result["items"]
            self.pets = [_card(item, preferences) for item in values[:6]]
            self.adopter_loaded = True
            if quiz_failed:
                self.error = "Não foi possível comparar com o quiz. Os animais continuam disponíveis no catálogo."
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar os animais. Tente novamente."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def load(self):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home or auth._account_type != "ONG":
            self.clear_local()
            return
        if os.getenv("PETFINDER_DASHBOARD_ENABLED", "") != "1" or self.loading:
            return
        self._generation += 1
        generation, token, owner = self._generation, auth._auth_token, auth._user_id
        self.counters, self.loading, self.error = {}, True, ""
        yield
        try:
            data = await fetch_ngo_dashboard(token)
            if token != auth._auth_token or generation != self._generation or owner != auth._user_id:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            self.counters = data
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar indicadores consistentes. Atualize novamente."
        finally:
            if generation == self._generation:
                self.loading = False


def dashboard_view(heading):
    from Pet_Finder.home import HomeState
    from Pet_Finder.catalog import CatalogState
    shortcuts = []
    for flag, title, section in [("PETFINDER_CATALOG_ENABLED", "Explorar pets", "pets"),
                                 ("PETFINDER_ORGANIZATIONS_ENABLED", "Conhecer ONGs", "ongs"),
                                 ("PETFINDER_QUIZ_ENABLED", "Quiz e compatibilidade", "quiz"),
                                 ("PETFINDER_PET_MANAGEMENT_ENABLED", "Gerenciar meus pets", "manage_pets"),
                                 ("PETFINDER_ADOPTIONS_ENABLED", "Solicitações", "requests"),
                                 ("PETFINDER_COMMUNICATION_ENABLED", "Chats", "chats"),
                                 ("PETFINDER_COMMUNICATION_ENABLED", "Notificações", "notifications")]:
        if (quiz_read_enabled() if section == "quiz" else pet_management_read_enabled() if section == "manage_pets" else os.getenv(flag, "") == "1"):
            button = rx.button(title, on_click=HomeState.open_section(section), color_scheme="purple", variant="soft")
            if section == "manage_pets":
                button = rx.cond(LoginState.account_type == "ONG", button)
            if section == "quiz":
                button = rx.cond(LoginState.account_type == "ADOTANTE", button)
            shortcuts.append(button)
    return rx.vstack(heading("Seu espaço no Pet Finder", "Acompanhe sua jornada de adoção responsável."),
        rx.heading("Olá, " + LoginState.display_name, size="5", color="#1F2937"),
        *([rx.cond(LoginState.account_type == "ADOTANTE", rx.vstack(
            rx.button("Carregar pets e minha compatibilidade", on_click=DashboardState.load_adopter, loading=DashboardState.loading, color_scheme="purple"),
            rx.cond(DashboardState.error != "", rx.text(DashboardState.error, role="alert", color="#B91C1C")),
            rx.text("Até seis animais da primeira página do catálogo. Comparação com quiz salvo, quando disponível; não é ranking global nem garantia de adoção.", color="#6B7280"),
            rx.cond(DashboardState.adopter_loaded & (DashboardState.pets.length() == 0), rx.text("Nenhum animal disponível nesta consulta.", color="#6B7280")),
            rx.grid(rx.foreach(DashboardState.pets, lambda pet: rx.vstack(
                rx.heading(pet.name, size="4"), rx.text(pet.species, " · ", pet.location),
                rx.cond(pet.match_label != "", rx.vstack(rx.text(pet.match_label, color="#5B21B6"), rx.text(pet.match_reasons))),
                rx.button("Ver animal", on_click=[HomeState.open_section("pets"), CatalogState.open_detail(pet.pet_id)], color_scheme="purple", disabled=not discovery_advanced_enabled()),
                padding="1.5rem", background="#FFFFFF", border="1px solid #E5E7EB", border_radius="0.9rem", align="start", width="100%")),
                columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%"),
            align="stretch", width="100%", spacing="3"))] if os.getenv("PETFINDER_CATALOG_ENABLED", "") == "1" else []),
        rx.cond(LoginState.account_type == "ONG", rx.vstack(
            rx.button("Atualizar indicadores dos meus pets", on_click=DashboardState.load, loading=DashboardState.loading, color_scheme="purple"),
            rx.cond(DashboardState.error != "", rx.text(DashboardState.error, role="alert", color="#B91C1C")),
            rx.cond(DashboardState.counters.length() > 0, rx.grid(*[
                rx.vstack(rx.text(label, color="#6B7280"), rx.heading(DashboardState.counters.get(key, 0).to(str), size="6", color="#5B21B6"),
                          width="100%", align="start", padding="1.5rem", background="#FFFFFF", border="1px solid #E5E7EB", border_radius="0.9rem")
                for key, label in [("total_pets", "Pets cadastrados"), ("available_pets", "Disponíveis"), ("adopted_pets", "Adotados"), ("paused_pets", "Pausados"), ("archived_pets", "Arquivados")]],
                columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%")), width="100%", align="stretch", spacing="3")),
        rx.flex(*shortcuts, gap="0.75rem", wrap="wrap", width="100%"),
        rx.button("Configurações da conta", on_click=[HomeState.open_section("account"), LoginState.load_account_profile], variant="soft"),
        width="100%", align="stretch", spacing="5")
