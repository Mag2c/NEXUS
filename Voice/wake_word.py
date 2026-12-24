"""Обнаружение отдельного обращения «Нексус» через Vosk."""

import json
import queue
import re
from pathlib import Path

import sounddevice as sd
from vosk import KaldiRecognizer, Model

DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "Models"
    / "vosk-model-small-ru-0.22"
)
SAMPLE_RATE = 16000
BLOCK_SIZE = 4000  # 0,25 секунды
WAKE_WORD = "нексус"
MIN_WAKE_CONFIDENCE = 0.75


def _normalize_words(text: str) -> list[str]:
    return re.findall(r"[а-яёa-z]+", text.lower().replace("ё", "е"))


def _wake_confidence(result: dict) -> float:
    """Возвращает confidence именно для распознанного слова Нексус."""
    words = result.get("result", [])
    scores = [
        float(item.get("conf", 0.0))
        for item in words
        if item.get("word", "").lower().replace("ё", "е") == WAKE_WORD
    ]
    return max(scores, default=0.0)


def create_recognizer(model: Model) -> KaldiRecognizer:
    grammar = json.dumps([WAKE_WORD, "[unk]"], ensure_ascii=False)
    recognizer = KaldiRecognizer(model, SAMPLE_RATE, grammar)
    recognizer.SetWords(True)
    return recognizer


def listen_for_wake_word(model: Model, audio_queue: queue.Queue) -> bool:
    """Ожидает отдельное слово «Нексус» с минимальным порогом уверенности."""
    recognizer = create_recognizer(model)

    while True:
        audio_data = audio_queue.get()
        if not recognizer.AcceptWaveform(audio_data):
            continue

        result = json.loads(recognizer.Result())
        recognized = result.get("text", "").strip()
        words = _normalize_words(recognized)

        if recognized:
            confidence = _wake_confidence(result)
            print(f"Vosk услышал: «{recognized}» (уверенность: {confidence:.2f})")

            if WAKE_WORD in words and confidence >= MIN_WAKE_CONFIDENCE:
                print("NEXUS: обращение принято.")
                return True
