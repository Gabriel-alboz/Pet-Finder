"""Local catalogue UI, inactive until batch B is published and validated."""
import os
from dataclasses import dataclass, field
import reflex as rx
from Pet_Finder.communication import CommunicationState, feedback as communication_feedback

from Pet_Finder.auth import LoginState
from Pet_Finder.services.pets import list_pets, get_pet
from Pet_Finder.services.pet_photos import get_pet_photos, get_pet_photo
from Pet_Finder.services.xano import XanoServiceUnavailable
from Pet_Finder.services.xano import XanoSessionExpired
from Pet_Finder.domain.quiz import preferences_from_answers
from Pet_Finder.domain.matching import compatibility, rank_page
from Pet_Finder.domain.pets import ENUMS
from Pet_Finder.domain.profile_validation import UFS
from Pet_Finder.pet_controls import pet_select, CHOICE_LABELS
from Pet_Finder.features import discovery_advanced_enabled


@dataclass
class PetCard:
    pet_id: int
    name: str
    species: str
    size: str
    age: str
    location: str
    description: str
    match_label: str = ""
    match_reasons: str = ""
    revision: int = -1
    status: str = ""
    owner_id: int = 0
    detail_lines: list[str] = field(default_factory=list)
    demo_image: str = "/demo-pets/dog.svg"
    photo_url: str = ""


def _card(item, preferences=None, photo_url=""):
    card = PetCard(pet_id=item["id"], name=item["name"], species=CHOICE_LABELS[item["species"]],
                   size=CHOICE_LABELS[item["size"]], age=CHOICE_LABELS[item["age_range"]],
                   location=item["city"] + " / " + item["uf"], description=item["description"], revision=item.get("revision", -1), status=item["status"], owner_id=item["owner_id"], photo_url=photo_url)
    card.detail_lines = ["Espécie: " + card.species, "Raça: " + (item["breed"] or "Não informada"),
                         "Sexo: " + CHOICE_LABELS[item["sex"]], "Faixa etária: " + card.age,
                         "Porte: " + card.size, "Energia: " + CHOICE_LABELS[item["energy_level"]],
                         "Idade em meses: " + (str(item["age_months"]) if item["age_months"] is not None else "Não informada"),
                         "Peso em kg: " + (str(item["weight_kg"]) if item["weight_kg"] is not None else "Não informado"),
                         "Cor: " + (item["color"] or "Não informada"), "Personalidade: " + (item["personality"] or "Não informada")]
    for key, label in [("vaccinated", "Vacinação"), ("neutered", "Castração"), ("dewormed", "Vermifugação"),
                       ("compatible_children", "Convivência com crianças"), ("compatible_animals", "Convivência com outros animais"), ("special_needs", "Necessidades especiais")]:
        card.detail_lines.append(label + ": " + ("Sim" if item[key] is True else "Não" if item[key] is False else "Não informado"))
    card.detail_lines.append("Descrição de necessidades: " + (item["special_needs_description"] or "Não informada"))
    card.detail_lines.append("Residências compatíveis: " + (", ".join(CHOICE_LABELS[h] for h in item["suitable_home_types"]) or "Não informadas"))
    if preferences is not None:
        result = compatibility(preferences, item)
        if result.blockers:
            card.match_label = "Não recomendado pelas respostas informadas"
            card.match_reasons = "; ".join(result.blockers)
        elif result.score is None:
            card.match_label = "Informações insuficientes para calcular compatibilidade"
        else:
            card.match_label = f"{result.score:.0f}% de compatibilidade · {result.coverage:.0f}% de cobertura"
            card.match_reasons = "; ".join(result.reasons)
        if result.unknown:
            card.match_reasons += " · Não avaliados por falta de informação: " + "; ".join(result.unknown)
    if item.get("age_range") == "FILHOTE":
        card.demo_image = "/demo-pets/puppy.svg"
    elif item.get("age_range") == "IDOSO":
        card.demo_image = "/demo-pets/senior.svg"
    elif item.get("species") == "GATO":
        card.demo_image = "/demo-pets/cat.svg"
    else:
        card.demo_image = "/demo-pets/dog.svg"
    return card


