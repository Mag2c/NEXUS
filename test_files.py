from Core.file_tools import list_files, read_file

print("=== СОДЕРЖИМОЕ NEXUS ===")
print(list_files("."))

print("\n=== СОДЕРЖИМОЕ CORE ===")
print(list_files("Core"))

print("\n=== ЧТЕНИЕ MAIN.PY ===")
print(read_file("Core/main.py")[:1000])
