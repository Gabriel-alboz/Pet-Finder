"""Quiz wizard backed by staged GET/PUT, disabled until backend approval."""
import os
import reflex as rx
from Pet_Finder.auth import LoginState
from Pet_Finder.features import quiz_read_enabled
from Pet_Finder.domain.quiz import validate_answers, FLAGS
from Pet_Finder.domain.profile_validation import UFS
from Pet_Finder.services.quiz import quiz_request
from Pet_Finder.services.xano import XanoSessionExpired

QUESTIONS = [
    ("species", "Qual espécie deseja adotar?", {"Cão": "CAO", "Gato": "GATO", "Outra": "OUTRO", "Sem preferência": "SEM_PREFERENCIA"}),
    ("size", "Qual porte prefere?", {"Pequeno": "PEQUENO", "Médio": "MEDIO", "Grande": "GRANDE", "Sem preferência": "SEM_PREFERENCIA"}),
    ("home_type", "Em qual tipo de residência mora?", {"Apartamento": "APARTAMENTO", "Casa": "CASA", "Sítio": "SITIO"}),
    ("outdoor_space", "Possui espaço externo?", {"Sim": True, "Não": False}),
    ("daily_time", "Quanto tempo diário pode dedicar ao animal?", {"Até uma hora": "ATE_1H", "De uma a três horas": "1_A_3H", "Mais de três horas": "MAIS_3H"}),
    ("activity_level", "Qual seu nível de atividade?", {"Baixo": "BAIXO", "Moderado": "MODERADO", "Alto": "ALTO"}),
    ("has_children", "Possui crianças em casa?", {"Sim": True, "Não": False}),
    ("has_other_animals", "Possui outros animais?", {"Sim": True, "Não": False}),
    ("age_range", "Qual faixa etária prefere?", {"Filhote": "FILHOTE", "Adulto": "ADULTO", "Idoso": "IDOSO", "Sem preferência": "SEM_PREFERENCIA"}),
    ("personality", "Qual personalidade procura?", {"Tranquilo": "TRANQUILO", "Brincalhão": "BRINCALHAO", "Independente": "INDEPENDENTE", "Sem preferência": "SEM_PREFERENCIA"}),
    ("accept_special_needs", "Aceita animais com necessidades especiais?", {"Sim": True, "Não": False}),
    ("experience", "Qual sua experiência com pets?", {"Primeira adoção": "PRIMEIRA_ADOCAO", "Alguma experiência": "ALGUMA", "Experiente": "EXPERIENTE"}),
    ("city", "Em qual cidade procura um pet?", {}),
    ("uf", "Em qual estado procura um pet?", {uf: uf for uf in sorted(UFS - {""})}),
]


class QuizState(rx.State):
    step: int = 0
    answers: dict[str, str] = {}
    error: str = ""
    message: str = ""
    loading: bool = False
    loaded: bool = False
    _owner_id: int = 0
    _generation: int = 0

    @rx.event
    def clear_local(self):
        self._generation += 1
        self.step, self.answers, self.error, self.message = 0, {}, "", ""
        self.loading, self._owner_id = False, 0
        self.loaded = False

    @rx.var
    def question(self) -> str:
        return QUESTIONS[self.step][1]

    @rx.var
    def options(self) -> list[str]:
        return list(QUESTIONS[self.step][2])

    @rx.var
    def current_answer(self) -> str:
        return self.answers.get(QUESTIONS[self.step][0], "")

    @rx.var
    def is_city(self) -> bool:
        return QUESTIONS[self.step][0] == "city"

    @rx.var
    def progress(self) -> int:
        return round((self.step + 1) * 100 / len(QUESTIONS))

    async def _authorized(self):
        auth = await self.get_state(LoginState)
        if not auth.can_view_home or auth._account_type != "ADOTANTE":
            self.answers = {}
            self.loaded = False
            self._owner_id = 0
            return None
        if self._owner_id != auth._user_id:
            self._generation += 1
            self.answers, self.step, self.message = {}, 0, ""
            self.loaded = False
            self._owner_id = auth._user_id
        return auth

    @rx.event
    async def choose(self, value: str):
        if not await self._authorized():
            return rx.redirect("/login")
        key, _, options = QUESTIONS[self.step]
        if (key == "city" and len(value) <= 120) or value in options:
            self.answers = {**self.answers, key: value}
            self.loaded = False
            self.error = self.message = ""

    @rx.event
    async def next(self):
        if not await self._authorized():
            return rx.redirect("/login")
        if not self.current_answer.strip():
            self.error = "Escolha uma resposta para continuar."
        elif self.step < len(QUESTIONS) - 1:
            self.step += 1
            self.error = ""

    @rx.event
    async def previous(self):
        if not await self._authorized():
            return rx.redirect("/login")
        self.step = max(0, self.step - 1)
        self.error = ""

    @rx.event
    async def restart(self):
        if not await self._authorized():
            return rx.redirect("/login")
        self.answers, self.step, self.message, self.error = {}, 0, "", ""
        self.loaded = False

    @rx.event
    async def load(self):
        auth = await self._authorized()
        if not auth:
            yield rx.redirect("/login")
            return
        if self.loading or not quiz_read_enabled():
            return
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.loading, self.error, self.message = True, "", ""
        self.loaded = False
        yield
        try:
            answers = await quiz_request(token)
            if generation == self._generation and auth.can_view_home and auth._auth_token == token and auth._user_id == owner:
                if answers is None:
                    self.answers = {}
                    self.message = "Você ainda não salvou respostas."
                else:
                    self.answers = {key: str(answers[key]) if key == "city" else
                                    next(label for label, value in options.items() if value == answers[key])
                                    for key, _, options in QUESTIONS}
                    self.step = 0
                    self.loaded = True
                    self.message = "Respostas anteriores carregadas."
        except XanoSessionExpired:
            if generation == self._generation and auth._auth_token == token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if generation == self._generation and auth._auth_token == token:
                self.error = "Não foi possível carregar suas respostas."
        finally:
            if generation == self._generation and auth._auth_token == token:
                self.loading = False

    @rx.event
    async def save(self):
        auth = await self._authorized()
        if not auth:
            yield rx.redirect("/login")
            return
        if self.loading or os.getenv("PETFINDER_QUIZ_ENABLED", "") != "1":
            return
        try:
            typed = {key: self.answers.get(key, "").strip() if key == "city"
                     else options.get(self.answers.get(key, "")) for key, _, options in QUESTIONS}
            typed = validate_answers(typed)
        except ValueError:
            self.error = "Responda todas as perguntas antes de salvar."
            return
        token, owner, generation = auth._auth_token, auth._user_id, self._generation
        self.loading, self.error, self.message = True, "", ""
        show_results = False
        yield
        try:
            await quiz_request(token, typed)
            if generation == self._generation and auth.can_view_home and auth._auth_token == token and auth._user_id == owner:
                self.loaded = True
                self.message = "Respostas salvas. Você pode refazer o quiz quando quiser."
                show_results = True
        except XanoSessionExpired:
            if generation == self._generation and auth._auth_token == token:
                auth._clear_session()
                self.clear_local()
                yield rx.redirect("/login")
        except Exception:
            if generation == self._generation and auth._auth_token == token:
                self.error = "Não foi possível confirmar o salvamento. Suas respostas foram preservadas."
        finally:
            if generation == self._generation and auth._auth_token == token:
                self.loading = False
        if show_results and generation == self._generation and auth.can_view_home and auth._auth_token == token and auth._user_id == owner:
            from Pet_Finder.catalog import CatalogState
            from Pet_Finder.home import HomeState
            yield HomeState.open_section("pets")
            yield CatalogState.search(1, True)