class CatalogState(rx.State):
    items: list[PetCard] = []
    filters: dict[str, str] = {}
    detail: list[PetCard] = []
    page: int = 1
    next_page: int = 0
    total: int = 0
    loading: bool = False
    error: str = ""
    show_match: bool = False
    _generation: int = 0

    @rx.event
    def clear_local(self):
        self._generation += 1
        self.items, self.detail, self.filters = [], [], {}
        self.page, self.next_page, self.total = 1, 0, 0
        self.loading, self.error = False, ""
        self.show_match = False

    @rx.event
    def set_filter(self, key: str, value: str):
        if not discovery_advanced_enabled():
            return
        if key in {"name", "species", "size", "city", "uf", "sex", "age_range", "energy_level", "breed", "compatible_children", "compatible_animals"} and isinstance(value, str) and len(value) <= 120:
            self.filters = {**self.filters, key: value}
            self._generation += 1
            self.loading = False
            self.items, self.detail = [], []
            self.page, self.next_page, self.total = 1, 0, 0

    @rx.event
    async def search(self, page: int = 1, compare: bool = False):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            yield rx.redirect("/login")
            return
        if os.getenv("PETFINDER_CATALOG_ENABLED", "") != "1":
            self.clear_local()
            self.error = "O catálogo ainda não está disponível."
            return
        if type(page) is not int or page < 1 or type(compare) is not bool:
            return
        if not discovery_advanced_enabled() and (page != 1 or compare):
            self.error = "Filtros, detalhes e comparação aguardam validação com registros."
            return
        self.show_match = compare
        self._generation += 1
        generation, token, owner = self._generation, auth._auth_token, auth._user_id
        preferences = None
        if self.show_match and auth._account_type == "ADOTANTE":
            from Pet_Finder.quiz import QuizState, QUESTIONS
            quiz = await self.get_state(QuizState)
            if quiz._owner_id == owner:
                try:
                    answers = {key: quiz.answers.get(key, "").strip() if key == "city"
                               else options.get(quiz.answers.get(key, "")) for key, _, options in QUESTIONS}
                    preferences = preferences_from_answers(answers)
                except ValueError:
                    pass
            if preferences is None:
                self.error = "Responda ou carregue seu quiz antes de calcular a compatibilidade."
                return
        self.items, self.detail, self.error = [], [], ""
        self.loading = True
        yield
        try:
            active_filters = self.filters if discovery_advanced_enabled() else {}
            filters = {key: value for key, value in active_filters.items() if key not in {"compatible_children", "compatible_animals"}}
            for key in ("compatible_children", "compatible_animals"):
                value = active_filters.get(key, "")
                if value in {"true", "false"}:
                    filters[key] = value == "true"
            result = await list_pets(token, page=page, filters=filters)
            photos, photo_error = {}, False
            if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
                try:
                    photos = await get_pet_photos(token, [item["id"] for item in result["items"]], visible_pets=result["items"])
                except XanoSessionExpired:
                    raise
                except XanoServiceUnavailable:
                    photo_error = True
            if generation != self._generation or auth._auth_token != token or auth._user_id != owner:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            ordered = rank_page(preferences, result["items"]) if preferences is not None else result["items"]
            self.items = [_card(value, preferences, photos.get(value["id"]) or "") for value in ordered]
            self.page, self.next_page, self.total = page, result["nextPage"] or 0, result["itemsTotal"] if result["itemsTotal"] is not None else -1
            if photo_error:
                self.error = "Não foi possível carregar as fotos; os dados dos animais continuam disponíveis."
        except XanoSessionExpired:
            if generation == self._generation and auth._auth_token == token:
                self.clear_local()
                auth._clear_session()
                yield rx.redirect("/login")
        except Exception:
            if generation == self._generation and auth._auth_token == token:
                self.error = "Não foi possível carregar os animais. Tente novamente."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def open_detail(self, pet_id: int):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            yield rx.redirect("/login")
            return
        if os.getenv("PETFINDER_CATALOG_ENABLED", "") != "1":
            return
        if not discovery_advanced_enabled():
            self.error = "Os detalhes aguardam validação funcional com animais cadastrados."
            return
        self._generation += 1
        generation, token, owner = self._generation, auth._auth_token, auth._user_id
        self.detail, self.error, self.loading = [], "", True
        yield
        try:
            value = await get_pet(token, pet_id)
            photo = ""
            if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
                photo = await get_pet_photo(token, pet_id) or ""
            if generation != self._generation or auth._auth_token != token or auth._user_id != owner:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            self.detail = [_card(value, photo_url=photo)]
        except XanoSessionExpired:
            if generation == self._generation and auth._auth_token == token:
                self.clear_local()
                auth._clear_session()
                yield rx.redirect("/login")
        except Exception:
            if generation == self._generation and auth._auth_token == token:
                self.error = "Não foi possível consultar este animal."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def reset_filters(self):
        self.filters = {}
        async for event in self.search():
            yield event

    @rx.event
    async def compare(self):
        async for event in self.search(self.page, True):
            yield event


