"""Ponto de entrada do GestureControl."""

import argparse  # Lê as opções do terminal.
from contextlib import ExitStack  # Fecha os recursos quando o programa sai.
import logging  # Mostra mensagens e erros no terminal.
from pathlib import Path  # Trabalha com o caminho do arquivo do modelo.
from time import monotonic  # Mede o tempo entre dois momentos.

from gesture_control import config  # Traz os valores padrão do projeto.
# Traz as regras que dizem quando um gesto pode virar uma ação.
from gesture_control.gesture_controller import GestureController, State, Timing
from gesture_control.gesture_recognition import recognize  # Identifica o gesto.
from gesture_control.presentation import Presentation  # Cuida do envio das teclas.


# Lê as opções que a pessoa digitou depois de python3 main.py.
def parse_args() -> tuple[argparse.Namespace, Timing]:
    parser = argparse.ArgumentParser(description="Controle apresentações com gestos da mão.")
    # Escolhe a câmera, o espelhamento e o arquivo do modelo.
    parser.add_argument("--camera", type=int, default=0, help="Índice da câmera (padrão: 0).")
    parser.add_argument("--no-mirror", action="store_true", help="Desativa o espelhamento da imagem.")
    parser.add_argument("--model", type=Path, default=config.MODEL_PATH, help="Caminho do modelo .task.")
    # Escolhe um modo de teste por vez. Sem essas opções, usa o modo real.
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Simula comandos sem enviar teclas.")
    mode.add_argument("--camera-test", action="store_true", help="Abre apenas a prévia da câmera.")
    # Define quanto tempo segurar o gesto, esperar entre ações e ficar no neutro.
    parser.add_argument("--confirm", type=float, default=config.CONFIRM_SECONDS, help="Confirmação em segundos.")
    parser.add_argument("--cooldown", type=float, default=config.COOLDOWN_SECONDS, help="Intervalo entre ações em segundos.")
    parser.add_argument("--neutral", type=float, default=config.NEUTRAL_SECONDS, help="Tempo neutro em segundos.")
    args = parser.parse_args()
    # Confere se o número da câmera e os tempos informados são válidos.
    if args.camera < 0:
        parser.error("--camera deve ser um inteiro não negativo.")
    try:
        timing = Timing(confirm=args.confirm, cooldown=args.cooldown, neutral=args.neutral)
    except ValueError as error:
        parser.error(str(error))
    return args, timing


def run(args: argparse.Namespace, timing: Timing) -> None:
    # O programa carrega as ferramentas de vídeo aqui. Assim, --help funciona sem abrir a câmera.
    import cv2  # OpenCV: mostra a imagem e lê as teclas da janela.

    # Uma parte cuida da webcam e outra escreve as informações na imagem.
    from gesture_control.camera import open_camera, read_frame
    from gesture_control.overlay import draw_status, label

    # O controlador decide se o gesto pode virar ação. Presentation envia a tecla ou simula.
    controller = GestureController(timing, dry_run=args.dry_run)
    presentation = Presentation(dry_run=args.dry_run)
    last_action = None  # Última ação mostrada na prévia.
    keyboard_error = False  # Indica se houve erro com o teclado.
    # Garante que a câmera, a janela e o modelo sejam fechados ao sair, inclusive em caso de erro.
    with ExitStack() as resources:
        tracker = None
        # Carrega o modelo que encontra a mão. O teste da câmera pode rodar sem ele.
        if not args.camera_test:
            from gesture_control.hand_tracking import HandTracker, draw_landmarks

            tracker = HandTracker(args.model)
            resources.callback(tracker.close)
        # Abre a webcam escolhida e cria a janela que vai mostrar a imagem.
        camera = resources.enter_context(open_camera(args.camera))
        cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_AUTOSIZE)
        resources.callback(cv2.destroyAllWindows)

        # Repete o processo para cada imagem da webcam.
        while True:
            # Lê uma imagem e marca a hora da captura para medir a duração do gesto.
            frame = read_frame(camera, mirror=not args.no_mirror)
            captured_at = monotonic()
            # No teste da câmera, só mostra a imagem. Nos outros modos, tenta localizar a mão.
            if tracker is None:
                label(frame, "Teste de camera  |  Q / Esc  sair", 16, 30, weight=2)
            else:
                hand = tracker.detect(frame, captured_at)
                # Usa a proporção da imagem para verificar a direção do polegar.
                height, width = frame.shape[:2]
                gesture = recognize(hand, width / height)
                # Desenha os pontos da mão e depois acrescenta o painel da prévia.
                if hand is not None:
                    draw_landmarks(frame, hand)
                frame = draw_status(
                    frame, controller, gesture, hand_detected=hand is not None, now=monotonic(),
                    dry_run=args.dry_run, last_action=last_action, keyboard_error=keyboard_error,
                )

            # Mostra a imagem na janela e dá ao OpenCV tempo para ler os atalhos.
            cv2.imshow(config.WINDOW_NAME, frame)
            key = cv2.waitKey(1) & 0xFF
            # Encerra quando a pessoa aperta Q ou Esc, ou fecha a janela.
            if key in config.QUIT_KEYS:
                break
            try:
                visible = cv2.getWindowProperty(config.WINDOW_NAME, cv2.WND_PROP_VISIBLE)
            # No macOS, consultar uma janela já fechada pode gerar um erro.
            except cv2.error:
                break
            if visible < 1:
                break
            if tracker is None:
                continue

            # A inicia a contagem para armar. Se o controle já estiver armando ou armado, A desarma.
            if key == config.ARM_KEY and not args.dry_run:
                keyboard_error = False
                last_action = None
                if controller.state is State.DISARMED:
                    try:
                        # Prepara o envio das teclas antes de iniciar a contagem.
                        presentation.prepare()
                        controller.arm()
                    except RuntimeError as error:
                        keyboard_error = True
                        logging.error("%s", error)
                else:
                    controller.disarm()
                continue

            # Envia a ação ao executor quando o gesto passa pelas regras de confirmação.
            action = controller.update(gesture, captured_at)
            if action is not None:
                try:
                    presentation.execute(action)
                    last_action = action
                except RuntimeError as error:
                    # Se a tecla falhar, desarma e mostra o erro.
                    controller.disarm()
                    keyboard_error = True
                    logging.error("%s", error)


# Inicia o programa, configura as mensagens do terminal e trata os erros de execução.
def main() -> int:
    args, timing = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    try:
        run(args, timing)
    except KeyboardInterrupt:
        logging.info("GestureControl encerrado.")
    except ImportError as error:
        logging.error("Dependência indisponível. Instale o requirements.txt no ambiente virtual. %s", error)
        return 1
    except (OSError, RuntimeError, ValueError) as error:
        logging.error("%s", error)
        return 1
    return 0


# Esta parte roda quando você executa python3 main.py.
if __name__ == "__main__":
    raise SystemExit(main())
