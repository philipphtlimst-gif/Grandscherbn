import subprocess
import json


def run(script: str) -> str:
    """Run an AppleScript and return stdout."""
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"AppleScript Fehler: {result.stderr.strip()}")
    return result.stdout.strip()


def run_file(path: str) -> str:
    result = subprocess.run(
        ["osascript", path],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(f"AppleScript Fehler: {result.stderr.strip()}")
    return result.stdout.strip()
