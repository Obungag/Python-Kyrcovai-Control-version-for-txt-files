import argparse
import difflib
import hashlib
import json
import os
import shutil
from datetime import datetime

VCS_DIR = ".myvcs"
OBJECTS_DIR = os.path.join(VCS_DIR, "objects")
INDEX_FILE = os.path.join(VCS_DIR, "index.json")
COMMITS_FILE = os.path.join(VCS_DIR, "commits.json")
HEAD_FILE = os.path.join(VCS_DIR, "HEAD")


def get_file_hash(filepath):
    """Вычисляет SHA-256 хеш содержимого файла."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        hasher.update(f.read())
    return hasher.hexdigest()


def init():
    """Инициализирует новый репозиторий."""
    if os.path.exists(VCS_DIR):
        print("Репозиторий уже инициализирован.")
        return
    os.makedirs(OBJECTS_DIR)
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f)
    with open(COMMITS_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)
    with open(HEAD_FILE, "w", encoding="utf-8") as f:
        f.write("")
    print(f"Пустой репозиторий инициализирован в {os.path.abspath(VCS_DIR)}")


def add(filepath):
    """Добавляет файл в индекс (Staging Area)."""
    if not os.path.exists(VCS_DIR):
        print("Ошибка: репозиторий не найден. Выполните 'init'.")
        return
    if not os.path.isfile(filepath):
        print(f"Ошибка: файл '{filepath}' не найден.")
        return

    file_hash = get_file_hash(filepath)
    object_path = os.path.join(OBJECTS_DIR, file_hash)

    # Сохраняем копию файла в хранилище объектов, если её там ещё нет
    if not os.path.exists(object_path):
        shutil.copy2(filepath, object_path)

    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        index = json.load(f)

    index[filepath] = file_hash

    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=4, ensure_ascii=False)

    print(f"Файл '{filepath}' добавлен в индекс.")


def commit(message):
    """Фиксирует изменения из индекса в новый коммит."""
    if not os.path.exists(VCS_DIR):
        print("Ошибка: репозиторий не найден.")
        return

    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        index = json.load(f)

    if not index:
        print("Нечего коммитить (индекс пуст).")
        return

    with open(COMMITS_FILE, "r", encoding="utf-8") as f:
        commits = json.load(f)

    commit_id = hashlib.sha256(
        f"{datetime.now().isoformat()}{message}".encode()
    ).hexdigest()[:12]

    new_commit = {
        "id": commit_id,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "message": message,
        "files": index.copy(),
    }

    commits.append(new_commit)

    with open(COMMITS_FILE, "w", encoding="utf-8") as f:
        json.dump(commits, f, indent=4, ensure_ascii=False)

    with open(HEAD_FILE, "w", encoding="utf-8") as f:
        f.write(commit_id)

    print(f"[{commit_id}] {message}")


def log():
    """Выводит историю коммитов."""
    if not os.path.exists(COMMITS_FILE):
        print("История пуста.")
        return

    with open(COMMITS_FILE, "r", encoding="utf-8") as f:
        commits = json.load(f)

    for c in reversed(commits):
        print(f"Коммит: {c['id']}")
        print(f"Дата:   {c['timestamp']}")
        print(f"Описание: {c['message']}\n")


def diff(filepath):
    """Показывает разницу между текущим файлом и его версией в последнем коммите."""
    with open(COMMITS_FILE, "r", encoding="utf-8") as f:
        commits = json.load(f)

    if not commits:
        print("Нет коммитов для сравнения.")
        return

    last_files = commits[-1]["files"]
    if filepath not in last_files:
        print(f"Файл '{filepath}' отсутствует в последнем коммите.")
        return

    old_hash = last_files[filepath]
    old_path = os.path.join(OBJECTS_DIR, old_hash)

    with open(old_path, "r", encoding="utf-8") as f:
        old_lines = f.readlines()

    with open(filepath, "r", encoding="utf-8") as f:
        new_lines = f.readlines()

    delta = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=f"{filepath} (коммит {commits[-1]['id']})",
        tofile=f"{filepath} (рабочая копия)",
    )
    print("".join(delta) or "Изменений нет.")


def checkout(commit_id):
    """Восстанавливает файлы из указанного коммита."""
    with open(COMMITS_FILE, "r", encoding="utf-8") as f:
        commits = json.load(f)

    target = next((c for c in commits if c["id"] == commit_id), None)
    if not target:
        print(f"Коммит '{commit_id}' не найден.")
        return

    for filepath, file_hash in target["files"].items():
        object_path = os.path.join(OBJECTS_DIR, file_hash)
        shutil.copy2(object_path, filepath)

    with open(HEAD_FILE, "w", encoding="utf-8") as f:
        f.write(commit_id)

    print(f"Рабочая директория переключена на коммит {commit_id}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Простая СКВ на Python")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init", help="Инициализировать репозиторий")

    add_p = subparsers.add_parser("add", help="Добавить файл в индекс")
    add_p.add_argument("file", help="Путь к файлу")

    commit_p = subparsers.add_parser("commit", help="Создать коммит")
    commit_p.add_argument("-m", "--message", required=True, help="Сообщение коммита")

    subparsers.add_parser("log", help="Показать историю коммитов")

    diff_p = subparsers.add_parser("diff", help="Показать изменения в файле")
    diff_p.add_argument("file", help="Путь к файлу")

    checkout_p = subparsers.add_parser("checkout", help="Переключиться на коммит")
    checkout_p.add_argument("commit_id", help="ID коммита")

    args = parser.parse_args()

    if args.command == "init":
        init()
    elif args.command == "add":
        add(args.file)
    elif args.command == "commit":
        commit(args.message)
    elif args.command == "log":
        log()
    elif args.command == "diff":
        diff(args.file)
    elif args.command == "checkout":
        checkout(args.commit_id)
    else:
        parser.print_help()
