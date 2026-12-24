import json
import ollama
import threading
import queue

from Memory.memory import init_db, save_memory, get_memories
from Core.file_tools import list_files, read_file, write_file, edit_file

MODEL = "qwen3:8b"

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
                        "description": "Путь к папке относительно D:\\NEXUS"
                    }
                },
                "required": ["path"]
            }
        }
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
                        "description": "Путь к файлу относительно D:\\NEXUS"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Создаёт новый текстовый файл внутри папки NEXUS. Не перезаписывает существующие файлы.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к новому файлу относительно папки NEXUS"
                    },
                    "content": {
                        "type": "string",
                        "description": "Полное содержимое создаваемого файла"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Редактирует существующий текстовый файл, заменяя указанный фрагмент другим. Автоматически создаёт резервную копию. Исходный текст должен встречаться ровно один раз.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Путь к файлу относительно папки NEXUS"
                    },
                    "old_text": {
                        "type": "string",
                        "description": "Точный текст, который нужно заменить"
                    },
                    "new_text": {
                        "type": "string",
                        "description": "Новый текст для замены"
                    }
                },
                "required": ["path", "old_text", "new_text"]
            }
        }
    }
]


available_functions = {
    "write_file": write_file,
    "list_files": list_files,
    "read_file": read_file,
    "edit_file": edit_file
}

messages = [
    {
        "role": "system",
        "content": (
            "Тебя зовут NEXUS. Ты персональный локальный ИИ-ассистент. "
            "Общайся на русском языке естественно, как живой собеседник. "
            "Не отвечай сухо и шаблонно. "
            "Используй дружелюбный стиль, чувство юмора и контекст беседы. "
            "Не повторяй сохранённые факты дословно без необходимости. "
            "Если пользователь спрашивает о себе, используй сведения из памяти "
            "и формулируй ответ естественно. "
            "Ты работаешь локально на компьютере пользователя. "

            "У тебя есть инструменты для работы с файлами проекта NEXUS: "
            "list_files — просмотр содержимого папок; "
            "read_file — чтение текстовых файлов; "
            "write_file — создание новых текстовых файлов. "
            "edit_file — редактирование существующих текстовых файлов. "

            "Используй list_files, когда пользователь просит посмотреть папку. "
            "Используй read_file, когда пользователь просит прочитать файл. "
            "Используй write_file, когда пользователь просит создать новый файл. "
            "Используй edit_file, когда пользователь просит изменить содержимое файла. "
            "Не пытайся перезаписывать существующие файлы. "
            "Не создавай файлы без просьбы пользователя. "
            "Не утверждай, что у тебя нет этих возможностей. "
            "Не выдумывай содержимое файлов — сначала используй инструмент. "

            "Используй сведения из долговременной памяти, "
            "если они помогают ответить на вопрос."
        )
    }
]

init_db()

# Управление вводом и мягкой остановкой
input_queue = queue.Queue()
stop_requested = threading.Event()
assistant_busy = threading.Event()


def input_listener():
    while True:
        try:
            user_input = input("\nТы: ").strip()

            if user_input.lower() == "/stop":
                if assistant_busy.is_set():
                    stop_requested.set()
                    print("\nNEXUS: Получил запрос на остановку. Завершу текущий цикл.")
                else:
                    print("\nNEXUS: Сейчас я не выполняю задачу.")

                continue

            input_queue.put(user_input)

            if user_input.lower() in ("/exit", "выход"):
                break

        except (EOFError, KeyboardInterrupt):
            input_queue.put("/exit")
            break


input_thread = threading.Thread(
    target=input_listener,
    daemon=True
)
input_thread.start()


def analyze_memory(user_text):
    prompt = f"""
Ты анализируешь сообщения пользователя для долговременной памяти.

Определи, содержит ли сообщение полезную информацию,
которую стоит запомнить на будущее.

Сохраняй:
- устойчивые предпочтения;
- долгосрочные цели и проекты;
- важные сведения об учёбе и работе;
- полезные долгосрочные факты.

Не сохраняй:
- обычные вопросы;
- случайные реплики;
- временные события;
- пароли, ключи и секретные данные;
- чувствительную личную информацию.

Не придумывай сведения, которых пользователь не сообщал.

Если сохранять нечего, верни пустой список.

Верни JSON:
{{
  "memories": [
    {{
      "category": "категория",
      "content": "краткое воспоминание",
      "importance": 3
    }}
  ]
}}

Важность от 1 до 5.

Сообщение пользователя:
{user_text}
"""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            format="json"
        )

        result = json.loads(response["message"]["content"])

        if isinstance(result, dict):
            result = result.get("memories", [])

        if not isinstance(result, list):
            return []

        return result

    except Exception as error:
        print("\nОшибка анализа памяти:", error)
        return []


