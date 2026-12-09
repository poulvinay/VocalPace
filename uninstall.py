#!/usr/bin/env python3
"""Remove the current user's VocalPace installation."""

import argparse
import os
import shutil
import sys
from pathlib import Path


APP_NAME = "VocalPace"


def installation_paths():
    home = Path.home()
    if sys.platform == "win32":
        local_app_data = Path(os.environ.get("LOCALAPPDATA", home))
        roaming = Path(os.environ.get("APPDATA", home))
        return [
            local_app_data / "Programs" / APP_NAME,
            roaming / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{APP_NAME}.lnk",
        ]
    if sys.platform == "darwin":
        return [home / "Applications" / f"{APP_NAME}.app"]
    if sys.platform.startswith("linux"):
        return [
            home / ".local" / "opt" / APP_NAME,
            home / ".local" / "share" / "applications" / "vocalpace.desktop",
            home / ".local" / "share" / "icons" / "hicolor" / "32x32" / "apps" / "vocalpace.png",
        ]
    raise RuntimeError(f"Unsupported operating system: {sys.platform}")


def remove_path(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    else:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Uninstall VocalPace for the current user.")
    parser.add_argument("--yes", action="store_true", help="Skip the confirmation prompt")
    args = parser.parse_args()

    paths = installation_paths()
    existing = [path for path in paths if path.exists() or path.is_symlink()]
    if not existing:
        print("VocalPace is not installed for this user.")
        return

    print("The following VocalPace files will be removed:")
    for path in existing:
        print(f"  {path}")
    if not args.yes:
        try:
            answer = input("Continue? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in {"y", "yes"}:
            print("Uninstall cancelled.")
            return

    for path in existing:
        try:
            if remove_path(path):
                print(f"Removed {path}")
        except OSError as error:
            print(f"Could not remove {path}: {error}", file=sys.stderr)
    print("VocalPace uninstall finished.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
