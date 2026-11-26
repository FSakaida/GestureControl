"""Classificação geométrica de uma mão, independente da captura e do teclado."""

from dataclasses import dataclass  # Agrupa as coordenadas da mão em HandLandmarks.
from enum import Enum  # Define as opções de gesto e posição dos dedos.
# Calcula ângulos e distâncias e valida as coordenadas.
from math import acos, degrees, dist, hypot, isfinite

from . import config  # Fornece os limites usados para classificar a pose.

type Point3D = tuple[float, float, float]
type Point2D = tuple[float, float]

# Índices do MediaPipe para indicador, médio, anelar e mínimo, da base à ponta.
FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))


# Cada membro do Enum identifica um gesto que o programa pode reconhecer.
class Gesture(Enum):
    NEUTRAL = "Neutro"
    THUMBS_UP = "Polegar para cima"
    V_SIGN = "Dois dedos (V)"
    OPEN_PALM = "Mao aberta"
    FIST = "Punho fechado"


# Pontos 3D para medir a pose e pontos 2D para desenhar e verificar a direção.
@dataclass(frozen=True)
class HandLandmarks:
    world: tuple[Point3D, ...]
    image: tuple[Point2D, ...]


class Finger(Enum):
    STRAIGHT = 1
    BENT = 2
    UNCERTAIN = 3


def joint_angle(start: Point3D, joint: Point3D, end: Point3D) -> float | None:
    """Retorna o ângulo na articulação em graus, ou None se faltar uma direção."""
    # Os dois vetores saem da articulação em direção aos pontos vizinhos.
    first = tuple(a - b for a, b in zip(start, joint))
    second = tuple(c - b for c, b in zip(end, joint))
    length = hypot(*first) * hypot(*second)
    if length == 0:
        return None
    cosine = sum(a * b for a, b in zip(first, second)) / length
    return degrees(acos(max(-1.0, min(1.0, cosine))))


def finger_state(
    points: tuple[Point3D, ...], indices: tuple[int, ...], palm_size: float
) -> Finger:
    base, pip, dip, tip = (points[i] for i in indices)
    segments = (dist(base, pip), dist(pip, dip), dist(dip, tip))
    if min(segments) == 0:
        return Finger.UNCERTAIN
    wrist = points[0]
    # Divide o alcance pela medida da palma para usar a mesma regra em mãos de tamanhos diferentes.
    # A reta da base à ponta fica perto da soma dos segmentos quando o dedo está estendido.
    reach = (dist(wrist, tip) - dist(wrist, pip)) / palm_size
    straightness = dist(base, tip) / sum(segments)
    if reach >= config.FINGER_EXTENDED_REACH and straightness >= config.FINGER_MIN_STRAIGHTNESS:
        return Finger.STRAIGHT
    if reach <= config.FINGER_FOLDED_REACH:
        return Finger.BENT
    return Finger.UNCERTAIN


def thumb_state(points: tuple[Point3D, ...], palm_size: float) -> Finger:
    # O polegar usa os pontos 1 a 4. Dois ângulos ajudam a identificar se está estendido.
    base_angle = joint_angle(points[1], points[2], points[3])
    tip_angle = joint_angle(points[2], points[3], points[4])
    if base_angle is None or tip_angle is None:
        return Finger.UNCERTAIN
    # No punho, o polegar costuma repousar junto à base do indicador ou do dedo médio.
    middle_separation = dist(points[4], points[9]) / palm_size
    index_separation = dist(points[4], points[5]) / palm_size
    straight = min(base_angle, tip_angle) >= config.THUMB_STRAIGHT_ANGLE
    if straight and middle_separation >= config.THUMB_OPEN_DISTANCE:
        return Finger.STRAIGHT
    if min(index_separation, middle_separation) <= config.THUMB_FOLDED_DISTANCE:
        return Finger.BENT
    if not straight and middle_separation <= config.THUMB_FLEXED_MAX_DISTANCE:
        return Finger.BENT
    return Finger.UNCERTAIN


def is_thumb_up(points: tuple[Point2D, ...], aspect_ratio: float) -> bool:
    base_x, base_y = points[2]
    tip_x, tip_y = points[4]
    # Corrige a proporção da imagem e mede quanto a direção aponta para cima.
    dx = (tip_x - base_x) * aspect_ratio
    dy = base_y - tip_y
    length = hypot(dx, dy)
    return length > 0 and dy / length >= config.THUMB_MIN_UPWARD_FRACTION


def recognize(hand: HandLandmarks | None, aspect_ratio: float = 4 / 3) -> Gesture:
    # Sem uma mão com pontos válidos, a pose fica neutra e nenhuma ação é pedida.
    if hand is None or len(hand.world) != 21 or len(hand.image) != 21:
        return Gesture.NEUTRAL
    if not all(isfinite(value) for point in (*hand.world, *hand.image) for value in point):
        return Gesture.NEUTRAL
    points = hand.world
    palm_size = dist(points[0], points[9])
    if palm_size == 0:
        return Gesture.NEUTRAL

    fingers = tuple(finger_state(points, indices, palm_size) for indices in FINGERS)
    thumb = thumb_state(points, palm_size)
    straight, bent = Finger.STRAIGHT, Finger.BENT
    # Combina as posições dos dedos. O V exige indicador e médio estendidos e os demais recolhidos.
    if fingers == (straight, straight, bent, bent) and thumb is bent:
        return Gesture.V_SIGN
    if fingers == (straight,) * 4 and thumb is straight:
        return Gesture.OPEN_PALM
    if fingers == (bent,) * 4:
        if thumb is bent:
            return Gesture.FIST
        if thumb is straight and is_thumb_up(hand.image, aspect_ratio):
            return Gesture.THUMBS_UP
    return Gesture.NEUTRAL
