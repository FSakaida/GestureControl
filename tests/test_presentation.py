import unittest  # Organiza os testes e verifica os resultados esperados.
# Cria substitutos para testar sem pressionar teclas reais.
from unittest.mock import Mock, patch

# Fornece as ações enviadas ao executor durante os testes.
from gesture_control.gesture_controller import Action
# Traz o executor de teclas que os testes verificam.
from gesture_control.presentation import Presentation


class PresentationTests(unittest.TestCase):
    def test_dry_run_logs_actions_without_loading_or_using_keyboard(self):
        press = Mock()
        with patch("gesture_control.presentation.load_keyboard") as load, self.assertLogs(level="INFO") as logs:
            for executor in (Presentation(dry_run=True), Presentation(dry_run=True, press=press)):
                executor.prepare()
                for action in Action:
                    executor.execute(action)
        load.assert_not_called()
        press.assert_not_called()
        self.assertEqual(len(logs.records), len(Action) * 2)

    def test_real_mode_sends_only_the_two_expected_arrows(self):
        sent_keys = []
        executor = Presentation(dry_run=False, press=sent_keys.append)
        for action in Action:
            executor.execute(action)
        self.assertEqual(sent_keys, ["right", "left"])

    def test_backend_failure_is_reported(self):
        press = Mock(side_effect=OSError("Acessibilidade"))
        executor = Presentation(dry_run=False, press=press)
        with self.assertRaisesRegex(RuntimeError, "Falha ao enviar a seta right"):
            executor.execute(Action.NEXT)

    def test_real_mode_requires_preparation(self):
        executor = Presentation(dry_run=False)
        with self.assertRaisesRegex(RuntimeError, "ainda não foi preparado"):
            executor.execute(Action.NEXT)
