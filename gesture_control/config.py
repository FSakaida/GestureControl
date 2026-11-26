"""Configurações de captura, reconhecimento e controle."""

# Path permite montar caminhos de arquivos com o operador /.
from pathlib import Path

# Título da prévia e resolução solicitada à webcam em pixels.
WINDOW_NAME = "GestureControl"
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# parents[1] aponta para a raiz do projeto, onde fica a pasta assets/.
MODEL_PATH = Path(__file__).resolve().parents[1] / "assets" / "hand_landmarker.task"

# Confiança mínima do MediaPipe para detectar a mão e acompanhar seus pontos.
HAND_CONFIDENCE = 0.60

# O alcance é proporcional à palma. Para um dedo estendido, o código
# também exige que o dedo esteja quase reto.
FINGER_EXTENDED_REACH = 0.35
FINGER_FOLDED_REACH = 0.22
FINGER_MIN_STRAIGHTNESS = 0.88

# Critérios do polegar: ângulo em graus, distâncias relativas à palma e direção na imagem.
THUMB_STRAIGHT_ANGLE = 145.0
THUMB_OPEN_DISTANCE = 0.69
THUMB_FOLDED_DISTANCE = 0.64
THUMB_FLEXED_MAX_DISTANCE = 0.78
THUMB_MIN_UPWARD_FRACTION = 0.65

# Tempos em segundos usados pelo controlador.
CONFIRM_SECONDS = 0.70  # Quanto tempo manter a pose para confirmar o gesto.
COOLDOWN_SECONDS = 0.90  # Espera mínima antes de iniciar outra confirmação.
NEUTRAL_SECONDS = 0.25  # Tempo sem um gesto reconhecido para liberar outro comando.
MAX_FRAME_GAP_SECONDS = 0.35  # Uma pausa maior entre quadros cancela a confirmação atual.
ARM_DELAY_SECONDS = 3.0  # Tempo para voltar à janela dos slides após pressionar A.

# O OpenCV lê códigos numéricos. ord() converte a letra, e 27 representa Esc.
ARM_KEY = ord("a")
QUIT_KEYS = (ord("q"), 27)

# Nomes das setas que o PyAutoGUI envia à janela em foco.
NEXT_KEY = "right"
PREVIOUS_KEY = "left"