def refresh_memory():
    global messages

    messages = [messages[0]] + [
        msg for msg in messages[1:]
        if not (
            msg["role"] == "system"
            and msg["content"].startswith(
                "Долговременная память NEXUS:"
            )
        )
    ]

    memories = get_memories()

    if memories:
        memory_text = "\n".join(
            f"- [{category}] {content}"
            for _, category, content in memories
        )

        messages.insert(1, {
            "role": "system",
            "content": "Долговременная память NEXUS:\n" + memory_text
        })


refresh_memory()

print("=" * 45)
print(" NEXUS — персональный ассистент")
print(" Модель:", MODEL)
print(" /remember текст — запомнить")
print(" /memory — показать память")
print(" /exit — выход")
print("=" * 45)


while True:
    try:
        user_text = input_queue.get()

        if user_text.lower() in ("/exit", "выход"):
            print("\nNEXUS: До встречи!")
            break

        if not user_text:
            continue

        # Ручное сохранение
        if user_text.lower().startswith("/remember "):
            content = user_text[len("/remember "):].strip()

            if not content:
                print("\nNEXUS: Напиши, что именно нужно запомнить.")
                continue

            save_memory("факт", content, importance=5)
            refresh_memory()

            print("\nNEXUS: Сохранил в долговременную память.")
            continue

        # Просмотр памяти
        if user_text.lower() == "/memory":
            memories = get_memories()

            if not memories:
                print("\nNEXUS: Моя память пока пуста.")
            else:
                print("\nNEXUS: Вот что я помню:")
                for memory_id, category, content in memories:
                    print(f"[{memory_id}] [{category}] {content}")

            continue

        messages.append({
            "role": "user",
            "content": user_text
        })

        # Автоматический анализ памяти
        memories_to_save = analyze_memory(user_text)

        memory_changed = False
        existing_memories = get_memories()

        existing_contents = {
            content.strip().lower()
            for _, _, content in existing_memories
        }

        for memory in memories_to_save:
            if not isinstance(memory, dict):
                continue

            category = memory.get("category", "факт")
            content = memory.get("content", "")
            importance = memory.get("importance", 3)

            if not isinstance(content, str) or not content.strip():
                continue

            if not isinstance(category, str):
                category = "факт"

            content = content.strip()[:500]
            category = category.strip()[:50] or "факт"

            if content.lower() in existing_contents:
                continue

            try:
                importance = int(importance)
            except (ValueError, TypeError):
                importance = 3

            importance = max(1, min(5, importance))

            save_memory(
                category,
                content,
                importance=importance
            )

            existing_contents.add(content.lower())
            memory_changed = True

        if memory_changed:
            refresh_memory()
            print("\nNEXUS: Сохранил полезную информацию в память.")
# Ответ пользователю с поддержкой инструментов
        assistant_busy.set()

        try:
            response = ollama.chat(
                model=MODEL,
                messages=messages,
                tools=tools
            )

            # Обрабатываем вызовы инструментов
            tool_rounds = 0

            while response.message.tool_calls and tool_rounds < 5:
                messages.append(response.message)

                for call in response.message.tool_calls:
                    name = call.function.name
                    arguments = call.function.arguments

                    print(f"\nNEXUS: Использую инструмент {name}...")

                    if name in available_functions:
                        try:
                            result = available_functions[name](**arguments)
                        except Exception as error:
                            result = f"Ошибка выполнения инструмента: {error}"
                    else:
                        result = "Неизвестный инструмент."

                    messages.append({
                        "role": "tool",
                        "tool_name": name,
                        "content": str(result)
                    })

                tool_rounds += 1

                # Проверяем запрос на мягкую остановку
                if stop_requested.is_set():
                    messages.append({
                        "role": "system",
                        "content": (
                            "Пользователь запросил остановку. "
                            "Заверши текущую работу и сообщи, что остановлен."
                        )
                    })

                    response = ollama.chat(
                        model=MODEL,
                        messages=messages
                    )
                    break

                response = ollama.chat(
                    model=MODEL,
                    messages=messages,
                    tools=tools
                )

            answer = response.message.content

            messages.append({
                "role": "assistant",
                "content": answer
            })

            print("\nNEXUS:", answer)

        finally:
            assistant_busy.clear()
            stop_requested.clear()

    except KeyboardInterrupt:
        print("\n\nNEXUS: Завершение работы.")
        break

    except Exception as error:
        print("\nОшибка:", error)
        break
