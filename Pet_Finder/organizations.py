"""Public NGO directory from an explicit projection, gated until batch B validation."""
from dataclasses import dataclass
import os
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.services.organizations import organizations, get_organization, organization_pets, get_public_settings, save_public_settings, PUBLIC_FIELDS
from Pet_Finder.services.xano import XanoSessionExpired
from Pet_Finder.catalog import PetCard, _card
from Pet_Finder.features import discovery_advanced_enabled, organization_read_enabled, institutional_profile_enabled, institutional_profile_write_enabled


@dataclass
class Organization:
    ngo_id: int
    name: str
    description: str
    location: str
    phone: str
    email: str
    available_pets: int


def card(value):
    return Organization(value["id"], value["name"], value["description"], value["city"] + " / " + value["uf"], value["public_phone"], value["public_email"], value["available_pets"])


class OrganizationState(rx.State):
    items: list[Organization] = []
    detail: list[Organization] = []
    filters: dict[str, str] = {}
    page: int = 1
    next_page: int = 0
    available_only: bool = False
    pets: list[PetCard] = []
    pet_page: int = 1
    pet_next: int = 0
    loading: bool = False
    error: str = ""
    _generation: int = 0
    _cursors: list[int] = [0]

    @rx.event
    def clear_local(self):
        self._generation += 1
        self.items, self.detail, self.filters = [], [], {}
        self.page, self.next_page, self.loading, self.error = 1, 0, False, ""
        self._cursors, self.available_only = [0], False
        self.pets, self.pet_page, self.pet_next = [], 1, 0

    @rx.event
    def set_available_only(self, value: bool):
        if not discovery_advanced_enabled():
            return
        if type(value) is bool:
            self._generation += 1
            self.loading = False
            self.available_only = value
            self.items, self.page, self.next_page, self._cursors = [], 1, 0, [0]

    @rx.event
    def filter(self, key: str, value: str):
        if not discovery_advanced_enabled():
            return
        if key in {"name", "city", "uf"} and isinstance(value, str) and len(value) <= 200:
            self._generation += 1
            self.loading = False
            self.filters = {**self.filters, key: value}
            self.items, self.page, self.next_page, self._cursors = [], 1, 0, [0]

    @rx.event
    async def load(self, page: int = 1, ngo_id: int = 0):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            yield rx.redirect("/login")
            return
        if os.getenv("PETFINDER_ORGANIZATIONS_ENABLED", "") != "1":
            self.error = "A listagem de organizações ainda não está disponível."
            return
        if self.loading:
            return
        if not discovery_advanced_enabled() and (page != 1 or ngo_id != 0):
            self.error = "Detalhes e próximos blocos aguardam validação com ONGs publicadas."
            return
        if type(page) is not int or page < 1 or (not ngo_id and page > len(self._cursors)):
            return
        if page == 1 and not ngo_id:
            self._cursors = [0]
        self._generation += 1
        generation, token, owner = self._generation, auth._auth_token, auth._user_id
        self.loading, self.error = True, ""
        self.detail = []
        self.pets, self.pet_page, self.pet_next = [], 1, 0
        # Never leave a previous directory alongside a pet's owner detail.
        # Its first card can otherwise appear to identify the selected pet.
        self.items = []
        yield
        try:
            filters = {**self.filters, "available_only": self.available_only} if discovery_advanced_enabled() else {}
            result = await get_organization(token, ngo_id) if ngo_id else await organizations(token, self._cursors[page - 1], filters)
            if token != auth._auth_token or owner != auth._user_id or generation != self._generation:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            if ngo_id:
                self.detail = [card(result)]
            else:
                self.items = [card(item) for item in result["items"]]
                self.page, self.next_page = page, page + 1 if result["has_more"] else 0
                self._cursors = self._cursors[:page]
                if result["has_more"]:
                    self._cursors.append(result["next_cursor"])
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar as organizações."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def load_pets(self, ngo_id: int, page: int = 1):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home:
            self.clear_local()
            auth._clear_session()
            yield rx.redirect("/login")
            return
        if (self.loading or os.getenv("PETFINDER_ORGANIZATIONS_ENABLED", "") != "1" or
                not discovery_advanced_enabled() or
                len(self.detail) != 1 or self.detail[0].ngo_id != ngo_id):
            return
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.loading, self.error, self.pets = True, "", []
        yield
        try:
            data = await organization_pets(token, ngo_id, page)
            if token != auth._auth_token or owner != auth._user_id or generation != self._generation:
                return
            if not auth.can_view_home:
                raise XanoSessionExpired()
            self.pets = [_card(item) for item in data["items"]]
            self.pet_page, self.pet_next = page, data["nextPage"] or 0
            if not self.pets:
                self.error = "Nenhum pet disponível nesta página."
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar os pets da organização."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def reset_filters(self):
        self.filters = {}
        self.available_only = False
        async for event in self.load():
            yield event


