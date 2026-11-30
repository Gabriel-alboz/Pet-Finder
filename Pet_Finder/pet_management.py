"""ONG pet editor using the existing canonical fields."""
import os
import base64
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.catalog import PetCard, _card
from Pet_Finder.domain.pets import TEXT_LIMITS, ENUMS, BOOLEAN_FIELDS, HOME_TYPES, COMMON_EDITABLE, validate_pet_details
from Pet_Finder.domain.profile_validation import UFS
from Pet_Finder.services.pets import list_pets, get_pet, save_pet, set_pet_availability
from Pet_Finder.services.xano import XanoSessionExpired, XanoCapacityError, XanoServiceUnavailable
from Pet_Finder.services.images import read_pet_upload, ImageValidationError
from Pet_Finder.services.pet_photos import upload_pet_photo, get_pet_photo, get_pet_photos
from Pet_Finder.pet_controls import pet_select, CHOICE_LABELS
from Pet_Finder.features import pet_management_read_enabled, discovery_advanced_enabled, conventional_data_model_enabled

LABELS = {"name": "Nome", "breed": "Raça", "color": "Cor", "description": "Descrição", "personality": "Personalidade", "special_needs_description": "Necessidades especiais", "city": "Cidade", "species": "Espécie", "sex": "Sexo", "age_range": "Faixa etária", "size": "Porte", "energy_level": "Energia", "status": "Disponibilidade", "compatible_children": "Compatível com crianças", "compatible_animals": "Compatível com outros animais", "vaccinated": "Vacinado", "neutered": "Castrado", "dewormed": "Vermifugado", "special_needs": "Possui necessidades especiais"}


class PetFormError(ValueError):
    def __init__(self, errors):
        super().__init__("Confira os campos indicados.")
        self.errors = errors


def decode_form(values):
    expected = set(TEXT_LIMITS) | (set(ENUMS) - {"status"}) | BOOLEAN_FIELDS | {"age_months", "weight_kg", "uf"} | {"home_" + h for h in HOME_TYPES}
    if not isinstance(values, dict) or set(values) - expected:
        raise PetFormError({"_form": "O formulário contém um campo não permitido."})
    errors = {}
    result = {}
    for key, limit in TEXT_LIMITS.items():
        value = values.get(key, "")
        if not isinstance(value, str):
            errors[key] = "Informe um texto válido."
        elif key in {"name", "description", "city"} and not value.strip():
            errors[key] = "Este campo é obrigatório."
        elif len(value.strip()) > limit:
            errors[key] = f"Use no máximo {limit} caracteres."
        else:
            result[key] = value
    for key, allowed in ENUMS.items():
        if key == "status":
            continue
        value = values.get(key, "")
        if not isinstance(value, str) or value not in allowed:
            errors[key] = "Selecione uma opção válida."
        else:
            result[key] = value
    uf = values.get("uf", "")
    if not isinstance(uf, str) or uf.upper() not in UFS - {""}:
        errors["uf"] = "Selecione um estado válido."
    else:
        result["uf"] = uf
    for key in BOOLEAN_FIELDS:
        value = values.get(key, "Não informado")
        choices = {"Não informado": None, "Sim": True, "Não": False, "": None, None: None}
        if not isinstance(value, (str, type(None))) or value not in choices:
            errors[key] = "Selecione Sim, Não ou Não informado."
        else:
            result[key] = choices[value]
    for key, convert in (("age_months", int), ("weight_kg", float)):
        value = values.get(key)
        if value is None or value == "":
            result[key] = None
        elif isinstance(value, str):
            try:
                number = convert(value) if value.strip() else None
                if number is not None and not (0 <= number <= 1200 if key == "age_months" else 0 < number <= 1000):
                    raise ValueError()
                result[key] = number
            except ValueError:
                errors[key] = "Informe uma idade inteira entre 0 e 1200 meses." if key == "age_months" else "Informe um peso maior que zero e até 1000 kg."
        else:
            errors[key] = "Informe um número válido."
    result["suitable_home_types"] = sorted(h for h in HOME_TYPES if values.get("home_" + h) in (True, "on", "true"))
    if errors:
        raise PetFormError(errors)
    return validate_pet_details(result)


