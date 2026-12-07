from os import listdir, getenv, path, mkdir, symlink, chdir, unlink
from shutil import rmtree
from colorama import Fore
from ctypes import windll
from sys import argv
from typing import Literal


CONFIG = {
    "verbose": False,
    "silent": False,
    "generate_batch": False,
    "no_batch_warn": False,
    "ignore": [".conda","shortcuts",".vscode",".venv"]
}

def get_args() -> dict:

    args = []
    for i in argv[1:]:
        if i.startswith("-") and not i.startswith("--"):
            args.extend(i.lstrip("-"))
        else:
            args.append(i.lstrip("-").lstrip("/"))

    config = CONFIG

    for i in args:
        if i in ("v", "verbose"):
            CONFIG["verbose"] = True
        elif i in ("s", "silent"):
            CONFIG["silent"] = True
        elif i in ("b", "generate-batch"):
            CONFIG["generate_batch"] = True
        elif i == "no-batch-warn":
            CONFIG["no_batch_warn"] = True
        elif i in ("h", "help", "?"):
            print(""" 
    -h --help /?             : Show usage instructions
    -v --verbose /v          : Show detailed logs
    -s --silent /s           : Completely omit logs
    -b --generate-batch /b   : Generate batch files instead of symlinks
    --no-batch-warn          : Disable the warning shown when using the -b option
    """)
            quit()
        else:
            log(f'Unrecognised flag "{i}"', "warn")

    return CONFIG


def log(log: str, warn_type: Literal["info", "warn", "error", "bare"] = "bare") -> None:
    
    if CONFIG["silent"]:
        return None
    if warn_type == "info" and not CONFIG["verbose"]:
        return None

    if warn_type == "info":
        colour = Fore.GREEN
    elif warn_type == "warn":
        colour = Fore.YELLOW
    elif warn_type == "error":
        colour = Fore.RED
    else:
        print(log)
        return None

    print(f"{colour}[{warn_type.upper()}] {log}{Fore.RESET}")


chdir(path.dirname(path.abspath(__file__)))
CONFIG = get_args()
valid_filetypes = getenv("PATHEXT").split(";")  # type: ignore

# Clean the shortcuts folder
try:
    rmtree("shortcuts", ignore_errors=True)
    mkdir("shortcuts")
except Exception as e:
    log(str(e), "error")

# Check if it is possible to create symlinks (if -b is not used)
if not CONFIG["generate_batch"]:
    try:
        symlink("C:/Windows/System32/cmd.exe", "shortcuts/cmd.exe")
        unlink("shortcuts/cmd.exe")
    except OSError as e:
        if e.winerror == 1314:
            log(
                "Could not create test symlink, administrator may be required",
                "error",
            )
            quit()
        raise


def make_shortcut(folder: str) -> None:

    global file_count

    for file in listdir(folder):

        # Check if file can be autorun
        if not any(file.lower().endswith(i.lower()) for i in valid_filetypes):
            continue

        # Check for duplicates
        if path.lexists(f"shortcuts/{file}") or path.exists(
            f"shortcuts/{path.splitext(path.basename(file))[0]}.bat"
        ):
            log(f"Duplicate shortcut: {folder}\\{file}", "error")
            continue

        # Make the shortcut
        try:
            if CONFIG["generate_batch"]:
                with open(
                    f"shortcuts/{path.splitext(path.basename(file))[0]}.bat", "w"
                ) as f:
                    f.write(f'@echo off \n"%~dp0..\\{folder}\\{file}" %*')
            else:
                symlink(f"{folder}\\{file}", f"shortcuts\\{file}")

            file_count += 1
            log(f"Created shortcut for: {folder}/{file}", "info")
        except Exception as e:
            log(f"Cannot create: {folder}/{file}, {e}", "error")


# Prompt user about batch files and stuff idk
if CONFIG["generate_batch"]:
    if not CONFIG["silent"] and not CONFIG["no_batch_warn"]:
        agreed = input(
            "Generating batch files is not recommended as some command syntax may behave unexpectedly, continue? (y/N) "
        )
        if not agreed.lower().startswith("y"):
            quit()


# Run make shortcut on every folder in the bin folder
try:
    file_count = 0
    for folder in listdir():
        if path.isdir(folder) and not folder in CONFIG["ignore"]:
            make_shortcut(folder)

    if CONFIG["generate_batch"]:
        log(f"Generated {file_count} batch shortcuts")
    else:
        log(f"Generated {file_count} shortcuts")
except Exception as e:
    log(str(e), "error")
