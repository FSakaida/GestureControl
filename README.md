# GestureControl

Passe os slides com a mão, usando a webcam do computador. O GestureControl é um projeto em Python desenvolvido para a disciplina de Algoritmos e Programação. Ele reconhece quatro gestos e pode enviar as setas para a apresentação em foco, como no Canva, Keynote ou PowerPoint.

| Gesto | Ação |
| --- | --- |
| 👍 Polegar para cima | Avançar um slide |
| ✌️ Dois dedos em V | Voltar um slide |
| ✋ Mão aberta | Pausar os comandos |
| ✊ Punho fechado | Reativar os comandos |

Mantenha cada gesto por cerca de **0,7 s**. Um gesto mantido dispara só uma vez. Para liberar a próxima ação, tire a mão do quadro por um instante e faça o próximo gesto.

## Instalação

Baixe ou clone o repositório e abra um terminal na pasta que contém o `main.py`.

### macOS

O projeto foi testado com **Apple Silicon** e **Python 3.13** nativo (`arm64`).

```zsh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p assets
curl -fL https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task -o assets/hand_landmarker.task
```

Ao abrir outro terminal, ative a `.venv` novamente com `source .venv/bin/activate`.

Se o macOS pedir acesso à câmera, autorize o app que executa o Python, como Terminal ou VS Code. Para enviar teclas, confira também **Ajustes do Sistema → Privacidade e Segurança → Controle do Dispositivo e Acesso a Dados** ou **Acessibilidade**, conforme a versão do macOS. Se houver permissões separadas, habilite **Eventos**.

### Windows

Este passo a passo é para **Windows 11 (x64)** com **Python 3.13 de 64 bits (x86-64)**. As dependências têm suporte a essa arquitetura, e o funcionamento da webcam e do envio de teclas ainda precisa ser validado em um PC com Windows. [Como instalar o Python no Windows](https://docs.python.org/3.13/using/windows.html)

Abra o **PowerShell** na pasta do projeto e execute:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force -Path assets | Out-Null
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile ".\assets\hand_landmarker.task"
```

Os comandos usam o Python da `.venv` diretamente. Se a câmera não abrir, confira **Configurações → Privacidade e segurança → Câmera**. Ative o **Acesso à câmera** e permita que aplicativos da área de trabalho acessem a câmera. [Guia da Microsoft](https://support.microsoft.com/pt-br/windows/privacy/manage-app-permissions-for-a-camera-in-windows)

## Como usar

Rode um comando por vez. Comece pelo teste da webcam, depois experimente a simulação e, por último, o modo real.

**macOS**, com a `.venv` ativa:

```zsh
python main.py --camera-test  # Abre a prévia da webcam
python main.py --dry-run      # Mostra as ações no terminal
python main.py                # Executa o modo real
```

**Windows**, no PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py --camera-test
.\.venv\Scripts\python.exe main.py --dry-run
.\.venv\Scripts\python.exe main.py
```

No modo real, abra os slides em modo de apresentação. Na prévia da webcam, pressione **A** para armar o controle. Você tem **3 segundos** para voltar à janela dos slides. Comece com a mão fora do quadro por um instante. As setas são enviadas à janela que estiver em foco.

Para desarmar, pressione **A** novamente na prévia. Para sair, use **Q** ou **Esc** na prévia, ou **Ctrl+C** no terminal.

## Como funciona

O OpenCV lê a webcam e exibe a prévia. O MediaPipe localiza 21 pontos de uma mão. A lógica em Python usa a posição desses pontos para classificar o gesto, confirma que a pose foi mantida e passa a ação ao PyAutoGUI, que envia a seta. A análise roda no computador e as imagens da webcam não são gravadas pelo programa.

Os módulos ficam em [`gesture_control/`](gesture_control/). Os [testes automatizados](tests/) verificam as regras de reconhecimento, a confirmação e o envio simulado de teclas. Para rodá-los, use:

```zsh
python -m unittest discover -s tests -v
```

No Windows, rode os testes no PowerShell:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Referências

- [OpenCV](https://opencv.org/about/)
- [MediaPipe Hand Landmarker para Python](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker?tab=Python)
- [PyAutoGUI — funções de teclado](https://pyautogui.readthedocs.io/en/latest/keyboard.html)
