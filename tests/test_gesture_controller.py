import unittest  # Organiza os testes e verifica os resultados esperados.

# Traz o controlador e os tipos usados para conferir ações, estados e tempos.
from gesture_control.gesture_controller import Action, GestureController, State, Timing
# Fornece os gestos simulados que entram no controlador.
from gesture_control.gesture_recognition import Gesture


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.timing = Timing(confirm=0.5, cooldown=0.75, neutral=0.25, max_frame_gap=0.5, arm_delay=1.0)
        self.controller = GestureController(self.timing, dry_run=True)

    def release(self, start):
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, start))
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, start + 0.25))
        self.assertFalse(self.controller.needs_neutral)

    def hold(self, gesture, start, expected):
        self.assertIsNone(self.controller.update(gesture, start))
        self.assertIsNone(self.controller.update(gesture, start + 0.25))
        self.assertEqual(self.controller.update(gesture, start + 0.5), expected)

    def test_confirmation_progress_and_hold_only_one_action(self):
        self.release(0.0)
        self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, 0.5))
        self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, 0.75))
        self.assertEqual(self.controller.progress, 0.5)
        self.assertIs(self.controller.update(Gesture.THUMBS_UP, 1.0), Action.NEXT)
        for frame in range(5, 21):
            self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, frame * 0.25))
        self.assertTrue(self.controller.needs_neutral)
        self.release(5.25)
        self.hold(Gesture.THUMBS_UP, 5.75, Action.NEXT)

    def test_neutral_must_be_continuous(self):
        self.release(0.0)
        self.hold(Gesture.V_SIGN, 0.5, Action.PREVIOUS)
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.25))
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 1.375))
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.5))
        self.hold(Gesture.V_SIGN, 1.625, None)
        self.assertTrue(self.controller.needs_neutral)
        self.release(2.25)
        self.hold(Gesture.V_SIGN, 2.75, Action.PREVIOUS)

    def test_direct_switch_cannot_trigger_again_after_confirmation(self):
        self.release(0.0)
        self.hold(Gesture.THUMBS_UP, 0.5, Action.NEXT)
        self.hold(Gesture.V_SIGN, 1.75, None)
        self.assertTrue(self.controller.needs_neutral)

    def test_cooldown_and_confirmation_are_independent(self):
        self.release(0.0)
        self.hold(Gesture.THUMBS_UP, 0.5, Action.NEXT)
        self.release(1.125)
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 1.5))
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 1.625))
        self.assertEqual(self.controller.progress, 0.0)
        self.hold(Gesture.V_SIGN, 1.75, Action.PREVIOUS)

    def test_uncertainty_or_change_resets_confirmation(self):
        self.release(0.0)
        self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, 0.5))
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 0.75))
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 1.0))
        self.assertEqual(self.controller.progress, 0.5)
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.125))
        self.hold(Gesture.V_SIGN, 1.25, Action.PREVIOUS)

    def test_time_gap_resets_confirmation(self):
        self.release(0.0)
        self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, 0.5))
        self.assertIsNone(self.controller.update(Gesture.THUMBS_UP, 0.75))
        self.hold(Gesture.THUMBS_UP, 1.5, Action.NEXT)

    def test_time_gap_resets_neutral_observation(self):
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 0.0))
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.0))
        self.assertTrue(self.controller.needs_neutral)
        self.release(1.0)

    def test_pause_blocks_both_directions_and_fist_resumes(self):
        self.release(0.0)
        self.hold(Gesture.FIST, 0.5, None)
        self.hold(Gesture.OPEN_PALM, 1.25, Action.PAUSE)
        self.assertIs(self.controller.state, State.PAUSED)
        self.release(2.0)
        self.hold(Gesture.THUMBS_UP, 2.5, None)
        self.hold(Gesture.V_SIGN, 3.25, None)
        self.hold(Gesture.FIST, 4.0, Action.RESUME)
        self.assertIs(self.controller.state, State.ACTIVE)
        self.release(4.75)
        self.hold(Gesture.THUMBS_UP, 5.25, Action.NEXT)

    def test_real_mode_starts_disarmed_and_requires_fresh_neutral_after_arming(self):
        self.controller = GestureController(self.timing)
        self.assertIs(self.controller.state, State.DISARMED)
        self.hold(Gesture.THUMBS_UP, 0.0, None)
        self.controller.arm(1.0)
        self.assertIs(self.controller.state, State.ARMING)
        self.assertEqual(self.controller.remaining_to_arm(1.5), 0.5)
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.5))
        self.assertIsNone(self.controller.update(Gesture.NEUTRAL, 1.75))
        self.hold(Gesture.THUMBS_UP, 2.0, None)
        self.assertIs(self.controller.state, State.ACTIVE)
        self.release(2.75)
        self.hold(Gesture.THUMBS_UP, 3.25, Action.NEXT)

    def test_disarm_clears_partial_confirmation_and_cancels_arming(self):
        self.release(0.0)
        self.assertIsNone(self.controller.update(Gesture.V_SIGN, 0.5))
        self.controller.disarm()
        self.assertIs(self.controller.state, State.DISARMED)
        self.assertEqual(self.controller.progress, 0.0)
        self.controller.arm(0.75)
        self.controller.disarm()
        self.hold(Gesture.V_SIGN, 2.0, None)
        self.assertIs(self.controller.state, State.DISARMED)

    def test_invalid_timing(self):
        for value in (0, -1, float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Timing(confirm=value)
