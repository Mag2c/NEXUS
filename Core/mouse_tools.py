"""Безопасное локальное управление мышью через Windows API."""

import ctypes
from ctypes import wintypes
import threading

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_enabled = False
_lock = threading.Lock()

_user32.GetSystemMetrics.argtypes = [ctypes.c_int]
_user32.GetSystemMetrics.restype = ctypes.c_int
_user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
_user32.GetCursorPos.restype = wintypes.BOOL
_user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
_user32.SetCursorPos.restype = wintypes.BOOL
_user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]

def enable_mouse():
    global _enabled
    with _lock:
        _enabled = True
    return "Управление мышью включено."

def disable_mouse():
    global _enabled
    with _lock:
        _enabled = False
    return "Управление мышью выключено."

def _require_enabled():
    if not _enabled:
        raise PermissionError("Управление мышью выключено. Сначала включите его командой /mouse on.")

def screen_size():
    width, height = _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)
    if width <= 0 or height <= 0:
        raise OSError("Не удалось определить размер экрана.")
    return f"Основной экран: {width}x{height} пикселей."

def move_mouse(x, y):
    _require_enabled()
    if type(x) is not int or type(y) is not int:
        raise ValueError("Координаты должны быть целыми числами.")
    width, height = _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Координаты вне экрана {width}x{height}.")
    if not _user32.SetCursorPos(x, y):
        raise ctypes.WinError(ctypes.get_last_error())
    return f"Курсор перемещён в ({x}, {y})."

def move_relative(dx, dy):
    _require_enabled()
    if type(dx) is not int or type(dy) is not int or abs(dx) > 2000 or abs(dy) > 2000:
        raise ValueError("Смещение должно быть целым числом в диапазоне ±2000 пикселей.")
    point = wintypes.POINT()
    if not _user32.GetCursorPos(ctypes.byref(point)):
        raise ctypes.WinError(ctypes.get_last_error())
    width, height = _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)
    return move_mouse(max(0, min(width - 1, point.x + dx)), max(0, min(height - 1, point.y + dy)))

def click_mouse(button="left", double=False):
    _require_enabled()
    if button not in ("left", "right") or type(double) is not bool:
        raise ValueError("button: left/right; double: true/false.")
    down, up = ((2, 4) if button == "right" else (0x02, 0x04))
    if button == "left": down, up = 0x02, 0x04
    else: down, up = 0x08, 0x10
    count = 2 if double else 1
    for _ in range(count):
        _user32.mouse_event(down, 0, 0, 0, 0)
        _user32.mouse_event(up, 0, 0, 0, 0)
    return f"Выполнен {'двойной ' if double else ''}щелчок {button} кнопкой."

def scroll_mouse(direction, clicks=1):
    _require_enabled()
    if direction not in ("up", "down") or type(clicks) is not int or not 1 <= clicks <= 10:
        raise ValueError("direction: up/down; clicks: целое число от 1 до 10.")
    _user32.mouse_event(0x0800, 0, 0, (120 if direction == "up" else -120) * clicks, 0)
    return f"Колесо прокручено: {direction}, {clicks}."
