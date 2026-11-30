"""Shared presentation for canonical pet values; does not change API contracts."""
import reflex as rx

CHOICE_LABELS = {
    "CAO": "Cão", "GATO": "Gato", "OUTRO": "Outra espécie",
    "MACHO": "Macho", "FEMEA": "Fêmea", "DESCONHECIDO": "Não informado",
    "FILHOTE": "Filhote", "ADULTO": "Adulto", "IDOSO": "Idoso",
    "PEQUENO": "Pequeno", "MEDIO": "Médio", "GRANDE": "Grande",
    "BAIXO": "Baixo", "MODERADO": "Moderado", "ALTO": "Alto",
    "PAUSADO": "Pausado", "DISPONIVEL": "Disponível", "ARQUIVADO": "Arquivado", "ADOTADO": "Adotado",
    "APARTAMENTO": "Apartamento", "CASA": "Casa", "SITIO": "Sítio",
    "true": "Sim", "false": "Não",
}


def pet_select(options, label, *, value=None, default_value=None, name=None, on_change=None, required=False):
    props = {"required": required}
    if value is not None:
        props["value"] = value
    if default_value is not None:
        props["default_value"] = default_value
    if name is not None:
        props["name"] = name
    if on_change is not None:
        props["on_change"] = on_change
    return rx.select.root(
        rx.select.trigger(placeholder=label, aria_label=label, width="100%"),
        rx.select.content(*[rx.select.item(CHOICE_LABELS.get(code, code), value=code) for code in sorted(options)], color_scheme="purple"),
        **props)