def quiz_view(heading):
    from Pet_Finder.catalog import CatalogState
    from Pet_Finder.home import HomeState
    if os.getenv("PETFINDER_QUIZ_ENABLED", "") != "1":
        return rx.cond(LoginState.account_type == "ADOTANTE", rx.vstack(
            heading("Meu quiz salvo", "Consulta das suas respostas. A gravação ainda não está disponível; o catálogo permanece acessível sem quiz."),
            rx.button("Consultar respostas salvas", on_click=QuizState.load, loading=QuizState.loading, color_scheme="purple"),
            rx.cond(QuizState.error != "", rx.text(QuizState.error, role="alert", color="#B91C1C")),
            rx.cond(QuizState.message != "", rx.text(QuizState.message, role="status", color="#5B21B6")),
            rx.cond(QuizState.loaded, rx.button("Ver pets compatíveis", on_click=[HomeState.open_section("pets"), CatalogState.search(1, True)], disabled=QuizState.loading, variant="soft")),
            rx.cond(QuizState.loaded, rx.vstack(*[
                rx.vstack(rx.text(question, font_weight="600"), rx.text(QuizState.answers.get(key, "")), align="start", width="100%")
                for key, question, _ in QUESTIONS], spacing="3", align="stretch", width="100%")),
            spacing="4", align="stretch", width="100%"), rx.text("O quiz é destinado a adotantes."))
    return rx.cond(LoginState.account_type == "ADOTANTE",
        rx.vstack(
            heading("Quiz de compatibilidade", "O quiz é opcional. Você pode buscar pets diretamente no catálogo."),
            rx.button("Carregar respostas salvas", on_click=QuizState.load, loading=QuizState.loading, variant="soft"),
            rx.progress(value=QuizState.progress, color_scheme="purple", width="100%"),
            rx.heading(QuizState.question, size="4", color="#1F2937"),
            rx.cond(QuizState.is_city,
                    rx.input(value=QuizState.current_answer, on_change=QuizState.choose, max_length=120, aria_label="Cidade"),
                    rx.select(QuizState.options, value=QuizState.current_answer, on_change=QuizState.choose,
                              placeholder="Selecione sua resposta", aria_label="Resposta")),
            rx.cond(QuizState.error != "", rx.text(QuizState.error, role="alert", color="#B91C1C")),
            rx.cond(QuizState.message != "", rx.text(QuizState.message, role="status", color="#5B21B6")),
            rx.cond(QuizState.loaded, rx.button("Ver pets compatíveis", on_click=[HomeState.open_section("pets"), CatalogState.search(1, True)], disabled=QuizState.loading, variant="soft")),
            rx.flex(
                rx.button("Voltar", on_click=QuizState.previous, disabled=QuizState.step == 0, variant="soft"),
                rx.cond(QuizState.step < len(QUESTIONS)-1,
                        rx.button("Avançar", on_click=QuizState.next, color_scheme="purple"),
                        rx.button("Salvar respostas", on_click=QuizState.save, loading=QuizState.loading, color_scheme="purple")),
                rx.button("Refazer quiz", on_click=QuizState.restart, variant="soft"),
                gap="1rem", wrap="wrap"),
            spacing="5", align="stretch", width="100%", padding="1.5rem", border="1px solid #E5E7EB",
            border_radius="1.2rem", background="#FFFFFF"),
        rx.text("O quiz é destinado às contas de adotantes.", color="#6B7280"))
