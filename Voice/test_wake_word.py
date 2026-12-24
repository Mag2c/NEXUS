from Voice.wake_word import listen_for_wake_word


if __name__ == "__main__":
    try:
        listen_for_wake_word()
    except KeyboardInterrupt:
        print("\nТест остановлен пользователем.")
    except Exception as error:
        print(f"\nНе удалось запустить тест: {error}")
        raise
