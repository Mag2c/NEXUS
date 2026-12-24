"""Точка входа NEXUS: диалог, память и выполнение инструментов."""

import threading
import queue

import ollama

from Memory.memory import init_db, save_memory, get_memories
from Core.file_tools import list_files, read_file, write_file, edit_file
from Core import mouse_tools


# -----------------------------------------------------------------------------
# Настройки
# -----------------------------------------------------------------------------

MODEL = "qwen3:8b"
MAX_TOOL_ROUNDS = 5
MAX_HISTORY_TURNS = 12
MAX_MEMORY_ITEMS = 30

EXIT_COMMANDS = {"/exit", "выход"}


# -----------------------------------------------------------------------------
# Инструменты, доступные модели
# -----------------------------------------------------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "Показать содержимое папки проекта NEXUS",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к папке относительно D:\\NEXUS",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Прочитать текстовый файл проекта NEXUS",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к файлу относительно D:\\NEXUS",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Создать новый текстовый файл внутри NEXUS. "
                "Существующие файлы не перезаписываются."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к новому файлу относительно папки NEXUS",
                    },
                    "content": {
                        "type": "string",
                        "description": "Полное содержимое создаваемого файла",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": (
                "Изменить существующий текстовый файл, заменив точный фрагмент. "
                "Перед изменением создаётся резервная копия. "
                "Исходный фрагмент должен встречаться ровно один раз."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к файлу относительно папки NEXUS",
                    },
                    "old_text": {
                        "type": "string",
                        "description": "Точный текст, который нужно заменить",
                    },
                    "new_text": {
                        "type": "string",
                        "description": "Новый текст для замены",
                    },
                },
                "required": ["path", "old_text", "new_text"],
            },
        },
    },
    {"type": "function", "function": {"name": "screen_size", "description": "Получить размер основного экрана.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "move_mouse", "description": "Переместить курсор в координаты экрана. Работает только после /mouse on; вызывай только по прямой просьбе пользователя.", "parameters": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}}, "required": ["x", "y"]}}},
    {"type": "function", "function": {"name": "move_relative", "description": "Переместить курсор относительно текущего положения на ±2000 пикселей. Требует /mouse on и прямой просьбы.", "parameters": {"type": "object", "properties": {"dx": {"type": "integer"}, "dy": {"type": "integer"}}, "required": ["dx", "dy"]}}},
    {"type": "function", "function": {"name": "click_mouse", "description": "Щелкнуть левой/правой кнопкой или дважды. Только при явной прямой просьбе; не подтверждать покупки, удаление, отправку, безопасность или другие необратимые действия. Требует /mouse on.", "parameters": {"type": "object", "properties": {"button": {"type": "string", "enum": ["left", "right"]}, "double": {"type": "boolean"}}, "required": ["button", "double"]}}},
    {"type": "function", "function": {"name": "scroll_mouse", "description": "Прокрутить колесо вверх/вниз на 1–10 шагов. Требует /mouse on и прямой просьбы.", "parameters": {"type": "object", "properties": {"direction": {"type": "string", "enum": ["up", "down"]}, "clicks": {"type": "integer", "minimum": 1, "maximum": 10}}, "required": ["direction", "clicks"]}}},
]

available_functions = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "screen_size": mouse_tools.screen_size,
    "move_mouse": mouse_tools.move_mouse,
    "move_relative": mouse_tools.move_relative,
    "click_mouse": mouse_tools.click_mouse,
    "scroll_mouse": mouse_tools.scroll_mouse,
}


# -----------------------------------------------------------------------------
# Системная инструкция и память
# -----------------------------------------------------------------------------

SYSTEM_PROMPT = """
Тебя зовут NEXUS. Ты персональный ИИ-ассистент пользователя.
Общайся на русском языке естественно, дружелюбно и по делу.
Главный приоритет — правильно понять просьбу и надёжно выполнить её.
Не выдавай предположения за факты и не утверждай, что выполнил действие,
если инструмент не подтвердил успешное выполнение.

Ты работаешь с локальной моделью и имеешь доступ только к тем возможностям,
которые явно предоставлены в текущем диалоге.

Доступные инструменты для файлов проекта NEXUS:
- list_files: просмотр содержимого папки;
- read_file: чтение текстового файла;
- write_file: создание нового файла;
- edit_file: изменение существующего файла с резервной копией.

Правила работы с файлами:
- Если нужно узнать содержимое файла или папки, сначала используй инструмент.
- Не выдумывай содержимое файлов и структуру проекта.
- Не заявляй, что файл изменён или создан, пока инструмент не подтвердил успех.
- Не создавай и не изменяй файлы без прямой просьбы пользователя.
- Учитывай сообщения об ошибках инструментов и честно сообщай о них.

Используй долговременную память как вспомогательный контекст о пользователе.
Память не является доказательством содержимого файлов, состояния компьютера
или выполнения действий. Если сведения из памяти расходятся с текущими
результатами инструментов, доверяй актуальным результатам инструментов.
Если данных недостаточно, задай один конкретный уточняющий вопрос.
""".strip()


