from pathlib import Path

# Корневая папка проекта NEXUS
PROJECT_ROOT = Path(r"D:\NEXUS").resolve()


def get_safe_path(path):
    """Проверяет, что путь находится внутри проекта."""

    target = (PROJECT_ROOT / path).resolve()

    if not target.is_relative_to(PROJECT_ROOT):
        raise PermissionError("Доступ за пределами NEXUS запрещён.")

    return target


def list_files(path="."):
    """Показывает содержимое папки."""

    target = get_safe_path(path)

    if not target.exists():
        return "Папка не найдена."

    if not target.is_dir():
        return "Указанный путь не является папкой."

    result = []

    for item in sorted(target.iterdir()):
        kind = "ПАПКА" if item.is_dir() else "ФАЙЛ"
        result.append(f"[{kind}] {item.name}")

    return "\n".join(result) if result else "Папка пуста."


def read_file(path):
    """Читает текстовый файл внутри проекта."""

    target = get_safe_path(path)

    if not target.exists() or not target.is_file():
        return "Файл не найден."

    if target.stat().st_size > 1_000_000:
        return "Файл слишком большой для чтения."

    try:
        return target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "Не удалось прочитать файл в кодировке UTF-8."

def write_file(path, content):
    """Создаёт новый текстовый файл внутри проекта NEXUS."""

    target = get_safe_path(path)

    if target.exists():
        return "Ошибка: файл уже существует. Перезапись запрещена."

    if not target.parent.exists():
        return "Ошибка: указанная папка не существует."

    if len(content.encode("utf-8")) > 1_000_000:
        return "Ошибка: содержимое слишком большое."

    try:
        target.write_text(content, encoding="utf-8")
        return f"Файл успешно создан: {target}"
    except Exception as error:
        return f"Ошибка создания файла: {error}"

from datetime import datetime
import shutil


def edit_file(path, old_text, new_text):
    """Редактирует файл с созданием резервной копии."""

    target = get_safe_path(path)

    if not target.exists() or not target.is_file():
        return "Ошибка: файл не найден."

    if target.stat().st_size > 1_000_000:
        return "Ошибка: файл слишком большой."

    try:
        content = target.read_text(encoding="utf-8")

        if old_text not in content:
            return "Ошибка: исходный текст не найден."

        if content.count(old_text) > 1:
            return "Ошибка: найдено несколько совпадений."

        backup_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = target.with_name(
            target.name + f".{backup_time}.bak"
        )

        shutil.copy2(target, backup)

        updated_content = content.replace(
            old_text, new_text, 1
        )

        target.write_text(updated_content, encoding="utf-8")

        return f"Файл успешно изменён. Резервная копия: {backup.name}"

    except Exception as error:
        return f"Ошибка редактирования: {error}"
