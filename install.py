#!/usr/bin/env python3
"""Install the locally built VocalPace app for the current operating system."""

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
APP_NAME = "VocalPace"


def copy_voices(destination):
    source = ROOT / "voices"
    if not source.is_dir():
        raise FileNotFoundError(
            f"Voice models were not found at {source}. Download the Piper voices first."
        )
    target = destination / "voices"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def install_linux():
    executable = next((p for p in (DIST / "VocalPace", DIST / "app") if p.is_file()), None)
    if executable is None:
        raise FileNotFoundError("Linux build missing. Build it on Linux with PyInstaller first.")

    install_dir = Path.home() / ".local" / "opt" / APP_NAME
    install_dir.mkdir(parents=True, exist_ok=True)
    target_app = install_dir / APP_NAME
    shutil.copy2(executable, target_app)
    target_app.chmod(0o755)
    copy_voices(install_dir)

    icon_source = DIST / "VocalPace.png"
    if not icon_source.is_file():
        icon_source = ROOT / "icon" / "VocalPace.png"
    applications = Path.home() / ".local" / "share" / "applications"
    icon_dir = Path.home() / ".local" / "share" / "icons" / "hicolor" / "32x32" / "apps"
    applications.mkdir(parents=True, exist_ok=True)
    icon_dir.mkdir(parents=True, exist_ok=True)
    icon_target = icon_dir / "vocalpace.png"
    if icon_source.is_file():
        shutil.copy2(icon_source, icon_target)
        icon_line = f"Icon={icon_target}"
    else:
        icon_line = "Icon=audio-x-generic"

    desktop_file = applications / "vocalpace.desktop"
    desktop_file.write_text(
        "\n".join(
            (
                "[Desktop Entry]",
                "Version=1.0",
                "Type=Application",
                f"Name={APP_NAME}",
                "Comment=Local narration and text-to-speech studio",
                f"Exec={target_app}",
                icon_line,
                "Terminal=false",
                "Categories=AudioVideo;Audio;",
                "StartupNotify=true",
                "",
            )
        ),
        encoding="utf-8",
    )
    desktop_file.chmod(0o755)
    print(f"Installed VocalPace. Launch it from your applications menu or run: {target_app}")


def install_windows():
    executable = next((p for p in (DIST / "VocalPace.exe", DIST / "app.exe") if p.is_file()), None)
    if executable is None:
        raise FileNotFoundError("Windows build missing. Build it on Windows with PyInstaller first.")

    install_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Programs" / APP_NAME
    install_dir.mkdir(parents=True, exist_ok=True)
    target_app = install_dir / f"{APP_NAME}.exe"
    shutil.copy2(executable, target_app)
    copy_voices(install_dir)

    start_menu = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    start_menu.mkdir(parents=True, exist_ok=True)
    shortcut = start_menu / f"{APP_NAME}.lnk"
    ps_script = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:VOCALPACE_SHORTCUT);"
        "$s.TargetPath=$env:VOCALPACE_TARGET;"
        "$s.WorkingDirectory=$env:VOCALPACE_WORKDIR;"
        "$s.IconLocation=$env:VOCALPACE_TARGET;$s.Save()"
    )
    env = os.environ.copy()
    env["VOCALPACE_SHORTCUT"] = str(shortcut)
    env["VOCALPACE_TARGET"] = str(target_app)
    env["VOCALPACE_WORKDIR"] = str(install_dir)
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        env=env,
        check=True,
    )
    print(f"Installed VocalPace. Find it in the Start menu or run: {target_app}")


def _write_macos_app(executable, app_bundle):
    contents = app_bundle / "Contents"
    macos = contents / "MacOS"
    macos.mkdir(parents=True)
    target_app = macos / APP_NAME
    shutil.copy2(executable, target_app)
    target_app.chmod(0o755)
    info = {
        "CFBundleName": APP_NAME,
        "CFBundleDisplayName": APP_NAME,
        "CFBundleIdentifier": "local.vocalpace.app",
        "CFBundleExecutable": APP_NAME,
        "CFBundlePackageType": "APPL",
        "CFBundleVersion": "1.0",
        "LSMinimumSystemVersion": "10.13",
        "NSHighResolutionCapable": True,
    }
    with (contents / "Info.plist").open("wb") as plist_file:
        plistlib.dump(info, plist_file)
    copy_voices(macos)


def install_macos():
    app_bundle_source = next((p for p in (DIST / "VocalPace.app", DIST / "app.app") if p.is_dir()), None)
    app = Path.home() / "Applications" / f"{APP_NAME}.app"
    app.parent.mkdir(parents=True, exist_ok=True)
    if app.exists():
        shutil.rmtree(app)

    if app_bundle_source is not None:
        shutil.copytree(app_bundle_source, app)
        copy_voices(app / "Contents" / "MacOS")
    else:
        executable = next((p for p in (DIST / "VocalPace", DIST / "app") if p.is_file()), None)
        if executable is None:
            raise FileNotFoundError("macOS build missing. Build it on macOS with PyInstaller first.")
        _write_macos_app(executable, app)
    print(f"Installed VocalPace at {app}. Open it from Applications.")


def main():
    if sys.platform == "win32":
        install_windows()
    elif sys.platform == "darwin":
        install_macos()
    elif sys.platform.startswith("linux"):
        install_linux()
    else:
        raise RuntimeError(f"Unsupported operating system: {sys.platform}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print(f"Installation failed: {error}", file=sys.stderr)
        sys.exit(1)