def build_memory_context():
    """Возвращает краткий блок долговременной памяти для текущего запроса."""
    memories = get_memories()

    if not memories:
        return None

    selected_memories = memories[:MAX_MEMORY_ITEMS]
    memory_lines = []

    for _, category, content in selected_memories:
        memory_lines.append(f"- [{category}] {content}")

    return "Долговременная память NEXUS:\n" + "\n".join(memory_lines)


# История хранится целыми завершёнными ходами. Это не позволяет обрезать
# сообщение с вызовом инструмента отдельно от ответа самого инструмента.
conversation_history = []


def build_messages(current_turn):
    """Собирает контекст модели с ограниченной историей диалога."""
    request_messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    memory_context = build_memory_context()
    if memory_context:
        request_messages.append({"role": "system", "content": memory_context})

    recent_turns = conversation_history[-MAX_HISTORY_TURNS:]
    for turn in recent_turns:
        request_messages.extend(turn)

    request_messages.extend(current_turn)
    return request_messages


def remember_manually(text):
    """Сохраняет факт, явно указанный пользователем."""
    if not text.strip():
        print("\nNEXUS: Напиши, что именно нужно запомнить.")
        return

    existing = {
        content.strip().casefold()
        for _, _, content in get_memories()
    }

    if text.strip().casefold() in existing:
        print("\nNEXUS: Это уже есть в моей памяти.")
        return

    save_memory("факт", text.strip(), importance=5)
    print("\nNEXUS: Сохранил в долговременную память.")


def show_memory():
    memories = get_memories()

    if not memories:
        print("\nNEXUS: Моя память пока пуста.")
        return

    print("\nNEXUS: Вот что я помню:")
    for memory_id, category, content in memories:
        print(f"[{memory_id}] [{category}] {content}")


# -----------------------------------------------------------------------------
# Ввод и управление остановкой
# -----------------------------------------------------------------------------

input_queue = queue.Queue()
stop_requested = threading.Event()
assistant_busy = threading.Event()


def input_listener():
    """Отдельный поток принимает ввод, пока основной поток занят моделью."""
    while True:
        try:
            user_input = input("\nТы: ").strip()

            if user_input.lower() == "/stop":
                if assistant_busy.is_set():
                    stop_requested.set()
                    print(
                        "\nNEXUS: Получил запрос на остановку. "
                        "Завершу текущий этап работы."
                    )
                else:
                    print("\nNEXUS: Сейчас я не выполняю задачу.")
                continue

            input_queue.put(user_input)

            if user_input.lower() in EXIT_COMMANDS:
                break

        except (EOFError, KeyboardInterrupt):
            input_queue.put("/exit")
            break


def submit_user_text(text):
    """Единая точка передачи текста в NEXUS; пригодится для голосового ввода."""
    if isinstance(text, str) and text.strip():
        input_queue.put(text.strip())


# -----------------------------------------------------------------------------
# Выполнение инструментов и запрос к модели
# -----------------------------------------------------------------------------

def call_model(messages, allow_tools=True):
    """Вызывает Ollama с инструментами или без них."""
    if allow_tools:
        return ollama.chat(model=MODEL, messages=messages, tools=tools)

    return ollama.chat(model=MODEL, messages=messages)