def organizations_view(heading):
    from Pet_Finder.catalog import CatalogState
    from Pet_Finder.home import HomeState
    return rx.vstack(heading("ONGs cadastradas", "Conheça informações que as organizações escolheram tornar públicas."),
        rx.flex(*[rx.input(placeholder=label, aria_label=label, disabled=not discovery_advanced_enabled(), value=OrganizationState.filters.get(key, ""), on_change=lambda value, field=key: OrganizationState.filter(field, value))
                  for key, label in [("name", "Nome"), ("city", "Cidade"), ("uf", "UF")]], gap="0.75rem", wrap="wrap", width="100%"),
        rx.hstack(rx.button("Buscar organizações", on_click=OrganizationState.load(1, 0), loading=OrganizationState.loading, color_scheme="purple"), rx.button("Limpar filtros", on_click=OrganizationState.reset_filters, disabled=OrganizationState.loading, variant="soft")),
        rx.checkbox("Somente ONGs com pets disponíveis", checked=OrganizationState.available_only, on_change=OrganizationState.set_available_only, color_scheme="purple", disabled=not discovery_advanced_enabled()),
        *([] if discovery_advanced_enabled() else [rx.text("Consulta inicial liberada. Detalhes, filtros e próximos blocos aguardam validação com dados publicados.", color="#6B7280")]),
        rx.cond(OrganizationState.error != "", rx.text(OrganizationState.error, role="alert", color="#B91C1C")),
        rx.cond((OrganizationState.items.length() == 0) & ~OrganizationState.loading, rx.text("Nenhuma organização neste bloco. Se houver próximo bloco, continue a busca.", color="#6B7280")),
        rx.grid(rx.foreach(OrganizationState.items, lambda ngo: rx.vstack(rx.heading(ngo.name, size="4"), rx.text(ngo.location), rx.text(ngo.available_pets, " pets disponíveis"),
            rx.button("Ver organização", on_click=OrganizationState.load(1, ngo.ngo_id), disabled=OrganizationState.loading | (not discovery_advanced_enabled()), color_scheme="purple"),
            width="100%", align="start", spacing="3", padding="1.5rem", background="#FFFFFF", border="1px solid #E5E7EB", border_radius="0.9rem")),
            columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%"),
        rx.hstack(rx.button("Anterior", on_click=OrganizationState.load(OrganizationState.page - 1, 0), disabled=(OrganizationState.page <= 1) | OrganizationState.loading | (not discovery_advanced_enabled())),
                  rx.text("Bloco ", OrganizationState.page), rx.button("Próximo bloco", on_click=OrganizationState.load(OrganizationState.next_page, 0), disabled=(OrganizationState.next_page == 0) | OrganizationState.loading | (not discovery_advanced_enabled()))),
        rx.foreach(OrganizationState.detail, lambda ngo: rx.vstack(rx.heading(ngo.name, size="5"), rx.text(ngo.description, white_space="pre-wrap"), rx.text(ngo.location),
            rx.button("Animais disponíveis", on_click=OrganizationState.load_pets(ngo.ngo_id, 1), disabled=OrganizationState.loading, color_scheme="purple"),
            rx.hstack(rx.button("Pets anteriores", on_click=OrganizationState.load_pets(ngo.ngo_id, OrganizationState.pet_page - 1), disabled=(OrganizationState.pet_page <= 1) | OrganizationState.loading),
                      rx.button("Próximos pets", on_click=OrganizationState.load_pets(ngo.ngo_id, OrganizationState.pet_next), disabled=(OrganizationState.pet_next == 0) | OrganizationState.loading)),
            rx.cond(ngo.phone != "", rx.text("Contato público: ", ngo.phone)), rx.cond(ngo.email != "", rx.text("E-mail público: ", ngo.email)), rx.text(ngo.available_pets, " pets disponíveis"),
            width="100%", align="start", spacing="3", padding="1.5rem", background="#FFFFFF", border_radius="0.9rem")),
        rx.foreach(OrganizationState.pets, lambda pet: rx.vstack(rx.heading(pet.name, size="4"), rx.text(pet.species, " · ", pet.location),
            *([rx.button("Detalhes do animal", on_click=[HomeState.open_section("pets"), CatalogState.open_detail(pet.pet_id)], color_scheme="purple")] if os.getenv("PETFINDER_CATALOG_ENABLED", "") == "1" else []),
            align="start", width="100%", padding="1.5rem", background="#FFFFFF", border_radius="0.9rem")),
        width="100%", align="stretch", spacing="4")


class PublicOrganizationState(rx.State):
    fields: dict[str, str] = {}
    published: bool = False
    loaded: bool = False
    loading: bool = False
    editor_key: int = 0
    error: str = ""
    notice: str = ""
    _revision: int = -1
    _generation: int = 0
    _owner: int = 0
    _token: str = ""

    @rx.event
    def clear_local(self):
        self.fields, self.published, self.loaded, self.loading = {}, False, False, False
        self.error = self.notice = self._token = ""
        self._owner, self._revision = 0, -1
        self._generation += 1
        self.editor_key += 1

    async def _auth(self, write=False):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home or auth._account_type != "ONG":
            self.clear_local()
            return None
        if self._owner != auth._user_id or self._token != auth._auth_token:
            self.clear_local()
            self._owner, self._token = auth._user_id, auth._auth_token
        if (not organization_read_enabled() or
                (write and not institutional_profile_write_enabled())):
            self.error = "A edição do perfil público ainda não está disponível."
            return None
        return auth

    def _accept(self, auth, token, generation):
        if token != auth._auth_token or generation != self._generation or auth._user_id != self._owner:
            return False
        if not auth.can_view_home:
            raise XanoSessionExpired()
        return True

    @rx.event
    async def load(self):
        auth = await self._auth()
        if not auth or self.loading:
            return
        token, generation = auth._auth_token, self._generation
        self.loaded, self.loading, self.error = False, True, ""
        yield
        try:
            data = await get_public_settings(token)
            if self._accept(auth, token, generation):
                self.fields, self.published, self._revision = data["fields"], data["published"], data.get("revision", 0)
                self.loaded = True
                self.editor_key += 1
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível consultar o perfil público."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def submit(self, form_data: dict):
        auth = await self._auth(write=True)
        if not auth or self.loading or not self.loaded:
            return
        if not isinstance(form_data, dict) or set(form_data) - (PUBLIC_FIELDS | {"published"}):
            self.error = "Campos não permitidos."
            return
        fields = {key: form_data.get(key, "") for key in PUBLIC_FIELDS}
        published = form_data.get("published") in (True, "on", "true")
        token, generation = auth._auth_token, self._generation
        self.loading, self.error, self.notice = True, "", ""
        yield
        try:
            await save_public_settings(token, fields, published, expected_revision=self._revision)
            if self._accept(auth, token, generation):
                self.notice = "Perfil público salvo. Recarregue para consultar o estado atual."
                self.loaded = False
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except ValueError:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Confira os campos públicos, formatos e limites. Não inclua documentos na apresentação."
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível confirmar. Campos preservados; consulte o estado antes de repetir."
        finally:
            if generation == self._generation:
                self.loading = False


def public_organization_form():
    if not institutional_profile_write_enabled():
        return rx.cond(LoginState.account_type == "ONG", rx.vstack(
            rx.heading("Perfil institucional", size="5", color="#1F2937"),
            rx.text("Consulta da projeção voluntária. Publicar ou editar aguarda validação do PUT.", color="#6B7280"),
            rx.button("Consultar meu perfil institucional", on_click=PublicOrganizationState.load, loading=PublicOrganizationState.loading, color_scheme="purple"),
            rx.cond(PublicOrganizationState.error != "", rx.text(PublicOrganizationState.error, role="alert", color="#B91C1C")),
            rx.cond(PublicOrganizationState.loaded, rx.vstack(
                rx.text(rx.cond(PublicOrganizationState.published, "Publicado", "Não publicado")),
                *[rx.vstack(rx.text(label, font_weight="600"), rx.text(PublicOrganizationState.fields.get(key,"")), align="start")
                  for key,label in (("name","Nome institucional"),("description","Descrição pública"),("city","Cidade"),("uf","Estado"),("public_phone","Telefone público"),("public_email","E-mail público"))],
                align="stretch",spacing="3")),align="stretch",spacing="3",width="100%"),rx.fragment())
    return rx.cond(LoginState.account_type == "ONG", rx.vstack(
        rx.heading("Perfil público da ONG", size="5", color="#1F2937"),
        rx.text("Escolha informações institucionais e contatos para o diretório. Dados privados não são copiados automaticamente. Documentos não são publicados.", color="#6B7280"),
        rx.button("Consultar meu perfil público", on_click=PublicOrganizationState.load, loading=PublicOrganizationState.loading, color_scheme="purple"),
        rx.cond(PublicOrganizationState.error != "", rx.text(PublicOrganizationState.error, role="alert", color="#B91C1C")),
        rx.cond(PublicOrganizationState.notice != "", rx.text(PublicOrganizationState.notice, role="status", color="#5B21B6")),
        rx.cond(PublicOrganizationState.loaded, rx.form(rx.vstack(
            *[rx.vstack(rx.text(label), (rx.text_area if key == "description" else rx.input)(name=key, default_value=PublicOrganizationState.fields.get(key, ""), max_length=limit, width="100%"), width="100%")
              for key, label, limit in [("name", "Nome institucional público", 200), ("description", "Apresentação institucional pública", 2000),
                                       ("city", "Cidade", 120), ("uf", "UF", 2), ("public_phone", "Telefone público com DDD (opcional)", 11), ("public_email", "E-mail público (opcional)", 254)]],
            rx.checkbox("Autorizo publicar estas informações no diretório. Desmarcar retira a publicação.", name="published", default_checked=PublicOrganizationState.published),
            rx.button("Salvar perfil público", type="submit", loading=PublicOrganizationState.loading, color_scheme="purple"),
            spacing="3", align="stretch", width="100%"), key=PublicOrganizationState.editor_key, on_submit=PublicOrganizationState.submit, reset_on_submit=False, width="100%")),
        width="100%", spacing="4", align="stretch", padding="1.5rem", border="1px solid #E5E7EB", border_radius="0.9rem", background="#FFFFFF"))
