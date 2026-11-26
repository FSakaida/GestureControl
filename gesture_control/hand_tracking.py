"""Adaptação da API MediaPipe Tasks para a geometria e o desenho da mão."""

from pathlib import Path  # Representa o caminho do modelo e verifica se ele existe.

import cv2  # Converte as cores do quadro e desenha os pontos da mão.
import mediapipe as mp  # Localiza os pontos da mão com o modelo Hand Landmarker.
import numpy as np  # Indica o tipo da matriz de pixels do quadro.

from .config import HAND_CONFIDENCE  # Define a confiança mínima usada pelo MediaPipe.
# Reúne os pontos em 2D e 3D para a próxima etapa.
from .gesture_recognition import HandLandmarks

# O MediaPipe fornece os pares de pontos que formam o desenho da mão.
CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS


class HandTracker:
    def __init__(self, model_path: Path) -> None:
        if not model_path.is_file():
            raise RuntimeError(
                f"Modelo ausente em {model_path}. Baixe o Hand Landmarker conforme o README "
                "ou informe o caminho com --model."
            )
        # O modelo roda localmente e acompanha uma mão ao longo dos quadros do vídeo.
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=HAND_CONFIDENCE,
            min_hand_presence_confidence=HAND_CONFIDENCE,
            min_tracking_confidence=HAND_CONFIDENCE,
        )
        try:
            self._landmarker = vision.HandLandmarker.create_from_options(options)
        except (OSError, RuntimeError, ValueError) as error:
            raise RuntimeError(f"Não foi possível carregar o modelo {model_path}: {error}") from error
        self._last_timestamp_ms = -1

    def detect(self, frame: np.ndarray, timestamp: float) -> HandLandmarks | None:
        # O OpenCV entrega o quadro em BGR. O MediaPipe recebe a imagem em RGB.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        # A API pede milissegundos estritamente crescentes, inclusive entre frames rápidos.
        timestamp_ms = max(int(timestamp * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.hand_landmarks or not result.hand_world_landmarks:
            return None
        # Separa as coordenadas 3D das posições normalizadas para o desenho.
        return HandLandmarks(
            world=tuple((p.x, p.y, p.z) for p in result.hand_world_landmarks[0]),
            image=tuple((p.x, p.y) for p in result.hand_landmarks[0]),
        )

    def close(self) -> None:
        self._landmarker.close()


def draw_landmarks(frame: np.ndarray, hand: HandLandmarks) -> None:
    height, width = frame.shape[:2]
    # Multiplica as posições normalizadas pelas dimensões da imagem para obter pixels.
    pixels = [(round(x * width), round(y * height)) for x, y in hand.image]
    for connection in CONNECTIONS:
        cv2.line(
            frame, pixels[connection.start], pixels[connection.end],
            (60, 210, 155), 2, cv2.LINE_AA,
        )
    for point in pixels:
        cv2.circle(frame, point, 4, (240, 250, 250), -1, cv2.LINE_AA)