def _tile(pet: PetCard):
    return rx.vstack(
        rx.cond(pet.photo_url != "", rx.image(src=pet.photo_url, alt="Foto do animal", width="100%", height="12rem", object_fit="cover", border_radius="0.75rem"), rx.icon("paw-print", size=28, color="#7C3AED")),
        rx.heading(pet.name, size="4", color="#1F2937"),
        rx.text(pet.species + " · " + pet.age + " · " + pet.size, color="#6B7280"),
        rx.text(pet.location, color="#6B7280"),
        rx.cond(pet.match_label != "", rx.vstack(rx.text(pet.match_label, color="#5B21B6"),
                rx.text(pet.match_reasons, color="#6B7280"), spacing="2")),
        rx.button("Ver detalhes", on_click=CatalogState.open_detail(pet.pet_id),
                  color_scheme="purple", disabled=CatalogState.loading | (not discovery_advanced_enabled())),
        rx.image(src=pet.demo_image, alt="Imagem demonstrativa de " + pet.name, width="100%", height="12rem", object_fit="cover", border_radius="0.75rem"),
        padding="1.5rem", border="1px solid #E5E7EB", border_radius="0.9rem",
        background="#FFFFFF", align="start", spacing="3", width="100%")


def catalog_view(heading):
    from Pet_Finder.adoptions import request_form
    from Pet_Finder.organizations import OrganizationState
    from Pet_Finder.home import HomeState
    return rx.vstack(
        heading("Encontre seu novo melhor amigo", "Combine filtros ou explore diretamente. O quiz é opcional."),
        rx.grid(
            *[rx.input(placeholder=label, aria_label=label,
                       value=CatalogState.filters.get(key, ""),
                       on_change=lambda value, field=key: CatalogState.set_filter(field, value))
              for key, label in [("name", "Nome"), ("breed", "Raça"), ("city", "Cidade")]],
            *[pet_select(ENUMS[key], label, value=CatalogState.filters.get(key, ""), on_change=lambda value, field=key: CatalogState.set_filter(field, value))
              for key, label in [("species", "Espécie"), ("sex", "Sexo"), ("size", "Porte"), ("age_range", "Faixa etária"), ("energy_level", "Energia")]],
            pet_select(UFS - {""}, "UF", value=CatalogState.filters.get("uf", ""), on_change=lambda value: CatalogState.set_filter("uf", value)),
            *[pet_select(["true", "false"], label, value=CatalogState.filters.get(key, ""), on_change=lambda value, field=key: CatalogState.set_filter(field, value))
              for key, label in [("compatible_children", "Convivência com crianças"), ("compatible_animals", "Convivência com outros animais")]],
            columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="3", width="100%",
            display="grid" if discovery_advanced_enabled() else "none"),
        rx.hstack(rx.button("Buscar", on_click=CatalogState.search(1, False), disabled=CatalogState.loading, color_scheme="purple"),
                  rx.button("Limpar filtros", on_click=CatalogState.reset_filters, disabled=CatalogState.loading | (not discovery_advanced_enabled()), variant="soft")),
        *([] if discovery_advanced_enabled() else [rx.text("Consulta inicial liberada. Filtros, detalhes e demais páginas aguardam validação com registros.", color="#6B7280")]),
        rx.cond(LoginState.account_type == "ADOTANTE", rx.vstack(
            rx.button("Comparar esta página com meu quiz", on_click=CatalogState.compare, disabled=CatalogState.loading | (not discovery_advanced_enabled()), variant="soft"),
            rx.text("A compatibilidade usa as respostas carregadas nesta sessão; não garante o sucesso da adoção. A cobertura indica quanto dos critérios pôde ser avaliado.", color="#6B7280"), spacing="2")),
        rx.cond(CatalogState.show_match, rx.text("Ordenação por compatibilidade dentro desta página.", color="#5B21B6")),
        rx.cond(CatalogState.loading, rx.spinner()),
        rx.cond(CatalogState.error != "", rx.text(CatalogState.error, color="#B91C1C")),
        rx.cond((CatalogState.items.length() == 0) & ~CatalogState.loading & (CatalogState.error == ""),
                rx.text("Nenhum animal carregado. Use Buscar para consultar o catálogo.", color="#6B7280")),
        rx.grid(rx.foreach(CatalogState.items, _tile), columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%"),
        rx.hstack(rx.button("Anterior", on_click=CatalogState.search(CatalogState.page - 1, CatalogState.show_match), disabled=CatalogState.loading | (CatalogState.page <= 1) | (not discovery_advanced_enabled())),
                  rx.cond(CatalogState.total >= 0, rx.text("Página ", CatalogState.page, " · ", CatalogState.total, " animais"), rx.text("Página ", CatalogState.page, " · total indisponível")),
                  rx.button("Próxima", on_click=CatalogState.search(CatalogState.next_page, CatalogState.show_match), disabled=CatalogState.loading | (CatalogState.next_page == 0) | (not discovery_advanced_enabled()))),
        rx.foreach(CatalogState.detail, lambda pet: rx.vstack(rx.image(src=rx.cond(pet.photo_url != "", pet.photo_url, pet.demo_image), alt=rx.cond(pet.photo_url != "", "Foto do animal", "Imagem ilustrativa"), width="100%", max_height="18rem", object_fit="cover", border_radius="0.9rem"), rx.heading(pet.name, size="5"), rx.text(pet.description, white_space="pre-wrap"), rx.text(pet.location),
                   *([rx.button("Conhecer a ONG responsável", on_click=[HomeState.open_section("ongs"), OrganizationState.load(1, pet.owner_id)], color_scheme="purple")]
                     if os.getenv("PETFINDER_ORGANIZATIONS_ENABLED", "") == "1" else []),
                   *([rx.cond(LoginState.account_type == "ADOTANTE",
                              rx.button("Conversar com a ONG", on_click=CommunicationState.start_for_pet(pet.pet_id),
                                        disabled=CommunicationState.loading, color_scheme="purple"), communication_feedback())]
                     if os.getenv("PETFINDER_PET_CHAT_ENABLED", "") == "1" and os.getenv("PETFINDER_COMMUNICATION_ENABLED", "") == "1" else []),
                   rx.foreach(pet.detail_lines, lambda line: rx.text(line)),
                   rx.cond(pet.photo_url == "", rx.text("Imagem ilustrativa; foto do animal não disponível.", color="#6B7280")),
                   rx.cond((os.getenv("PETFINDER_ADOPTIONS_ENABLED", "") == "1"),
                           request_form(pet.pet_id, 0),
                           rx.text("Solicitações aguardam a integração completa.", color="#6B7280")), width="100%")),
        align="stretch", spacing="5", width="100%")
