"""Captura e liberação da webcam via OpenCV."""

# Iterator descreve o objeto entregue pelo yield. contextmanager permite usar with.
from collections.abc import Iterator
from contextlib import contextmanager

import cv2  # O OpenCV abre a webcam e manipula os quadros.
import numpy as np  # np.ndarray é o tipo da imagem recebida do OpenCV.

from . import config  # Carrega as configurações do mesmo pacote.


# Abre a câmera ao entrar no with e a libera ao sair.
@contextmanager
def open_camera(index: int) -> Iterator[cv2.VideoCapture]:
    # O índice seleciona a câmera. O padrão do programa é 0.
    capture = cv2.VideoCapture(index)
    try:
        if not capture.isOpened():
            raise RuntimeError(
                f"Não foi possível abrir a câmera {index}. "
                "Verifique as permissões de Câmera ou tente outro índice com --camera."
            )
        # Solicita a resolução. O tamanho efetivo depende da câmera.
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        # Entrega a câmera aberta enquanto o bloco with estiver em execução.
        yield capture
    finally:
        capture.release()


def read_frame(capture: cv2.VideoCapture, *, mirror: bool) -> np.ndarray:
    # A leitura devolve um indicador de sucesso e a imagem capturada.
    ok, frame = capture.read()
    if not ok or frame is None or frame.size == 0:
        raise RuntimeError(
            "A câmera parou de fornecer imagens. Verifique a conexão e reinicie o programa."
        )
    # O valor 1 pede ao OpenCV que espelhe a imagem na horizontal.
    return cv2.flip(frame, 1) if mirror else frame