def execute_tool_calls(response, request_messages):
    """Обрабатывает цепочку вызовов инструментов с ограничением и /stop."""
    tool_rounds = 0

    while response.message.tool_calls:
        if stop_requested.is_set():
            request_messages.append({
                "role": "system",
                "content": (
                    "Пользователь остановил выполнение. Не начинай новых действий. "
                    "Кратко сообщи, что уже было выполнено и что осталось."
                ),
            })
            return call_model(request_messages, allow_tools=False)

        if tool_rounds >= MAX_TOOL_ROUNDS:
            request_messages.append({
                "role": "system",
                "content": (
                    "Достигнут лимит последовательных циклов инструментов. "
                    "Не вызывай новые инструменты. Подведи итог уже полученных результатов."
                ),
            })
            return call_model(request_messages, allow_tools=False)

        # Сохраняем полный ответ модели, включая tool_calls.
        assistant_message = response.message.model_dump(exclude_none=True)
        request_messages.append(assistant_message)

        for call in response.message.tool_calls:
            name = call.function.name
            arguments = call.function.arguments

            print(f"\nNEXUS: Использую инструмент {name}...")

            function = available_functions.get(name)
            if function is None:
                result = f"Ошибка: инструмент '{name}' не существует."
            else:
                try:
                    result = function(**arguments)
                except Exception as error:
                    result = f"Ошибка выполнения инструмента {name}: {error}"

            # Для Ollama tool-сообщению важно указать имя вызванного инструмента.
            request_messages.append({
                "role": "tool",
                "tool_name": name,
                "content": str(result),
            })

        tool_rounds += 1
        response = call_model(request_messages, allow_tools=True)

    return response


def process_user_message(user_text):
    """Обрабатывает один запрос. Функция не зависит от способа ввода."""
    current_turn = [{"role": "user", "content": user_text}]
    request_messages = build_messages(current_turn)

    assistant_busy.set()

    try:
        response = call_model(request_messages, allow_tools=True)
        response = execute_tool_calls(response, request_messages)

        answer = response.message.content or "Я завершил обработку, но не получил текстового ответа."
        current_turn.append({"role": "assistant", "content": answer})
        conversation_history.append(current_turn)

        # Храним только ограниченное число завершённых ходов.
        if len(conversation_history) > MAX_HISTORY_TURNS:
            del conversation_history[:-MAX_HISTORY_TURNS]

        print("\nNEXUS:", answer)

    finally:
        assistant_busy.clear()
        stop_requested.clear()


# -----------------------------------------------------------------------------
# Командный интерфейс
# -----------------------------------------------------------------------------

def handle_local_command(user_text):
    """Обрабатывает команды интерфейса. Возвращает True, если команда распознана."""
    lowered = user_text.lower()

    if lowered.startswith("/remember"):
        content = user_text[len("/remember"):].strip()
        remember_manually(content)
        return True

    if lowered == "/memory":
        show_memory()
        return True

    if lowered == "/mouse on":
        print("\nNEXUS:", mouse_tools.enable_mouse())
        return True
    if lowered == "/mouse off":
        print("\nNEXUS:", mouse_tools.disable_mouse())
        return True

    if lowered == "/clear":
        conversation_history.clear()
        print("\nNEXUS: Контекст текущего диалога очищен. Долговременная память сохранена.")
        return True

    if lowered == "/help":
        print(
            "\nКоманды NEXUS:\n"
            "  /remember текст — сохранить факт в память\n"
            "  /memory         — показать долговременную память\n"
            "  /clear          — очистить историю текущего диалога\n"
            "  /stop           — попросить остановить текущую задачу\n"
            "  /mouse on|off   — включить или выключить управление мышью\n"
            "  /exit           — завершить работу"
        )
        return True

    return False


def main():
    init_db()

    print("=" * 48)
    print(" NEXUS — персональный ассистент")
    print(" Модель:", MODEL)
    print(" /help — список команд")
    print(" /remember текст — сохранить факт")
    print(" /memory — показать память")
    print(" /clear — очистить историю диалога")
    print(" /stop — остановить текущую задачу")
    print(" /exit — выход")
    print("=" * 48)

    listener_thread = threading.Thread(target=input_listener, daemon=True)
    listener_thread.start()

    while True:
        try:
            user_text = input_queue.get()

            if user_text.lower() in EXIT_COMMANDS:
                print("\nNEXUS: До встречи!")
                break

            if not user_text:
                continue

            if handle_local_command(user_text):
                continue

            try:
                process_user_message(user_text)
            except Exception as error:
                # Ошибка одного запроса не должна завершать весь NEXUS.
                print(f"\nNEXUS: Не удалось обработать запрос: {error}")

        except KeyboardInterrupt:
            print("\n\nNEXUS: Завершение работы.")
            break


if __name__ == "__main__":
    main()
