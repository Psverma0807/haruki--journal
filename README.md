# Voice Assistant (Jarvis-style MVP)

A fully working Python voice assistant for simple daily tasks:

- Wake phrase support (`hey jarvis`)
- Speech-to-text (Whisper via OpenAI API)
- Smart intent routing (LLM function-calling style)
- Task actions:
  - tell time/date
  - open website
  - search web
  - set timer
  - small-note reminders (saved to local JSON)
  - read reminders
- Text-to-speech replies

> This is an MVP focused on reliability and simple local tasks.

---

## 1) Requirements

- Python 3.10+
- OpenAI API key
- Microphone + speakers/headphones

Install OS audio dependencies (if needed):

### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install -y portaudio19-dev
```

### macOS (Homebrew)
```bash
brew install portaudio
```

### Windows
- Usually works with prebuilt wheels.
- If `pyaudio` fails, use:
```bash
pip install pipwin
pipwin install pyaudio
```

---

## 2) Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env`:

```bash
cp .env.example .env
```

Then set your API key in `.env`.

---

## 3) Run

```bash
python assistant.py
```

By default the assistant listens continuously and only responds when your sentence includes the wake phrase (default: `hey jarvis`).

Examples:

- “Hey Jarvis, what time is it?”
- “Hey Jarvis, open github dot com”
- “Hey Jarvis, remind me to drink water at 6pm”
- “Hey Jarvis, list reminders”
- “Hey Jarvis, set a timer for 10 seconds”
- “Hey Jarvis, search web for Python speech recognition libraries”

To exit, say: **"hey jarvis stop"** or press `Ctrl+C`.

---

## 4) Customization

Environment variables (see `.env.example`):

- `OPENAI_API_KEY` (required)
- `WAKE_PHRASE` (default: `hey jarvis`)
- `MODEL_NAME` (default: `gpt-4o-mini`)
- `TTS_RATE` (speech speed)
- `VOICE_INDEX` (choose installed local system voice)

---

## 5) Troubleshooting

- If microphone is not detected, verify OS permissions and try another input device.
- If transcription fails often, speak closer to mic and reduce noise.
- If TTS is silent, test system voices and adjust `VOICE_INDEX`.

---

## 6) Security notes

- This MVP only performs safe actions defined in code.
- It does **not** execute arbitrary shell commands from spoken text.
- Keep your API key private.
