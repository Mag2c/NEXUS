from Voice.speech_input import listen_once, list_microphones


if __name__ == "__main__":
    print("=== NEXUS: тест микрофона ===")
    print("Доступные устройства:")
    list_microphones()

    input("\nНажми Enter, чтобы начать запись...")
    result = listen_once(duration=7)

    print("\nРезультат:", result or "(пусто)")
