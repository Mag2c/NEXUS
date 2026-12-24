"""Отдельный тест полного цикла: wake word -> запись до тишины -> Whisper."""

from __future__ import annotations

import queue
import time
from collections import deque
from pathlib import Path

import numpy as np
import sounddevice as sd
from vosk import Model

from Voice.speech_input import load_model
from Voice.wake_word import (
    DEFAULT_MODEL_PATH,
    SAMPLE_RATE,
    BLOCK_SIZE,
    listen_for_wake_word,
)

POST_WAKE_DELAY = 0.7       # пауза после имени перед командой
END_SILENCE_SECONDS = 2.0   # завершить запись после 2 секунд тишины
START_TIMEOUT_SECONDS = 10.0
MAX_RECORD_SECONDS = 120.0
VOICE_THRESHOLD = 450       # порог RMS для определения голоса; можно будет настроить
PRE_ROLL_BLOCKS = 2         # 0,5 секунды до обнаружения начала речи


def _rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    values = samples.astype(np.float32)
    return float(np.sqrt(np.mean(values * values)))


def _transcribe(audio_int16: np.ndarray) -> str:
    model = load_model()
    audio = audio_int16.astype(np.float32) / 32768.0
    segments, _info = model.transcribe(
        audio,
        language="ru",
        beam_size=3,
        vad_filter=True,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def _capture_command(audio_queue: queue.Queue) -> np.ndarray | None:
    print(f"NEXUS: жду команду (до {START_TIMEOUT_SECONDS:.0f} секунд)...")
    pre_roll = deque(maxlen=PRE_ROLL_BLOCKS)
    captured: list[np.ndarray] = []
    speech_started = False
    quiet_blocks = 0
    required_quiet_blocks = int(END_SILENCE_SECONDS * SAMPLE_RATE / BLOCK_SIZE)
    start_time = time.monotonic()

    while True:
        elapsed = time.monotonic() - start_time

        if not speech_started and elapsed >= START_TIMEOUT_SECONDS:
            print("NEXUS: команда не прозвучала, возвращаюсь в ожидание.")
            return None

        if speech_started and elapsed >= MAX_RECORD_SECONDS:
            print("NEXUS: достигнут защитный лимит записи.")
            break

        try:
            raw = audio_queue.get(timeout=0.5)
        except queue.Empty:
            continue

        block = np.frombuffer(raw, dtype=np.int16).copy()
        level = _rms(block)

        if not speech_started:
            pre_roll.append(block)
            if level >= VOICE_THRESHOLD:
                speech_started = True
                captured.extend(list(pre_roll))
                print("NEXUS: записываю команду...")
        else:
            captured.append(block)
            if level < VOICE_THRESHOLD:
                quiet_blocks += 1
            else:
                quiet_blocks = 0

            if quiet_blocks >= required_quiet_blocks:
                # Не передаём Whisper последние 2 секунды тишины.
                if required_quiet_blocks <= len(captured):
                    captured = captured[:-required_quiet_blocks]
                break

    if not captured:
        return None

    print("NEXUS: речь закончена, распознаю...")
    return np.concatenate(captured)


def run_voice_loop(model_path: str | Path = DEFAULT_MODEL_PATH) -> None:
    model_path = Path(model_path)
    if not model_path.is_dir():
        raise FileNotFoundError(f"Не найдена модель Vosk: {model_path}")

    print("NEXUS: загружаю лёгкую модель пробуждения Vosk...")
    vosk_model = Model(str(model_path))
    audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=80)

    def audio_callback(indata, frames, time_info, status):
        if status:
            pass
        data = bytes(indata)
        try:
            audio_queue.put_nowait(data)
        except queue.Full:
            try:
                audio_queue.get_nowait()
            except queue.Empty:
                pass
            try:
                audio_queue.put_nowait(data)
            except queue.Full:
                pass

    print("NEXUS готов. Скажите «Нексус». Для выхода нажмите Ctrl+C.")
    with sd.RawInputStream(
        samplerate=SAMPLE_RATE,
        blocksize=BLOCK_SIZE,
        dtype="int16",
        channels=1,
        callback=audio_callback,
    ):
        while True:
            listen_for_wake_word(vosk_model, audio_queue)

            print(f"NEXUS: пауза {POST_WAKE_DELAY:.1f} сек. перед командой...")
            deadline = time.monotonic() + POST_WAKE_DELAY
            while time.monotonic() < deadline:
                try:
                    audio_queue.get(timeout=0.1)
                except queue.Empty:
                    pass

            audio = _capture_command(audio_queue)
            if audio is None:
                continue

            text = _transcribe(audio)
            if text:
                print(f"\nТЫ: {text}\n")
            else:
                print("NEXUS: не удалось распознать команду.")

            print("NEXUS снова ожидает обращение.\n")


if __name__ == "__main__":
    try:
        run_voice_loop()
    except KeyboardInterrupt:
        print("\nNEXUS: голосовой тест остановлен.")
    except Exception as error:
        print(f"\nОшибка голосового теста: {error}")
        raise
