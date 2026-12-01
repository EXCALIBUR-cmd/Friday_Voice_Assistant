# Friday Voice Assistant

Friday is a voice assistant that runs on your own computer. Say "Friday", then ask it to send a WhatsApp message, play a song on Spotify, check the weather, search the web or open an app. Speech recognition runs offline with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), so your voice never leaves your machine.

```text
You:    Friday, send a message to Mom saying I'm on my way.
Friday: Send Mom the message: I'm on my way. Should I send it?
You:    Yes.
Friday: Sent to Mom.
```

## What it can do

| Say | Friday |
| --- | --- |
| "Send a message to Mom saying I'm on my way" / "Tell Dad that the car is fixed" | Reads the message back, waits for a yes, then sends it on WhatsApp |
| "Play Believer by Imagine Dragons" / "Pause" / "Resume" / "Next song" | Controls Spotify |
| "What's the weather in Pune?" / "What's the weather?" | Reads the current weather (uses your default city if you don't name one) |
| "Google the tallest building in India" / any other question | Reads the top search result, or opens a Google search in your browser |
| "Open YouTube" / "Open WhatsApp" / "Open the calculator" | Opens sites and apps on Windows, macOS or Linux |
| "What time is it?" | Tells the time |
| "Goodbye" / "Stop" | Stops Friday |

You can say the command in one breath ("Friday, play Believer") or say "Friday", wait for "Yes?", and then give the command.

## Quick start

You need Python 3.10 or newer and a microphone.

```bash
git clone https://github.com/EXCALIBUR-cmd/Friday_Voice_Assistant.git
cd Friday_Voice_Assistant
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
python download_model.py       # one-time download of the Whisper speech model
cp config.example.json config.json   # Windows: copy config.example.json config.json
python -m friday
```

No microphone handy? Type commands instead with `python -m friday --text`. Add `--mute` to print replies instead of speaking them, and `-v` to see what Friday heard.

## Configuration

Everything lives in `config.json`, which is git-ignored so your keys and contacts stay on your computer. Each feature only needs its own key; anything you leave blank is simply skipped, and Friday tells you what is missing when you ask for it.

| Setting | What it is for |
| --- | --- |
| `CONTACTS` | Names and WhatsApp numbers with country code, e.g. `"mom": "+911234567890"` |
| `ALIASES` | Fixes for names the speech model mishears, e.g. `"money": "mani"` |
| `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REDIRECT_URI` | Music. Create an app at the [Spotify developer dashboard](https://developer.spotify.com/dashboard) and add the same redirect URI there. Playback control needs Spotify Premium. |
| `OPENWEATHERMAP_API_KEY` | Weather, from [OpenWeatherMap](https://openweathermap.org/api). New keys can take a while to start working. |
| `GOOGLE_API_KEY`, `GOOGLE_CSE_ID` | Optional. With a Google Custom Search key, Friday reads answers aloud; without one, it opens the search in your browser. |
| `WAKE_WORD` | The word that wakes Friday up (default `friday`) |
| `WHISPER_MODEL` | `tiny` (fastest), `base` (default), `small` or `medium` (most accurate) |
| `DEFAULT_CITY` | Used when you ask for the weather without naming a place |
| `LISTEN_SECONDS`, `COMMAND_SECONDS` | How long Friday records while waiting for its name, and for a command |

API keys can also be set as environment variables with the same names, which take precedence over the file.

WhatsApp messages are sent through WhatsApp Web, so log in to [web.whatsapp.com](https://web.whatsapp.com) in your default browser first.

## How it works

```text
microphone ─► Listener (faster-whisper, loaded once) ─► wake word? ─► intents.parse() ─► Assistant ─► skills
                                                                                          │
                                                       Speaker (pyttsx3) ◄────────────────┘
```

```text
friday/
├── __main__.py      command line: voice, --text and --native modes
├── assistant.py     wake-word loop, confirmations, runs each intent
├── intents.py       turns a sentence into an intent (pure, fully tested)
├── contacts.py      fuzzy contact matching with aliases
├── config.py        config.json plus environment overrides
├── speech.py        microphone, Whisper transcription, text-to-speech
├── native.py        Chrome native messaging host for a browser extension
└── skills/
    ├── apps.py      open websites and desktop apps on each OS
    ├── messaging.py WhatsApp via pywhatkit
    ├── music.py     Spotify playback
    └── web.py       search and weather
```

Understanding a command (`intents.py`) is kept separate from carrying it out, so the tricky part, turning messy speech into the right action, is tested without a microphone, speakers or internet.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests cover command parsing, contact matching, configuration, the assistant's behaviour (including that a message is never sent without a "yes"), the search and weather clients, and the native messaging protocol. GitHub Actions runs them on Windows, macOS and Linux.

## What changed in v2

Version 1 is kept on the [`v1-backup`](https://github.com/EXCALIBUR-cmd/Friday_Voice_Assistant/tree/v1-backup) branch. Version 2 rebuilds it as a package and fixes these problems:

- The Whisper model was reloaded from disk for every phrase; it is now loaded once and reused.
- API keys were hard-coded in `main.py` and `config.json.example` was never read; keys now come from `config.json` or the environment.
- Commands matched parts of words, so "display" triggered "play" and "stopwatch" quit Friday; commands now match whole words.
- "Send a message to John saying hello" sent "hello" to a contact called "john saying"; message parsing now splits the name and message correctly.
- Matching a misheard nickname to a contact without a number failed with a `KeyError`.
- Messages to an exactly matched name were sent without confirmation; Friday now reads every message back and waits for a yes.
- Native messaging mode printed to stdout, which corrupts the browser protocol; logs now go to stderr.
- `requirements.txt` started with a line of plain text that broke `pip install -r`, and it pinned PyTorch, which Friday never used.
- `.gitignore` was named `gitignore.txt`, so Git never read it.
- Opening apps only worked on Windows; it now works on macOS and Linux too, with web fallbacks.

## License

MIT, see [LICENSE](LICENSE).
