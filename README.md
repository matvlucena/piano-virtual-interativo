# Piano Virtual Interativo em Python

Aplicativo desktop em Python + Pygame que simula um **piano tradicional completo de 88 teclas** (`A0` a `C8`), sintetiza as notas em tempo real com **NumPy** (sem arquivos de áudio externos) e reproduz partituras (**MusicXML**, **MIDI** e **PDF** via OMR) destacando automaticamente as teclas correspondentes na tela.

## Recursos

- **Piano tradicional de 88 teclas (`A0`–`C8`)**: 52 teclas brancas e 36 teclas pretas, com marcador de Dó Central (`C4`), tocáveis pelo **mouse** (clique ou arrasto/glissando) e pelo **teclado do computador** (com deslocamento de oitava pelas setas `←` / `→` ou pelos botões `Oit -` / `Oit +`).
- **Síntese de som em tempo real**: síntese aditiva (fundamental + harmônicos + envelope suave) usando `NumPy` e `pygame.mixer`.
- **Leitura de partituras**:
  - **MusicXML** (`.musicxml`, `.xml`, `.mxl`) e **MIDI** (`.mid`, `.midi`) via `music21`.
  - **PDF** (`.pdf`) via validação com `PyMuPDF` (`fitz`) e conversão OMR opcional com **Audiveris** via linha de comando.
- **Reprodutor interativo**: controles de **Play / Pausar**, **Parar**, **Velocidade (`0.25x` a `2.00x`)** e barra de progresso clicável.
- **Partituras de exemplo inclusas** (obras de domínio público disponíveis no IMSLP):
  - `exemplos/ode_a_alegria.musicxml` — *Ode à Alegria* (Ludwig van Beethoven)
  - `exemplos/brilha_brilha_mozart.musicxml` — *Ah! vous dirai-je, Maman*, K. 265 (W. A. Mozart)

## Arquitetura do Projeto

```text
piano-virtual-interativo/
├── .vscode/
│   ├── launch.json             # Execução/depuração rápida com F5 no VS Code
│   └── settings.json           # Configurações recomendadas para Python
├── exemplos/
│   ├── ode_a_alegria.musicxml
│   └── brilha_brilha_mozart.musicxml
├── src/
│   ├── nota_evento.py          # Classe NotaEvento (dataclass) e normalização de notas
│   ├── gerador_som.py          # Classe GeradorSom (NumPy + pygame.mixer)
│   ├── tecla.py                # Classe Tecla (Rect, desenho e estados)
│   ├── teclado.py              # Classe Teclado (88 teclas A0–C8, mouse e teclado PC)
│   ├── leitor_partitura.py     # Classe LeitorPartitura (music21, PyMuPDF, Audiveris)
│   ├── reprodutor.py           # Classe Reprodutor (controle temporal e velocidade)
│   ├── interface.py            # Classe Interface (botões, seleção de arquivo e progresso)
│   └── app.py                  # Classe App (laço principal integrando tudo)
├── main.py                     # Ponto de entrada (`python main.py`)
├── requirements.txt
└── README.md
```

Fluxo de dados:
`Partitura → LeitorPartitura → NotaEvento → Reprodutor → GeradorSom (áudio) + Teclado (visual)`

## Como executar no VS Code

1. **Abra a pasta do projeto** no VS Code (`Arquivo → Abrir Pasta...`).
2. **Crie e ative um ambiente virtual** no terminal integrado (`Ctrl + '`):

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **Linux / macOS:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Instale as dependências**:
   ```bash
   pip install -r requirements.txt
   ```
   > **Dica para Python 3.13 / 3.14:** caso `pip install pygame` apresente erro de compilação por falta de wheel pré-compilado, instale o `pygame-ce` (100% compatível com o mesmo `import pygame`):
   > ```bash
   > pip install pygame-ce numpy music21 PyMuPDF
   > ```

4. **Selecione o interpretador `.venv`** no VS Code (`Ctrl + Shift + P` → `Python: Select Interpreter`).
5. **Execute o aplicativo**:
   - Pressione **`F5`** no VS Code (usa `.vscode/launch.json`), ou
   - Execute no terminal:
     ```bash
     python main.py
     ```

## Controles e Mapeamento do Teclado

### Atalhos gerais
- **Mouse**: clique ou arraste sobre qualquer uma das 88 teclas (`A0` a `C8`).
- **`←` / `→`** (ou botões `Oit -` / `Oit +`): desloca a faixa de 3 oitavas controlada pelo teclado do PC ao longo de todo o piano (`A0` até `C8`).
- **`Espaço`**: Play / Pausar a partitura carregada.
- **`Esc`**: Parar e voltar ao início da partitura.

### Teclas musicais no teclado do PC (faixa padrão `C3–B5`)

| Faixa relativa | Teclas Brancas (`C D E F G A B`) | Teclas Pretas (`C# D# F# G# A#`) |
| :--- | :--- | :--- |
| **Oitava base (ex.: `C3–B3`)** | `Z`, `X`, `C`, `V`, `B`, `N`, `M` | `S`, `D`, `G`, `H`, `J` |
| **Oitava base + 1 (ex.: `C4–B4`)** | `Q`, `W`, `E`, `R`, `T`, `Y`, `U` | `2`, `3`, `5`, `6`, `7` |
| **Oitava base + 2 (ex.: `C5–B5`)** | `I`, `O`, `P`, `K`, `L`, `,`, `.` | `9`, `0`, `-`, `=`, `8` |

## Conversão de PDF via Audiveris (Opcional)

O **IMSLP** disponibiliza muitas partituras em PDF, além de arquivos MusicXML/MIDI em diversas obras. Para carregar arquivos `.pdf` diretamente no aplicativo:

1. Instale o [Audiveris](https://github.com/Audiveris/audiveris/releases) (requer Java 17+).
2. Adicione a pasta `bin` do Audiveris ao `PATH` do sistema ou defina a variável de ambiente `AUDIVERIS_PATH` apontando para o executável (`Audiveris.bat` ou `Audiveris.exe`).
3. No aplicativo, clique em **Carregar Partitura** e selecione o arquivo `.pdf`.