def encode_fields(value):
    fields = {key: "" if value.get(key) is None else str(value.get(key, "")) for key in set(TEXT_LIMITS) | (set(ENUMS) - {"status"}) | {"uf", "age_months", "weight_kg"}}
    fields.update({key: "Sim" if value.get(key) is True else "Não" if value.get(key) is False else "Não informado" for key in BOOLEAN_FIELDS})
    fields.update({"home_" + h: "true" if h in value.get("suitable_home_types", []) else "false" for h in HOME_TYPES})
    return fields


class PetManagementState(rx.State):
    items: list[PetCard] = []
    fields: dict[str, str] = {}
    page: int = 1
    next_page: int = 0
    pagination_unknown: bool = False
    empty_confirmed: bool = False
    photo_url: str = ""
    photo_notice: str = ""
    photo_preview: str = ""
    photo_outcome_uncertain: bool = False
    loading: bool = False
    editing: bool = False
    editing_existing: bool = False
    editor_key: int = 0
    error: str = ""
    field_errors: dict[str, str] = {}
    notice: str = ""
    outcome_uncertain: bool = False
    _pending_fields: dict = {}
    _pet_id: int = 0
    _revision: int = 0
    _status: str = "PAUSADO"
    _token: str = ""
    _owner: int = 0
    _generation: int = 0

    @rx.event
    def clear_local(self):
        self.items, self.fields = [], {}
        self.page, self.next_page, self._pet_id, self._revision = 1, 0, 0, 0
        self.pagination_unknown = False
        self.empty_confirmed = False
        self.photo_url, self.photo_notice = "", ""
        self.photo_preview = ""
        self.photo_outcome_uncertain = False
        self._status = "PAUSADO"
        self.error = self.notice = self._token = ""
        self.field_errors = {}
        self._owner = 0
        self.loading = self.editing = False
        self.editing_existing = False
        self.outcome_uncertain, self._pending_fields = False, {}
        self.editor_key += 1
        self._generation += 1

    async def _auth(self, write=False):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home or auth._account_type != "ONG":
            self.clear_local()
            return None
        if self._owner != auth._user_id or self._token != auth._auth_token:
            self.clear_local()
            self._owner, self._token = auth._user_id, auth._auth_token
        if not pet_management_read_enabled() or (write and os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1"):
            self.error = "Gerenciamento de animais ainda não está disponível."
            return None
        return auth

    def _accept(self, auth, token, generation):
        if token != auth._auth_token or self._owner != auth._user_id or generation != self._generation:
            return False
        if not auth.can_view_home:
            raise XanoSessionExpired()
        return True

    @rx.event
    async def load(self, page: int = 1):
        auth = await self._auth()
        if not auth or self.loading:
            return
        if not discovery_advanced_enabled() and page != 1:
            self.error = "Demais páginas aguardam validação funcional."
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error = True, ""
        self.empty_confirmed = False
        yield
        try:
            data = await list_pets(token, page=page, owned=True)
            if self._accept(auth, token, generation):
                if any(item["owner_id"] != auth._user_id for item in data["items"]):
                    raise ValueError()
                photos = {}
                photo_error = False
                if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
                    try:
                        photos = await get_pet_photos(token, [item["id"] for item in data["items"]], visible_pets=data["items"])
                    except XanoSessionExpired:
                        raise
                    except XanoServiceUnavailable:
                        photo_error = True
                if not self._accept(auth, token, generation):
                    return
                self.items = [_card(item, photo_url=photos.get(item["id"]) or "") for item in data["items"]]
                if photo_error:
                    self.error = "Não foi possível carregar as fotos; os animais continuam disponíveis."
                self.page, self.next_page = page, data["nextPage"] or 0
                self.pagination_unknown = data.get("paginationUnknown", False)
                self.empty_confirmed = data["itemsTotal"] == 0 and not data["items"]
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except XanoServiceUnavailable as error:
            if token == auth._auth_token and generation == self._generation:
                self.items, self.error = [], str(error)
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.items, self.error = [], "Não foi possível carregar seus animais."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def new_pet(self):
        if not await self._auth(write=True) or self.loading:
            return
        if self.outcome_uncertain:
            self.error = "Consulte seus pets e confirme o registro pendente antes de novo cadastro."
            return
        self.fields = encode_fields({"status": "PAUSADO"})
        self._pet_id = self._revision = 0
        self._status = "PAUSADO"
        self.editor_key += 1
        self.editing, self.error, self.notice = True, "", ""
        self.field_errors = {}
        self.editing_existing = False

    @rx.event
    async def edit_pet(self, pet_id: int):
        auth = await self._auth(write=True)
        if not auth or self.loading:
            return
        if self.outcome_uncertain:
            self.error = "Confirme primeiro o registro pendente; não repita a gravação."
            return
        token, generation = auth._auth_token, self._generation
        self.editing, self.fields = False, {}
        self.field_errors = {}
        self.photo_url, self.photo_notice, self.photo_preview = "", "", ""
        self.loading, self.error = True, ""
        yield
        try:
            data = await get_pet(token, pet_id)
            photo_url = ""
            photo_read_failed = False
            if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
                try:
                    photo_url = await get_pet_photo(token, pet_id) or ""
                except XanoSessionExpired:
                    raise
                except XanoServiceUnavailable:
                    photo_read_failed = True
            if self._accept(auth, token, generation):
                if data["owner_id"] != auth._user_id or data["status"] == "ADOTADO":
                    raise ValueError()
                self.fields = encode_fields(data)
                self._pet_id, self._revision = data["id"], data.get("revision", 0)
                self._status = data.get("status", "PAUSADO")
                self.editor_key += 1
                self.editing = True
                self.editing_existing = True
                self.photo_url = photo_url
                self.photo_notice = "Não foi possível consultar a foto atual." if photo_read_failed else ""
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível abrir o animal para edição."
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def preview_photo(self, files: list[rx.UploadFile]):
        auth = await self._auth(write=True)
        if (not auth or self.loading or not self.editing or not self._pet_id
                or os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") != "1"):
            return
        if len(files) != 1:
            self.error = "Selecione uma foto."
            return
        token, owner, pet_id, generation = auth._auth_token, auth._user_id, self._pet_id, self._generation
        self.loading, self.error, self.photo_preview = True, "", ""
        yield
        try:
            image = await read_pet_upload(files[0])
            if self._accept(auth, token, generation) and owner == auth._user_id and pet_id == self._pet_id:
                self.photo_preview = "data:image/jpeg;base64," + base64.b64encode(image.content).decode("ascii")
        except ImageValidationError as error:
            if token == auth._auth_token and generation == self._generation:
                self.error = str(error)
        finally:
            if generation == self._generation:
                self.loading = False

    @rx.event
    async def upload_photo(self, files: list[rx.UploadFile]):
        auth = await self._auth(write=True)
        if (not auth or self.loading or not self.editing or not self._pet_id
                or self.photo_outcome_uncertain or os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") != "1"):
            return
        if len(files) != 1:
            self.error = "Selecione uma foto."
            return
        token, owner, pet_id, generation = auth._auth_token, auth._user_id, self._pet_id, self._generation
        self.loading, self.error, self.photo_notice = True, "", ""
        refresh = False
        yield
        try:
            image = await read_pet_upload(files[0])
            if not self._accept(auth, token, generation) or owner != auth._user_id or pet_id != self._pet_id:
                return
            await upload_pet_photo(token, owner, pet_id, image)
            url = await get_pet_photo(token, pet_id)
            if not url:
                raise XanoServiceUnavailable("Não foi possível confirmar a foto.")
            if self._accept(auth, token, generation) and pet_id == self._pet_id:
                self.photo_url = url
                self.photo_preview = ""
                self.photo_notice = "Foto salva."
                refresh = True
        except ImageValidationError as error:
            if token == auth._auth_token and generation == self._generation:
                self.error = str(error)
        except ValueError:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Não foi possível preparar a foto."
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.photo_outcome_uncertain = True
                self.error = "Não foi possível confirmar a foto. Consulte o animal antes de tentar novamente."
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation and token == auth._auth_token:
            yield PetManagementState.load(self.page)

    @rx.event
    async def submit(self, form_data: dict):
        auth = await self._auth(write=True)
        if not auth or not self.editing or self.loading:
            return
        if self.outcome_uncertain:
            self.error = "Resultado anterior não confirmado. Atualize a listagem, sem repetir o envio."
            return
        try:
            payload = decode_form(form_data)
        except PetFormError as error:
            allowed = set(TEXT_LIMITS) | (set(ENUMS) - {"status"}) | BOOLEAN_FIELDS | {"age_months", "weight_kg", "uf"} | {"home_" + home for home in HOME_TYPES}
            if isinstance(form_data, dict):
                self.fields = {key: value for key, value in form_data.items() if key in allowed and isinstance(value, str)}
            self.field_errors = error.errors
            self.error = error.errors.get("_form", "Confira os campos indicados abaixo.")
            return
        except (ValueError, TypeError, KeyError):
            self.field_errors = {}
            self.error = "Não foi possível validar o formulário. Confira os dados e tente novamente."
            return
        self.field_errors = {}
        if not conventional_data_model_enabled():
            payload = {**payload, "status": self._status}
        token, generation = auth._auth_token, self._generation
        self.fields = encode_fields(payload)
        self._pending_fields = payload
        self.loading, self.error, self.notice = True, "", ""
        refresh = False
        yield
        try:
            creating = not self._pet_id
            saved = await save_pet(token, payload, pet_id=self._pet_id or None, **({"expected_revision": self._revision} if self._pet_id and not conventional_data_model_enabled() else {}))
            if self._accept(auth, token, generation):
                self.outcome_uncertain, self._pending_fields = False, {}
                self.editing, self.items = False, []
                self.notice = "Animal salvo."
                if creating and os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
                    self._pet_id = saved["id"]
                    self.editing_existing = self.editing = True
                    self.photo_notice = "Agora você pode adicionar uma foto."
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
                self.outcome_uncertain = True
                self.error = "Não foi possível confirmar. Campos preservados; recarregue o animal antes de repetir."
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation:
            from Pet_Finder.dashboard import DashboardState
            yield PetManagementState.load(1)
            yield DashboardState.load

    @rx.event
    async def set_availability(self, pet_id: int, status: str):
        auth = await self._auth(write=True)
        if not auth or self.loading or type(pet_id) is not int or status not in {"DISPONIVEL", "PAUSADO", "ARQUIVADO"}:
            return
        pet = next((item for item in self.items if item.pet_id == pet_id), None)
        if pet is None or pet.status == "ADOTADO":
            self.error = "O estado deste animal não pode ser alterado."
            return
        token, generation = auth._auth_token, self._generation
        self.loading, self.error, self.notice = True, "", ""
        refresh = False
        yield
        try:
            await set_pet_availability(token, pet_id, status)
            if self._accept(auth, token, generation):
                self.notice = "Estado atualizado."
                refresh = True
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.outcome_uncertain = True
                self.error = "Não foi possível confirmar o estado crítico. Consulte a listagem antes de repetir."
        finally:
            if generation == self._generation:
                self.loading = False
        if refresh and generation == self._generation:
            from Pet_Finder.dashboard import DashboardState
            yield PetManagementState.load(1)
            yield DashboardState.load

    @rx.event
    async def reconcile_existing_pet(self, pet_id: int):
        auth = await self._auth()
        if not auth or self.loading or not self.outcome_uncertain or type(pet_id) is not int or not any(p.pet_id == pet_id for p in self.items):
            return
        token, generation = auth._auth_token, self._generation
        self.loading = True
        yield
        try:
            value = await get_pet(token, pet_id)
            if self._accept(auth, token, generation):
                pending = {k: self._pending_fields[k] for k in COMMON_EDITABLE if k in self._pending_fields}
                actual = {k: value[k] for k in COMMON_EDITABLE}
                if value["owner_id"] != auth._user_id or actual != pending:
                    raise ValueError()
                self._pet_id, self._revision = value["id"], value.get("revision", 0)
                self.fields = encode_fields(value)
                self.outcome_uncertain, self._pending_fields = False, {}
                self.editing = False
                self.notice = "Registro escolhido conferido. O envio anterior não será repetido."
        except XanoSessionExpired:
            if token == auth._auth_token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if token == auth._auth_token and generation == self._generation:
                self.error = "Registro não confirmado. Intenção preservada; nenhuma gravação foi repetida."
        finally:
            if generation == self._generation:
                self.loading = False


def pet_management_view(heading):
    fields = []
    def field_error(key):
        return rx.cond(PetManagementState.field_errors.get(key, "") != "", rx.text(PetManagementState.field_errors.get(key, ""), role="alert", color="#B91C1C"))
    for key, limit in TEXT_LIMITS.items():
        control = rx.text_area if limit >= 1000 else rx.input
        fields.append(rx.vstack(rx.text(LABELS[key]), control(name=key, default_value=PetManagementState.fields.get(key, ""), max_length=limit, width="100%"), field_error(key), width="100%"))
    for key, values in ENUMS.items():
        if key != "status":
            fields.append(rx.vstack(rx.text(LABELS[key]), pet_select(values, LABELS[key], name=key, default_value=PetManagementState.fields.get(key, "")), field_error(key), width="100%"))
    for key in sorted(BOOLEAN_FIELDS):
        fields.append(rx.vstack(rx.text(LABELS[key]), rx.select(["Não informado", "Sim", "Não"], name=key, default_value=PetManagementState.fields.get(key, "Não informado")), field_error(key), width="100%"))
    for key, label in [("age_months", "Idade em meses (opcional)"), ("weight_kg", "Peso em kg (opcional)")]:
        fields.append(rx.vstack(rx.text(label), rx.input(name=key, default_value=PetManagementState.fields.get(key, ""), type="number", step="any"), field_error(key), width="100%"))
    fields.append(rx.vstack(rx.text("UF"), rx.select(sorted(UFS - {""}), name="uf", default_value=PetManagementState.fields.get("uf", "")), field_error("uf"), width="100%"))
    fields.extend(rx.checkbox(CHOICE_LABELS[home], name="home_" + home, default_checked=PetManagementState.fields.get("home_" + home, "false") == "true") for home in sorted(HOME_TYPES))
    photo_controls = rx.text("Envio de fotos ainda não está disponível.", color="#6B7280")
    if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") == "1":
        photo_controls = rx.cond(PetManagementState.editing_existing, rx.vstack(
            rx.upload(rx.button("Selecionar foto", type="button", variant="soft"), id="pet-photo", max_files=1,
                      accept={"image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"], "image/webp": [".webp"]}),
            rx.foreach(rx.selected_files("pet-photo"), lambda name: rx.text(name)),
            rx.button("Pré-visualizar", type="button", on_click=PetManagementState.preview_photo(rx.upload_files("pet-photo")), disabled=PetManagementState.loading),
            rx.cond(PetManagementState.photo_preview != "", rx.image(src=PetManagementState.photo_preview, alt="Pré-visualização da foto", max_width="20rem")),
            rx.button("Adicionar foto", type="button", on_click=PetManagementState.upload_photo(rx.upload_files("pet-photo")),
                      disabled=PetManagementState.loading | PetManagementState.photo_outcome_uncertain, loading=PetManagementState.loading),
            rx.cond(PetManagementState.photo_url != "", rx.image(src=PetManagementState.photo_url, alt="Foto salva do animal", max_width="20rem")),
            rx.cond(PetManagementState.photo_notice != "", rx.text(PetManagementState.photo_notice, role="status")),
            spacing="3", align="start"), rx.text("A foto é opcional e pode ser adicionada depois de salvar o animal."))
    return rx.cond(LoginState.account_type == "ONG", rx.vstack(
        heading("Meus pets", "Gerencie seus animais. Arquivar preserva o histórico; ADOTADO é definido pela conclusão de adoção."),
        rx.hstack(rx.button("Atualizar meus pets", on_click=PetManagementState.load(1), loading=PetManagementState.loading), rx.button("Cadastrar pet", on_click=PetManagementState.new_pet, disabled=PetManagementState.loading | PetManagementState.outcome_uncertain | (os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1") | (not conventional_data_model_enabled()), color_scheme="purple")),
        rx.cond(PetManagementState.error != "", rx.text(PetManagementState.error, role="alert", color="#B91C1C")),
        rx.cond(PetManagementState.notice != "", rx.text(PetManagementState.notice, role="status", color="#5B21B6")),
        rx.cond(PetManagementState.empty_confirmed, rx.text("Você ainda não possui animais cadastrados.")),
        rx.cond(PetManagementState.pagination_unknown, rx.text("O serviço não informou se existem outras páginas.")),
        rx.foreach(PetManagementState.items, lambda pet: rx.hstack(rx.cond(pet.photo_url != "", rx.image(src=pet.photo_url, alt="Foto do animal", width="4rem", height="4rem", object_fit="cover"), rx.icon("paw-print", size=28)), rx.text(pet.name), rx.badge(pet.status, color_scheme="purple"), rx.text(pet.location), rx.button("Disponível", on_click=PetManagementState.set_availability(pet.pet_id, "DISPONIVEL"), disabled=PetManagementState.loading | (pet.status == "ADOTADO") | (os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1")), rx.button("Pausar", on_click=PetManagementState.set_availability(pet.pet_id, "PAUSADO"), disabled=PetManagementState.loading | (pet.status == "ADOTADO") | (os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1")), rx.button("Arquivar", on_click=PetManagementState.set_availability(pet.pet_id, "ARQUIVADO"), disabled=PetManagementState.loading | (pet.status == "ADOTADO") | (os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1")), rx.button("Editar informações", on_click=PetManagementState.edit_pet(pet.pet_id), disabled=PetManagementState.loading | PetManagementState.outcome_uncertain | (pet.status == "ADOTADO") | (os.getenv("PETFINDER_PET_MANAGEMENT_ENABLED", "") != "1")), rx.cond(PetManagementState.outcome_uncertain, rx.button("Conferir registro pendente", on_click=PetManagementState.reconcile_existing_pet(pet.pet_id), disabled=PetManagementState.loading)), width="100%")),
        rx.hstack(rx.button("Anterior", on_click=PetManagementState.load(PetManagementState.page - 1), disabled=(PetManagementState.page <= 1) | PetManagementState.loading | (not discovery_advanced_enabled())), rx.button("Próxima", on_click=PetManagementState.load(PetManagementState.next_page), disabled=(PetManagementState.next_page == 0) | PetManagementState.loading | (not discovery_advanced_enabled()))),
        rx.cond(PetManagementState.editing, rx.vstack(rx.form(rx.vstack(*fields, rx.button("Salvar animal", type="submit", loading=PetManagementState.loading, disabled=PetManagementState.outcome_uncertain, color_scheme="purple"), spacing="3", width="100%"), key=PetManagementState.editor_key, on_submit=PetManagementState.submit, reset_on_submit=False, width="100%"), photo_controls, width="100%")),
        align="stretch", spacing="4", width="100%"), rx.text("Área exclusiva para ONGs."))
