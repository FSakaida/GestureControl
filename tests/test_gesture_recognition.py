from math import cos, radians, sin  # Calcula rotações para os pontos da mão simulada.
import unittest  # Organiza os testes e confere as classificações.

# Traz o classificador, o mapa dos dedos e os tipos usados nos testes.
from gesture_control.gesture_recognition import FINGERS, Gesture, HandLandmarks, recognize


def make_hand(
    extended: tuple[bool, bool, bool, bool],
    *,
    thumb: str,
    mirror: bool = False,
    rotation: float = 0.0,
    scale: float = 1.0,
) -> HandLandmarks:
    """Monta uma mão sintética em coordenadas proporcionais ao tamanho da palma."""
    points = [(0.0, 0.0, 0.0)] * 21
    for indices, x, straight in zip(FINGERS, (-0.4, 0.0, 0.35, 0.65), extended):
        chain = (
            ((x, -1.0, 0.0), (x, -1.55, 0.0), (x, -1.9, 0.0), (x, -2.16, 0.0))
            if straight else
            ((x, -1.0, 0.0), (x, -1.4, 0.0), (x, -1.4, 0.3), (x, -1.15, 0.3))
        )
        for index, point in zip(indices, chain):
            points[index] = point

    thumb_shapes = {
        "up": ((-0.8, -0.15, 0), (-0.84, -0.54, 0), (-0.87, -0.96, 0), (-0.9, -1.42, 0)),
        "side": ((-0.65, -0.35, 0), (-1, -0.42, 0), (-1.35, -0.47, 0), (-1.7, -0.52, 0)),
        "down": ((-0.9, -1.2, 0), (-0.91, -0.9, 0), (-0.92, -0.52, 0), (-0.94, -0.2, 0)),
        "folded": ((-0.65, -0.3, 0), (-0.75, -0.57, 0), (-0.6, -0.83, 0.2), (-0.39, -1.0, 0.2)),
    }
    points[1:5] = thumb_shapes[thumb]
    angle = radians(rotation)
    world, image = [], []
    for x, y, z in points:
        rotated_x = (x * cos(angle) - y * sin(angle)) * (-1 if mirror else 1)
        rotated_y = x * sin(angle) + y * cos(angle)
        world.append((rotated_x * scale, rotated_y * scale, z * scale))
        image.append((0.52 + 0.1 * rotated_x * scale, 0.64 + 0.1 * rotated_y * scale))
    return HandLandmarks(tuple(world), tuple(image))


class RecognitionTests(unittest.TestCase):
    def test_all_four_poses(self):
        cases = (
            ((False,) * 4, "up", Gesture.THUMBS_UP),
            ((True, True, False, False), "folded", Gesture.V_SIGN),
            ((True,) * 4, "side", Gesture.OPEN_PALM),
            ((False,) * 4, "folded", Gesture.FIST),
        )
        for fingers, thumb, expected in cases:
            for mirror, rotation, scale in ((False, 0, 1), (True, 20, 0.65), (False, -22, 1.4)):
                with self.subTest(expected=expected, mirror=mirror, rotation=rotation, scale=scale):
                    self.assertEqual(
                        recognize(make_hand(fingers, thumb=thumb, mirror=mirror, rotation=rotation, scale=scale)),
                        expected,
                    )

    def test_sideways_and_downward_thumbs_do_not_advance(self):
        for thumb in ("side", "down"):
            with self.subTest(thumb=thumb):
                self.assertEqual(recognize(make_hand((False,) * 4, thumb=thumb)), Gesture.NEUTRAL)

    def test_other_poses_are_neutral(self):
        self.assertEqual(recognize(make_hand((True, False, False, False), thumb="folded")), Gesture.NEUTRAL)
        self.assertEqual(recognize(make_hand((True, True, False, False), thumb="side")), Gesture.NEUTRAL)

    def test_absent_incomplete_and_nonfinite_hands_are_neutral(self):
        hand = make_hand((True,) * 4, thumb="side")
        invalid = ((float("nan"), 0.0, 0.0), *hand.world[1:])
        for case in (None, HandLandmarks(hand.world[:-1], hand.image), HandLandmarks(invalid, hand.image)):
            with self.subTest(hand=case):
                self.assertEqual(recognize(case), Gesture.NEUTRAL)

    def test_degenerate_finger_is_uncertain(self):
        hand = make_hand((True,) * 4, thumb="side")
        world = (*hand.world[:7], hand.world[6], *hand.world[8:])
        self.assertEqual(recognize(HandLandmarks(world, hand.image)), Gesture.NEUTRAL)
