"""Private read UI, activated only after final manual two-account validation."""
import reflex as rx
import os
from Pet_Finder.auth import LoginState
from Pet_Finder.account_settings import _block, _field, _grid, _notice
from Pet_Finder.features import profile_write_enabled, organization_read_enabled


def _edit_field(key, label):
    return rx.vstack(
        rx.el.label(label, html_for="edit-" + key, color="#374151", font_weight="600"),
        rx.input(id="edit-" + key, name=key, default_value=LoginState.account_fields.get(key, ""),
                 width="100%", color="#1F2937", background="#FFFFFF", border="1px solid #D1D5DB",
                 border_radius="0.85rem", height="3.15rem"),
        align="stretch", width="100%", spacing="2")


def _edit_form():
    return rx.form(
        rx.vstack(
            _grid(*[_edit_field(key, label) for key, label in (("name", "Nome"), ("phone", "Telefone com DDD"),
                        ("address", "Endereço"), ("city", "Cidade"), ("uf", "UF"), ("description", "Apresentação"))]),
            rx.cond(LoginState.account_type == "ADOTANTE",
                _grid(*[_edit_field(key, label) for key, label in (("species", "Espécies, separadas por vírgula"),
                    ("sizes", "Portes, separados por vírgula"), ("age_ranges", "Faixas etárias, separadas por vírgula"),
                    ("preference_preferred_sex", "Sexo preferido"), ("preference_preferred_city", "Cidade de interesse"),
                    ("preference_preferred_uf", "UF de interesse"), ("preference_description", "Descrição do pet desejado"))])),
            rx.button("Salvar alterações", type="submit", loading=LoginState.profile_saving, color_scheme="purple"),
            align="stretch", width="100%", spacing="4"),
        on_submit=LoginState.save_account_profile, reset_on_submit=False, key=LoginState.profile_form_key, width="100%")


def profile_view(heading):
    from Pet_Finder.organizations import public_organization_form
    return rx.vstack(
        heading("Configurações da conta", "Consulte os dados privados da sua conta."),
        rx.button("Consultar meu perfil", on_click=LoginState.load_account_profile,
                  loading=LoginState.profile_loading, disabled=LoginState.profile_saving, color_scheme="purple"),
        rx.cond(LoginState.profile_error != "", _notice(LoginState.profile_error)),
        rx.cond(LoginState.profile_message != "", _notice(LoginState.profile_message)),
        rx.cond(LoginState.account_fields.contains("name"),
            rx.vstack(
                _block("Dados da conta", "Documentos são exibidos somente mascarados.",
                    _grid(*[_field(key, label, value=LoginState.account_fields.get(key, ""), placeholder="")
                            for key, label in (("name", "Nome"), ("email", "E-mail"),
                                               ("phone", "Telefone"), ("address", "Endereço"),
                                               ("city", "Cidade"), ("uf", "Estado"),
                                               ("document", "Documento mascarado"))])),
                _block("Apresentação", "Informações da sua conta.",
                       rx.text(LoginState.account_fields.get("description", ""), white_space="pre-wrap")),
                rx.cond(LoginState.account_type == "ADOTANTE",
                    _block("Preferências de adoção", "O quiz é opcional.",
                        _grid(*[_field(key, label, value=LoginState.account_fields.get(key, ""), placeholder="")
                                for key, label in (("species", "Espécies"), ("sizes", "Portes"),
                                                   ("age_ranges", "Idades"), ("preference_preferred_sex", "Sexo"),
                                                   ("preference_preferred_city", "Cidade de interesse"),
                                                   ("preference_preferred_uf", "Estado de interesse"))]),
                        rx.text(LoginState.account_fields.get("preference_description", ""), white_space="pre-wrap"),
                        _grid(
                            _field("discoverable", "Descoberta por ONGs", value=LoginState.account_fields.get("consent_discoverable_by_ngos", ""), placeholder=""),
                            _field("ngo-contact", "Contato por ONGs", value=LoginState.account_fields.get("consent_allow_ngo_contact", ""), placeholder="")))),
                (_block("Editar perfil", "E-mail e documentos não são editáveis aqui.", _edit_form())
                 if profile_write_enabled()
                 else _notice("Edição aguarda a validação funcional autorizada do contrato de atualização.")),
                width="100%", spacing="5", align="stretch")),
        *([public_organization_form()] if organization_read_enabled() else []),
        width="100%", spacing="5", align="stretch")
