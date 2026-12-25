import argparse
import getpass
import json
import os
from pathlib import Path
import re
import tempfile

from teacher_auth import hash_password


def teachers_file() -> Path:
    return Path(
        os.environ.get("TEACHERS_FILE", Path(__file__).with_name("teachers.json"))
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Add a teacher account for the Mergington activities app."
    )
    parser.add_argument("username", help="Teacher username")
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", args.username):
        parser.error("Username must use only letters, digits, dots, underscores, or hyphens.")

    password = getpass.getpass("Teacher password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12:
        parser.error("Password must be at least 12 characters.")
    if password != confirmation:
        parser.error("Passwords do not match.")

    path = teachers_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            parser.error(f"Unable to read {path}: {error}")
    else:
        data = {"teachers": {}}

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, dict):
        parser.error(f"{path} must contain a JSON object named 'teachers'.")
    if args.username in teachers:
        parser.error(f"Teacher account {args.username!r} already exists.")

    teachers[args.username] = hash_password(password)
    file_descriptor, temporary_path = tempfile.mkstemp(
        prefix=".teachers-",
        dir=path.parent,
        text=True,
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as teacher_file:
            json.dump(data, teacher_file, indent=2)
            teacher_file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)

    print(f"Added teacher account {args.username!r} to {path}.")


if __name__ == "__main__":
    main()
