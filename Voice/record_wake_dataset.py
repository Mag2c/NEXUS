"""NEXUS: запись примеров для обучения детектора ключевого слова.

Запуск из корня проекта:
    python -m Voice.record_wake_dataset

Создаёт WAV-файлы в Voice/wake_dataset/positive и Voice/wake_dataset/negative.
Использует уже установленные sounddevice и numpy.
"""

from __future__ import annotations

import argparse
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000
CHANNELS = 1
POSITIVE_SECONDS = 2.0
NEGATIVE_SECONDS = 4.0
OUTPUT_ROOT = Path(__file__).resolve().parent / "wake_dataset"


def record_clip(seconds: float) -> np.ndarray:
    print("  Приготовься...", end="", flush=True)
    for number in (3, 2, 1):
        time.sleep(0.65)
        print(f" {number}", end="", flush=True)
    print("  ЗАПИСЬ", flush=True)
    audio = sd.rec(
        int(seconds * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        blocking=True,
    )
    return np.asarray(audio).reshape(-1)


def save_wav(path: Path, audio: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio.astype("<i2", copy=False).tobytes())


def record_group(folder: Path, prefix: str, count: int, seconds: float, instruction: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    print(f"\n{instruction}")
    print(f"Будет записано: {count} файлов по {seconds:.1f} сек.")
    for index in range(1, count + 1):
        input(f"\n[{index}/{count}] Нажми Enter, когда будешь готов...")
        try:
            audio = record_clip(seconds)
        except sd.PortAudioError as error:
            raise RuntimeError(
                "Не удалось записать звук. Проверь микрофон и разрешение Windows на его использование."
            ) from error
        filename = folder / f"{prefix}_{index:03d}.wav"
        save_wav(filename, audio)
        print(f"  Сохранено: {filename.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Запись WAV-примеров для wake-word NEXUS")
    parser.add_argument("--positive-count", type=int, default=15, help="Количество записей слова «Нексус»")
    parser.add_argument("--negative-count", type=int, default=20, help="Количество записей обычной речи")
    args = parser.parse_args()

    if args.positive_count < 1 or args.negative_count < 1:
        parser.error("Количество записей должно быть не меньше 1.")

    print("=== NEXUS: сбор аудиопримеров ===")
    print(f"Папка результата: {OUTPUT_ROOT}")
    print("Запись локальная: аудио сохраняется только на этом компьютере.")

    record_group(
        OUTPUT_ROOT / "positive",
        "nexus",
        args.positive_count,
        POSITIVE_SECONDS,
        "ЧАСТЬ 1/2 — ПОЛОЖИТЕЛЬНЫЕ ПРИМЕРЫ. Каждый раз произноси только «Нексус».",
    )

    print("\nТеперь обычная речь. Не произноси отдельное обращение «Нексус».")
    print("В отрицательных примерах используй естественную речь и похожие по звучанию слова.")
    print("Например: «шла Саша по шоссе и сосала сушку», «Хесус сегодня занят».")
    record_group(
        OUTPUT_ROOT / "negative",
        "speech",
        args.negative_count,
        NEGATIVE_SECONDS,
        "ЧАСТЬ 2/2 — ОТРИЦАТЕЛЬНЫЕ ПРИМЕРЫ. Говори обычными фразами.",
    )

    print("\nГотово. Исходные записи сохранены; ничего не обучалось и не менялось в NEXUS.")
    print(f"Положительные: {OUTPUT_ROOT / 'positive'}")
    print(f"Отрицательные: {OUTPUT_ROOT / 'negative'}")
    print("Не удаляй и не переименовывай эти файлы — сначала проверим их формат и качество.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nЗапись прервана. Уже сохранённые WAV-файлы остались на месте.")
    except Exception as error:
        print(f"\nОшибка: {error}")
        raise
