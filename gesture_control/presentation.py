"""Envio de setas e registro de ações simuladas."""

from collections.abc import Callable  # Indica o tipo da função que recebe o nome de uma tecla.
import logging  # Registra as ações reais e simuladas.
import sys  # Identifica se o programa está rodando no macOS.

from . import config  # Fornece os nomes das setas configuradas.
from .gesture_controller import Action  # Traz as opções de ação que o executor recebe.

# Avançar e voltar viram setas. Pausar e reativar mudam o estado do controlador.
SLIDE_KEYS = {Action.NEXT: config.NEXT_KEY, Action.PREVIOUS: config.PREVIOUS_KEY}
logger = logging.getLogger(__name__)


def load_keyboard() -> Callable[[str], None]:
    try:
        import pyautogui  # Simula o pressionamento das setas na janela em foco.

        # No macOS, verifica se o processo pode enviar teclas a outros aplicativos.
        if sys.platform == "darwin":
            import Quartz  # Consulta a permissão do macOS para enviar teclas.

            if not Quartz.CGPreflightPostEventAccess():
                raise RuntimeError(
                    "Envio de teclas bloqueado pelo macOS. Autorize o aplicativo que "
                    "executa o Python em Ajustes do Sistema > Privacidade e Segurança > Acessibilidade."
                )
    except (ImportError, OSError) as error:
        raise RuntimeError(f"Não foi possível iniciar o controle do teclado: {error}") from error
    return pyautogui.press


class Presentation:
    def __init__(self, *, dry_run: bool, press: Callable[[str], None] | None = None) -> None:
        self.dry_run = dry_run
        # Os testes podem fornecer uma função que registra as teclas sem pressioná-las.
        self._press = press

    # O PyAutoGUI é carregado somente quando o envio real precisa ser preparado.
    def prepare(self) -> None:
        if not self.dry_run and self._press is None:
            self._press = load_keyboard()

    def execute(self, action: Action) -> None:
        key = SLIDE_KEYS.get(action)
        # Na simulação, a ação aparece no terminal e nenhuma tecla é enviada.
        if self.dry_run:
            logger.info("Simulação: %s", action.value)
        elif key is not None:
            if self._press is None:
                raise RuntimeError("O teclado ainda não foi preparado.")
            try:
                self._press(key)
            except Exception as error:
                raise RuntimeError(f"Falha ao enviar a seta {key}: {error}") from error
            logger.info("%s | tecla: %s", action.value, key)
        else:
            logger.info("%s", action.value)
