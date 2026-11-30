"""Transient authentication held exclusively in the Reflex backend state.

There is no persistent login cookie or refresh flow. Missing server state fails
closed. Clearing this state does not revoke an already issued Xano token.
"""

import time
import os
from typing import Any

import reflex as rx
from Pet_Finder.features import profile_read_enabled, profile_write_enabled

from Pet_Finder.services.xano import (
    XanoAuthError,
    XanoSessionExpired,
    authenticate,
    get_current_user,
)


class LoginState(rx.State):
    show_password: bool = False
    is_loading: bool = False
    error_message: str = ""
    info_message: str = ""
    account_fields: dict[str, str] = {}
    profile_loading: bool = False
    profile_error: str = ""
    profile_message: str = ""
    profile_saving: bool = False
    profile_form_key: int = 0

    # Backend-only vars: no setters, client storage, or frontend serialization.
    _auth_token: str = ""
    _expires_at: float = 0.0
    _user_id: int = 0
    _user_name: str = ""
    _account_type: str = ""
    _home_verified: bool = False
    _profile_request_id: int = 0

    def _has_valid_session(self) -> bool:
        return bool(
            self._auth_token and self._user_id > 0
            and self._account_type in ("ADOTANTE", "ONG")
            and time.time() < self._expires_at
        )

    def _clear_session(self):
        self._profile_request_id += 1
        self.profile_form_key += 1
        self.account_fields = {}
        self.profile_error = ""
        self.profile_loading = False
        self.profile_message = ""
        self.profile_saving = False
        self._auth_token = ""
        self._expires_at = 0.0
        self._user_id = 0
        self._user_name = ""
        self._account_type = ""
        self._home_verified = False

    async def _clear_feature_states(self):
        # Isolated state instances used by unit tests have no sibling state tree.
        if self.parent_state is None:
            return
        from Pet_Finder.quiz import QuizState
        from Pet_Finder.catalog import CatalogState
        from Pet_Finder.adoptions import AdoptionState
        from Pet_Finder.communication import CommunicationState
        from Pet_Finder.pet_management import PetManagementState
        from Pet_Finder.organizations import OrganizationState, PublicOrganizationState
        from Pet_Finder.dashboard import DashboardState
        from Pet_Finder.home import HomeState
        for state_class in (QuizState, CatalogState, AdoptionState, CommunicationState, PetManagementState, OrganizationState, PublicOrganizationState, DashboardState):
            state = await self.get_state(state_class)
            state.clear_local()
        home = await self.get_state(HomeState)
        home.active_section, home.mobile_menu_open = "home", False

    @rx.event
    async def load_account_profile(self):
        if self.profile_saving:
            return
        self._profile_request_id += 1
        request_id = self._profile_request_id
        self.account_fields = {}
        self.profile_error = ""
        self.profile_message = ""
        if not profile_read_enabled():
            self.profile_error = "A consulta de perfil aguarda validação final."
            return
        if not self.can_view_home:
            self._clear_session()
            yield rx.redirect("/login")
            return
        from Pet_Finder.services.profile import get_account_profile
        token, owner, kind = self._auth_token, self._user_id, self._account_type
        self.profile_loading = True
        yield
        try:
            data = await get_account_profile(token, owner, kind)
            if (self._auth_token != token or self._user_id != owner or self._account_type != kind
                    or self._profile_request_id != request_id):
                return
            if not self.can_view_home:
                raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
            fields = {key: data[key] or "" for key in ("name", "email", "phone", "address", "city", "uf")}
            profile = data["adopter_profile"] if kind == "ADOTANTE" else data["ngo_profile"]
            fields["document"] = profile.get("cpf_masked" if kind == "ADOTANTE" else "cnpj_masked") or ""
            fields["description"] = profile.get("about_me" if kind == "ADOTANTE" else "description", "")
            if kind == "ADOTANTE":
                prefs = profile["adoption_preferences"]
                for key in ("species", "sizes", "age_ranges"):
                    fields[key] = ", ".join(prefs[key])
                for key in ("preferred_sex", "preferred_city", "preferred_uf", "description"):
                    fields["preference_" + key] = prefs[key] or ""
                for key, value in profile["consents"].items():
                    fields["consent_" + key] = "Permitido" if value else "Não permitido"
            self.account_fields = fields
            self.profile_form_key += 1
            self._user_name = data["name"]
        except XanoSessionExpired:
            if self._auth_token == token and self._profile_request_id == request_id:
                self._clear_session()
                yield rx.redirect("/login")
        except Exception:
            if self._auth_token == token and self._profile_request_id == request_id:
                self.profile_error = "Não foi possível carregar o perfil. Tente novamente."
        finally:
            if self._auth_token == token and self._profile_request_id == request_id:
                self.profile_loading = False

    @rx.event
    async def save_account_profile(self, form_data: dict[str, Any]):
        if not profile_write_enabled() or not profile_read_enabled():
            self.profile_error = "Atualização de perfil ainda indisponível."
            return
        if not self.can_view_home:
            self._clear_session()
            yield rx.redirect("/login")
            return
        if self.profile_saving or self.profile_loading:
            return
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in form_data.items()):
            self.profile_error = "Confira os campos informados."
            return
        token, owner, kind = self._auth_token, self._user_id, self._account_type
        request_id = self._profile_request_id
        from Pet_Finder.services.profile import update_account_profile
        common = ("name", "phone", "address", "city", "uf")
        payload = {key: form_data.get(key, "").strip() for key in common}
        payload["uf"] = payload["uf"].upper()
        if kind == "ONG":
            payload["description"] = form_data.get("description", "").strip()
        else:
            payload["about_me"] = form_data.get("description", "").strip()
            prefs = {key: [v.strip() for v in form_data.get(key, "").split(",") if v.strip()]
                     for key in ("species", "sizes", "age_ranges")}
            prefs.update({key: form_data.get("preference_" + key, "").strip()
                          for key in ("preferred_city", "preferred_uf", "description")})
            prefs["preferred_sex"] = form_data.get("preference_preferred_sex", "").strip() or None
            payload["adoption_preferences"] = prefs
        self.profile_saving = True
        self.profile_message = self.profile_error = ""
        yield
        reload_profile = False
        try:
            await update_account_profile(token, owner, kind, payload)
            if (self.can_view_home and self._auth_token == token and self._user_id == owner
                    and self._account_type == kind and self._profile_request_id == request_id):
                self.profile_message = "Atualização confirmada. Consulte novamente para conferir os dados salvos."
                reload_profile = True
        except XanoSessionExpired:
            if self._auth_token == token and self._profile_request_id == request_id:
                self._clear_session()
                yield rx.redirect("/login")
        except Exception:
            if self._auth_token == token and self._profile_request_id == request_id:
                self.profile_error = "Não foi possível confirmar a atualização. Os campos preenchidos foram preservados. Consulte o perfil antes de repetir."
        finally:
            if self._auth_token == token and self._profile_request_id == request_id:
                self.profile_saving = False
        if (reload_profile and self._auth_token == token and self._profile_request_id == request_id
                and self.can_view_home):
            yield LoginState.load_account_profile

    @rx.var(cache=False)
    def can_view_home(self) -> bool:
        return self._home_verified and self._has_valid_session()

    @rx.var(cache=False)
    def display_name(self) -> str:
        return self._user_name if self.can_view_home else ""

    @rx.var(cache=False)
    def account_type(self) -> str:
        return self._account_type if self.can_view_home else ""

    @rx.event
    def toggle_password_visibility(self):
        self.show_password = not self.show_password

    @rx.event
    def explain_password_recovery(self):
        self.info_message = "A recuperação de senha ainda não está disponível neste aplicativo. Nenhum e-mail foi enviado."

    @rx.event
    def redirect_if_authenticated(self):
        if self.can_view_home:
            return rx.redirect("/home")

    @rx.event
    async def handle_submit(self, form_data: dict[str, Any]):
        # Credentials are submitted once by the form, never stored in State vars.
        email = form_data.get("email", "")
        password = form_data.pop("password", "")
        form_data.clear()
        if self.is_loading:
            return
        self._clear_session()
        self.error_message = ""
        self.info_message = ""
        if (
            not isinstance(email, str) or not isinstance(password, str)
            or not email.strip() or not password
        ):
            self.error_message = "Informe seu e-mail e senha para continuar."
            return

        self.is_loading = True
        try:
            # Clear on the server before establishing another account's session;
            # do not rely on the browser running queued cleanup events.
            await self._clear_feature_states()
            yield
            session = await authenticate(email, password)
            self._auth_token = session.token
            self._expires_at = session.expires_at
            self._user_id = session.user.user_id
            self._user_name = session.user.name
            self._account_type = session.user.account_type
            if not self._has_valid_session():
                raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
            self._home_verified = True
        except XanoAuthError as exc:
            self._clear_session()
            self.error_message = str(exc)
        except Exception:
            self._clear_session()
            self.error_message = "Não foi possível entrar agora. Tente novamente mais tarde."
        finally:
            password = ""
            self.is_loading = False
        if self.can_view_home:
            yield rx.redirect("/home")

    @rx.event
    async def require_auth(self):
        self.account_fields = {}
        self._profile_request_id += 1
        self._home_verified = False
        if not self._has_valid_session():
            self._clear_session()
            self.error_message = "Entre com seu e-mail e senha para continuar."
            from Pet_Finder.quiz import QuizState
            yield QuizState.clear_local
            yield rx.redirect("/login")
            return
        yield
        try:
            user = await get_current_user(self._auth_token)
            if user.user_id != self._user_id:
                raise XanoSessionExpired("Sua sessão não é válida. Entre novamente.")
            self._account_type = user.account_type
            self._user_name = user.name
            if not self._has_valid_session():
                raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
            self._home_verified = True
        except XanoAuthError as exc:
            self._clear_session()
            self.error_message = str(exc)
        except Exception:
            self._clear_session()
            self.error_message = "Não foi possível validar sua sessão. Entre novamente."
        if not self.can_view_home:
            yield rx.redirect("/login")

    @rx.event
    def logout(self):
        self._clear_session()
        self.error_message = ""
        self.info_message = ""
        self.show_password = False
        from Pet_Finder.quiz import QuizState
        from Pet_Finder.catalog import CatalogState
        from Pet_Finder.adoptions import AdoptionState
        from Pet_Finder.communication import CommunicationState
        from Pet_Finder.pet_management import PetManagementState
        from Pet_Finder.organizations import OrganizationState
        return [QuizState.clear_local, CatalogState.clear_local, AdoptionState.clear_local, CommunicationState.clear_local, PetManagementState.clear_local, OrganizationState.clear_local, rx.redirect("/login")]

    @rx.event
    async def logout_and_clear(self):
        self.logout()  # Immediately deny access and clear the private auth token.
        try:
            await self._clear_feature_states()
        except Exception:
            self.error_message = "Sessão encerrada. Atualize a página antes de entrar novamente."
        return rx.redirect("/login")
