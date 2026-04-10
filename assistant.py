import json
import os
import re
import threading
import time
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import pyttsx3
import speech_recognition as sr
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


DATA_DIR = Path("data")
REMINDERS_FILE = DATA_DIR / "reminders.json"


SYSTEM_PROMPT = (
    "You are a voice assistant intent parser. "
    "Return strictly valid JSON matching this schema: "
    "{\"intent\": string, \"args\": object, \"reply\": string}. "
    "Allowed intents: get_time, get_date, open_website, search_web, set_timer, "
    "save_reminder, list_reminders, general_chat, stop_assistant. "
    "If user asks unknown/complex tasks, use general_chat."
)


@dataclass
class AssistantConfig:
    api_key: str
    wake_phrase: str
    model_name: str
    tts_rate: int
    voice_index: int


class VoiceAssistant:
    def __init__(self, config: AssistantConfig):
        self.config = config
        self.client = OpenAI(api_key=config.api_key)
        self.recognizer = sr.Recognizer()
        self.mic = sr.Microphone()

        self.tts = pyttsx3.init()
        self.tts.setProperty("rate", config.tts_rate)
        voices = self.tts.getProperty("voices")
        if voices and 0 <= config.voice_index < len(voices):
            self.tts.setProperty("voice", voices[config.voice_index].id)

        self.running = True
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if not REMINDERS_FILE.exists():
            REMINDERS_FILE.write_text("[]", encoding="utf-8")

    def speak(self, text: str) -> None:
        print(f"Assistant: {text}")
        self.tts.say(text)
        self.tts.runAndWait()

    def listen(self) -> Optional[str]:
        with self.mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("Listening...")
            audio = self.recognizer.listen(source, phrase_time_limit=8)

        try:
            text = self.recognizer.recognize_google(audio)
            print(f"You: {text}")
            return text
        except sr.UnknownValueError:
            return None
        except sr.RequestError as exc:
            self.speak(f"Speech recognition service error: {exc}")
            return None

    def parse_intent(self, user_text: str) -> Dict[str, Any]:
        completion = self.client.chat.completions.create(
            model=self.config.model_name,
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
        )
        raw = completion.choices[0].message.content or ""

        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError("Model did not return an object")
        except Exception:
            parsed = {
                "intent": "general_chat",
                "args": {},
                "reply": "I can help with time, date, reminders, timers, and opening websites.",
            }
        return parsed

    def run_timer(self, seconds: int) -> None:
        def timer_worker():
            time.sleep(max(1, seconds))
            self.speak(f"Timer finished. {seconds} seconds are over.")

        threading.Thread(target=timer_worker, daemon=True).start()

    def _load_reminders(self) -> list:
        try:
            return json.loads(REMINDERS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save_reminders(self, reminders: list) -> None:
        REMINDERS_FILE.write_text(json.dumps(reminders, indent=2), encoding="utf-8")

    def handle_intent(self, intent_obj: Dict[str, Any]) -> None:
        intent = intent_obj.get("intent", "general_chat")
        args = intent_obj.get("args", {}) or {}
        default_reply = intent_obj.get("reply", "Done.")

        if intent == "get_time":
            now = datetime.now().strftime("%I:%M %p")
            self.speak(f"The time is {now}.")
            return

        if intent == "get_date":
            today = datetime.now().strftime("%A, %B %d, %Y")
            self.speak(f"Today is {today}.")
            return

        if intent == "open_website":
            url = str(args.get("url", "")).strip()
            if not url:
                self.speak("Please tell me which website to open.")
                return
            if not re.match(r"^https?://", url):
                url = f"https://{url}"
            webbrowser.open(url)
            self.speak(f"Opening {url}.")
            return

        if intent == "search_web":
            query = str(args.get("query", "")).strip()
            if not query:
                self.speak("Please tell me what to search for.")
                return
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            webbrowser.open(search_url)
            self.speak(f"Searching the web for {query}.")
            return

        if intent == "set_timer":
            seconds = int(args.get("seconds", 0) or 0)
            if seconds <= 0:
                self.speak("Please provide timer duration in seconds.")
                return
            self.run_timer(seconds)
            self.speak(f"Timer set for {seconds} seconds.")
            return

        if intent == "save_reminder":
            note = str(args.get("note", "")).strip()
            when = str(args.get("when", "unspecified time")).strip()
            if not note:
                self.speak("Tell me what reminder to save.")
                return
            reminders = self._load_reminders()
            reminders.append(
                {
                    "note": note,
                    "when": when,
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                }
            )
            self._save_reminders(reminders)
            self.speak(f"Reminder saved: {note}, at {when}.")
            return

        if intent == "list_reminders":
            reminders = self._load_reminders()
            if not reminders:
                self.speak("You have no reminders yet.")
                return
            lines = [f"{idx + 1}. {r.get('note')} at {r.get('when')}" for idx, r in enumerate(reminders)]
            self.speak("Your reminders are: " + " ; ".join(lines[:5]))
            return

        if intent == "stop_assistant":
            self.speak("Goodbye.")
            self.running = False
            return

        self.speak(default_reply)

    def process_input(self, text: str) -> None:
        low = text.lower().strip()
        if self.config.wake_phrase not in low:
            return

        cleaned = low.replace(self.config.wake_phrase, "", 1).strip(" ,.!?")
        if cleaned in {"stop", "exit", "quit"}:
            self.running = False
            self.speak("Stopping assistant.")
            return

        if not cleaned:
            self.speak("Yes? How can I help?")
            return

        intent = self.parse_intent(cleaned)
        self.handle_intent(intent)

    def run(self) -> None:
        self.speak("Voice assistant started. Say hey jarvis to begin.")
        while self.running:
            heard = self.listen()
            if heard:
                self.process_input(heard)


def load_config() -> AssistantConfig:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Add it in .env")

    wake_phrase = os.getenv("WAKE_PHRASE", "hey jarvis").strip().lower()
    model_name = os.getenv("MODEL_NAME", "gpt-4o-mini").strip()

    try:
        tts_rate = int(os.getenv("TTS_RATE", "185"))
    except ValueError:
        tts_rate = 185

    try:
        voice_index = int(os.getenv("VOICE_INDEX", "0"))
    except ValueError:
        voice_index = 0

    return AssistantConfig(
        api_key=api_key,
        wake_phrase=wake_phrase,
        model_name=model_name,
        tts_rate=tts_rate,
        voice_index=voice_index,
    )


if __name__ == "__main__":
    cfg = load_config()
    app = VoiceAssistant(cfg)
    app.run()
