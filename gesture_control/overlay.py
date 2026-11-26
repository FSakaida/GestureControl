"""Painel de status na janela de captura."""

from math import ceil  # Arredonda para cima os segundos que faltam para armar.

import cv2  # Desenha o texto, as margens e a barra de progresso.
import numpy as np  # Indica o tipo da matriz de pixels da imagem.

# Fornece o estado, as ações e o progresso para o painel.
from .gesture_controller import ACTIONS, Action, GestureController, State
from .gesture_recognition import Gesture  # Fornece o tipo do gesto exibido na prévia.

# Fonte da prévia e cores no formato BGR usado pelo OpenCV.
FONT = cv2.FONT_HERSHEY_SIMPLEX
BACKGROUND = (28, 24, 20)
WHITE = (246, 244, 238)
MUTED = (201, 191, 179)
GREEN = (169, 233, 109)
AMBER = (102, 198, 255)


def label(
    frame: np.ndarray, text: str, x: int, y: int, *, size: float = 0.54,
    color: tuple[int, int, int] = WHITE, weight: int = 1,
) -> None:
    cv2.putText(frame, text, (x, y), FONT, size, color, weight, cv2.LINE_AA)


def draw_status(
    frame: np.ndarray,
    controller: GestureController,
    gesture: Gesture,
    *,
    hand_detected: bool,
    now: float,
    dry_run: bool,
    last_action: Action | None,
    keyboard_error: bool,
) -> np.ndarray:
    # Garante largura para o texto e cria margens acima e abaixo do vídeo.
    if frame.shape[1] < 480:
        frame = cv2.resize(frame, (480, round(frame.shape[0] * 480 / frame.shape[1])))
    frame = cv2.copyMakeBorder(frame, 109, 59, 0, 0, cv2.BORDER_CONSTANT, value=BACKGROUND)
    height, width = frame.shape[:2]
    left = 16
    label(frame, "GestureControl", left, 31, size=0.82, weight=2)
    mode = "SIMULACAO" if dry_run else "ENVIO REAL"
    mode_width, _ = cv2.getTextSize(mode, FONT, 0.54, 1)
    label(frame, mode, width - left - mode_width[0], 30, color=MUTED)

    # A parte superior mostra o estado, a presença da mão e o gesto detectado.
    color = GREEN if controller.state is State.ACTIVE else AMBER
    label(frame, controller.state.value.upper(), left, 56, color=color, weight=2)
    tracking = "Camera ativa  |  Mao: " + ("sim" if hand_detected else "nao")
    label(frame, tracking, left, 80, color=MUTED)
    action = ACTIONS.get(gesture)
    description = gesture.value if action is None else f"{gesture.value}  >  {action.value}"
    label(frame, description, left, 102)

    # A ordem das condições prioriza erros e orientações para o próximo comando.
    status = "Aguardando gesto"
    if keyboard_error:
        status = "Teclado indisponivel. Consulte o terminal."
    elif controller.state is State.ARMING:
        status = f"Foque a apresentacao em {ceil(controller.remaining_to_arm(now))} s"
    elif controller.state is State.DISARMED:
        status = "Pressione A para armar"
    elif controller.needs_neutral:
        status = "Desfaca o gesto ou retire a mao do quadro"
    elif controller.remaining_cooldown(now) > 0:
        status = "Intervalo entre comandos"
    elif controller.progress > 0:
        status = f"Confirmando gesto  {int(controller.progress * 100)}%"
    elif controller.state is State.PAUSED:
        status = "Use o punho fechado para reativar"
    elif last_action is not None:
        status = f"Ultima acao: {last_action.value}"
    label(frame, status, left, height - 39, color=color)
    # O progresso vai de 0 a 1 e determina quanto da barra fica preenchido.
    bar_left, bar_right, bar_y = left, width - left, height - 30
    cv2.line(frame, (bar_left, bar_y), (bar_right, bar_y), (77, 67, 57), 3)
    if controller.progress > 0:
        fill = round(bar_left + (bar_right - bar_left) * controller.progress)
        cv2.line(frame, (bar_left, bar_y), (fill, bar_y), GREEN, 3)
    shortcuts = "Q / Esc  sair" if dry_run else "A  armar/desarmar     Q / Esc  sair"
    label(frame, shortcuts, left, height - 9, size=0.48, color=MUTED)
    return frame
