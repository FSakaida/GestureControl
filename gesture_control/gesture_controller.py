"""Máquina de estados de controle, independente da câmera e do teclado."""

from dataclasses import dataclass  # Gera o inicializador da classe Timing.
from enum import Enum  # Define as opções de estado e ação.
from math import isfinite  # Valida se os tempos são números finitos.
from time import monotonic  # Mede intervalos sem depender da hora do sistema.

from . import config  # Fornece os tempos padrão do projeto.
from .gesture_recognition import Gesture  # Traz os nomes dos gestos reconhecidos.


class Action(Enum):
    NEXT = "Proximo slide"
    PREVIOUS = "Slide anterior"
    PAUSE = "Pausar comandos"
    RESUME = "Reativar comandos"


# Associa cada gesto a uma ação. O envio da tecla fica em presentation.py.
ACTIONS = {
    Gesture.THUMBS_UP: Action.NEXT,
    Gesture.V_SIGN: Action.PREVIOUS,
    Gesture.OPEN_PALM: Action.PAUSE,
    Gesture.FIST: Action.RESUME,
}


# Durante o arme existe uma contagem. Na pausa, só o punho pode reativar.
class State(Enum):
    DISARMED = "Desarmado"
    ARMING = "Armando"
    ACTIVE = "Ativo"
    PAUSED = "Pausado"


# Agrupa os tempos padrão, que também podem ser fornecidos pelos testes.
@dataclass(frozen=True)
class Timing:
    confirm: float = config.CONFIRM_SECONDS
    cooldown: float = config.COOLDOWN_SECONDS
    neutral: float = config.NEUTRAL_SECONDS
    max_frame_gap: float = config.MAX_FRAME_GAP_SECONDS
    arm_delay: float = config.ARM_DELAY_SECONDS

    def __post_init__(self) -> None:
        if not all(isfinite(value) and value > 0 for value in (
            self.confirm, self.cooldown, self.neutral, self.max_frame_gap, self.arm_delay
        )):
            raise ValueError("Os intervalos devem ser números finitos maiores que zero.")


class GestureController:
    def __init__(self, timing: Timing = Timing(), *, dry_run: bool = False) -> None:
        self.timing = timing
        # No modo real, o usuário precisa armar o controle antes de usar os gestos.
        self.state = State.ACTIVE if dry_run else State.DISARMED
        self.progress = 0.0
        self.needs_neutral = True
        self._arm_at = 0.0
        self._next_action_at = 0.0
        self._last_frame: float | None = None
        self._neutral_since: float | None = None
        self._candidate = Gesture.NEUTRAL
        self._candidate_since = 0.0

    def arm(self, now: float | None = None) -> None:
        now = monotonic() if now is None else now
        self.disarm()
        self.state = State.ARMING
        # Guarda o horário de ativação para que o vídeo continue durante a contagem.
        self._arm_at = now + self.timing.arm_delay

    def disarm(self) -> None:
        self.state = State.DISARMED
        self.needs_neutral = True
        self._last_frame = None
        self._neutral_since = None
        self._clear_candidate()

    def remaining_to_arm(self, now: float) -> float:
        return max(0.0, self._arm_at - now) if self.state is State.ARMING else 0.0

    def remaining_cooldown(self, now: float) -> float:
        return max(0.0, self._next_action_at - now)

    def _clear_candidate(self) -> None:
        self._candidate = Gesture.NEUTRAL
        self.progress = 0.0

    # A cada quadro, devolve uma ação confirmada ou None para indicar que deve esperar.
    def update(self, gesture: Gesture, now: float | None = None) -> Action | None:
        now = monotonic() if now is None else now
        # Uma interrupção longa na captura invalida a continuidade observada.
        if self._last_frame is not None and now - self._last_frame > self.timing.max_frame_gap:
            self._clear_candidate()
            self._neutral_since = None
        self._last_frame = now

        if self.state is State.ARMING and now >= self._arm_at:
            self.state = State.ACTIVE
        if self.state in (State.DISARMED, State.ARMING):
            return None

        # O neutro precisa durar o tempo configurado para liberar a próxima confirmação.
        if gesture is Gesture.NEUTRAL:
            self._clear_candidate()
            if self._neutral_since is None:
                self._neutral_since = now
            if now >= self._neutral_since + self.timing.neutral:
                self.needs_neutral = False
            return None
        self._neutral_since = None

        # O estado, a passagem pelo neutro e o intervalo entre ações limitam a confirmação.
        allowed = gesture is Gesture.FIST if self.state is State.PAUSED else gesture is not Gesture.FIST
        if self.needs_neutral or not allowed or now < self._next_action_at:
            self._clear_candidate()
            return None
        # Ao mudar de pose, começa uma nova contagem para o gesto atual.
        if gesture is not self._candidate:
            self._candidate = gesture
            self._candidate_since = now
            self.progress = 0.0
            return None
        self.progress = min(1.0, (now - self._candidate_since) / self.timing.confirm)
        if now < self._candidate_since + self.timing.confirm:
            return None

        # Só chega aqui depois de manter a pose pelo tempo de confirmação.
        action = ACTIONS[gesture]
        if action is Action.PAUSE:
            self.state = State.PAUSED
        elif action is Action.RESUME:
            self.state = State.ACTIVE
        # Exige uma nova passagem pelo neutro e inicia o intervalo após a ação.
        self.needs_neutral = True
        self._next_action_at = now + self.timing.cooldown
        self._clear_candidate()
        return action
