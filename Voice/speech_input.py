"""
NEXUS — локальный ввод речи.
Whisper работает на CPU (INT8), чтобы не занимать видеопамять RTX 5070.
"""

from __future__ import annotations

import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

MODEL_SIZE = "small"
SAMPLE_RATE = 16000
CPU_THREADS = 4
BEAM_SIZE = 3

_model: WhisperModel | None = None


def load_model() -> WhisperModel:
    """Загружает Whisper один раз и повторно использует его."""
    global _model

    if _model is None:
        print("NEXUS: загружаю модель распознавания речи (CPU)...")
        _model = WhisperModel(
            MODEL_SIZE,
            device="cpu",
            compute_type="int8",
            cpu_threads=CPU_THREADS,
        )
        print("NEXUS: модель готова.")

    return _model


def list_microphones() -> None:
    """Выводит доступные аудиоустройства."""
    print(sd.query_devices())


def listen_once(duration: float = 7.0) -> str:
    """Записывает один фрагмент с микрофона и возвращает распознанный текст."""
    if duration <= 0:
        raise ValueError("Длительность записи должна быть больше нуля.")

    model = load_model()
    print(f"\nNEXUS: говори (запись {duration:.0f} секунд)...")

    try:
        recording = sd.rec(
            int(duration * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocking=True,
        )
    except sd.PortAudioError as error:
        raise RuntimeError(
            "Не удалось записать звук. Проверь подключение и доступ к микрофону."
        ) from error

    audio = recording.reshape(-1).astype(np.float32) / 32768.0
    print("NEXUS: распознаю речь...")

    segments, _info = model.transcribe(
        audio,
        language="ru",
        beam_size=BEAM_SIZE,
        vad_filter=True,
    )

    recognized_text = " ".join(
        segment.text.strip() for segment in segments
    ).strip()

    if recognized_text:
        print(f"Ты: {recognized_text}")
    else:
        print("NEXUS: речь не распознана.")

    return recognized_text
