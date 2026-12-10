from os import listdir, getenv, path, mkdir, symlink, chdir, unlink
from shutil import rmtree
from pathlib import Path
from colorama import Fore
from ctypes import windll
from typing import Literal
from json import load, dump, decoder
import sys

# Set the working directory
if getattr(sys, "frozen", False):
    chdir(Path(sys.executable).resolve().parent)
else:
    chdir(path.dirname(path.abspath(__file__)))

# Static config if the config file does not exist
CONFIG_DEAFULT = {
    "verbose": False,
    "silent": False,
    "generate_batch": False,
    "no_batch_warn": False,
    "ignore_folders": [".conda", "shortcuts", ".vscode", ".venv"],
}

CONFIG = CONFIG_DEAFULT.copy()


def init_config() -> None:

    global CONFIG

    config_file = Path("shortcuts/.config/config.json")
    config_file.parent.mkdir(parents=True, exist_ok=True)

    # If config file doesn't exist, create it
    if not config_file.exists():
        with config_file.open("w") as f:
            dump(CONFIG_DEAFULT, f, indent=4)
            CONFIG = CONFIG_DEAFULT.copy()
    else:
        # Else, load it
        with config_file.open("r") as f:
            try:
                # Update to allow partial configs
                CONFIG.update(load(f))
            except decoder.JSONDecodeError as e:
                CONFIG = CONFIG_DEAFULT.copy()
                log(f"Malformed config, falling back to defult. {e}", "warn")

    # Update CONFIG based on args
    args = []
    for i in sys.argv[1:]:
        # If an arg starts with -, interpret each character as an arg
        if i.startswith("-") and not i.startswith("--"):
            args.extend(i.lstrip("-"))
        else:
            args.append(i.lstrip("-").lstrip("/"))

    for i in args:
    
        if i in ("v", "verbose"):
            CONFIG["verbose"] = True
        elif i in ("s", "silent"):
            CONFIG["silent"] = True
        elif i in ("b", "generate-batch"):
            CONFIG["generate_batch"] = True
        elif i == "no-batch-warn":
            CONFIG["no_batch_warn"] = True
        elif i in ("regen-config-file", "r"):
            unlink("shortcuts/.config/config.json")
            CONFIG = CONFIG_DEAFULT.copy()
            return None
        elif i in ("h", "help", "?"):
            print(""" 
    -h --help /?             : Show usage instructions
    -v --verbose /v          : Show detailed logs
    -s --silent /s           : Completely omit logs
    -b --generate-batch /b   : Generate batch files instead of symlinks
    --no-batch-warn          : Disable the warning shown when using the -b option
    --regen-config-file -r /r     : Resets the config file to defult
    """)
            sys.exit(0)
        else:
            log(f'Unrecognised flag "{i}"', "warn")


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


def clean_shortcuts_directory() -> None:
    
    if not path.exists("shortcuts"):
        return None

    try:
        # Delete all files in shortcuts
        for i in listdir("shortcuts"):
            if path.isdir(f"shortcuts/{i}"):
                continue
            unlink(f"shortcuts/{i}")
        Path("shortcuts").mkdir(exist_ok=True)

    except Exception as e:
        log(str(e), "error")


clean_shortcuts_directory()
init_config()
valid_filetypes = getenv("PATHEXT").split(";")  # type: ignore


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
            sys.exit(1)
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
            sys.exit(0)


# Run make shortcut on every folder in the bin folder
try:
    file_count = 0
    for folder in listdir():
        if path.isdir(folder) and not folder in CONFIG["ignore_folders"]:
            log(f"Scanning {folder}" , "info")
            make_shortcut(folder)

    if CONFIG["generate_batch"]:
        log(f"Generated {file_count} batch shortcuts")
    else:
        log(f"Generated {file_count} shortcuts")
except Exception as e:
    log(str(e), "error")