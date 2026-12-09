# Local Piper TTS

A small, local text-to-speech project using
[Piper](https://github.com/OHF-voice/piper1-gpl). Generate WAV narration from
plain-text scripts with one of four English voices, or listen to the included
voice-introduction samples.

## Project layout

```text
.
├── README.md
├── RULE.md
├── requirements.txt
├── tts.py
├── voices/                       # Downloaded ONNX voice models and configs
├── samples/
│   ├── audio/                    # Four ready-to-play voice introductions
│   ├── scripts/                  # Rails 8 and voice-test narration
│   └── voice_introductions/      # One introduction script per voice
└── outputs/                      # Existing and newly generated WAV files
```

The contents of `voices/`, `samples/scripts/`, and
`samples/voice_introductions/` are intentionally excluded from Git. Keep your
voice models and narration scripts locally in these folders.

## Requirements and installation

- Python 3.9 or newer
- Linux audio playback: `aplay` from the `alsa-utils` package (optional if you
  use another WAV player)

From the project directory, create and activate a virtual environment, then
install Piper:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Debian or Ubuntu, install `aplay` if it is not already available:

```bash
sudo apt install alsa-utils
```

## Voices

Piper has many voices across different languages, regions, and model quality
levels. Listen to samples in the
[Piper voice sample library](https://rhasspy.github.io/piper-samples/).

This project includes these four English voices. Ryan is the default high-quality
voice. Amy and Alan are provided at medium quality because high-quality variants
are not listed for those voices in Piper's catalog.

| Voice | Voice ID | Region |
|---|---|---|
| Ryan | `en_US-ryan-high` | American |
| Lessac | `en_US-lessac-medium` | American |
| Amy | `en_US-amy-medium` | American |
| Alan | `en_GB-alan-medium` | British |

## Download the voice models

Download the models and their matching JSON config files into `voices/`:

```bash
python -m piper_tts.download_voices --download-dir voices \
  en_US-lessac-medium en_US-amy-medium en_US-ryan-high en_GB-alan-medium
```

The current `piper-tts` package uses the module name `piper_tts` for this
command. The older `python -m piper.download_voices` form does not match this
project's installed package.

## Listen to the included samples

The four introduction recordings are ready to play:

```bash
aplay samples/audio/ryan.wav
aplay samples/audio/lessac.wav
aplay samples/audio/amy.wav
aplay samples/audio/alan.wav
```

Other existing generated recordings are in `outputs/`: `rails8-final.wav`,
`rails8-amy.wav`, and one `test-<voice>.wav` file for each voice.

## Generate and play narration

### Desktop editor

Launch the Tkinter narration editor from the project directory:

```bash
python app.py
```

Write or paste narration in the editor, then use **Add block** to insert a
heading, feature name and description, paragraph, or pause directive. **Format
text** trims extra whitespace and keeps paragraph breaks consistent. Choose a
voice, then select **Generate audio**. In the completion popup, choose an output
folder and filename. It suggests the next available name, such as
`narration-1`, and asks before replacing an existing file. Voice models must be
downloaded first as described above.

### Command line

Generate a WAV using the default high-quality Ryan voice:

```bash
python tts.py \
  --input samples/scripts/rails8.txt \
  --output outputs/rails8-final.wav
```

Choose another downloaded voice with `--voice`:

```bash
python tts.py \
  --input samples/voice_introductions/alan.txt \
  --output outputs/alan.wav \
  --voice en_GB-alan-medium
```

Play a generated WAV on Linux:

```bash
aplay outputs/rails8-final.wav
```

The generator is local after installation and model download. See
[`RULE.md`](RULE.md) for narration formatting, headings, pauses, and pacing
guidance.

### Build a desktop executable

Install the build dependency on each target OS, then build there. PyInstaller
does not cross-build Windows, macOS, and Linux executables from one OS.

```bash
python -m pip install -r requirements-build.txt
```

Build for the current OS using the checked-in spec. It includes Piper's
phonemizer data, which audio generation needs:

```bash
python -m PyInstaller --clean app.spec
```

The app is written to `dist/`. PyInstaller ignores icons on Linux; its Linux
installer uses `icon/VocalPace.png` for the app menu entry. Pillow is included
in the build requirements so PyInstaller can convert the PNG for Windows and
macOS. Build on each target OS; PyInstaller cannot cross-build platforms.

### Install the build

After building on the target OS, install it for the current user:

```bash
python install.py
```

The installer places the app in the user's applications area and copies the
downloaded `voices/` models. Linux adds VocalPace to the applications menu,
Windows adds it to the Start menu, and macOS installs it under `~/Applications`.

### Uninstall

Remove the current user's VocalPace installation and launcher:

```bash
python uninstall.py
```

The script asks for confirmation. Pass `--yes` to skip the prompt.
