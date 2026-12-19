"""Hold one Windows lock across the complete build-deals workflow."""
import msvcrt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).resolve().parent / "@downloads" / "build-deals.lock"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("run-build-deals.bat", "run-build-deals-codex.bat"):
        return 2
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with LOCK.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("A build-deals run is already in progress; this launch was skipped.", flush=True)
            return 1
        try:
            return subprocess.call(["cmd.exe", "/d", "/c", str(Path(__file__).parent / sys.argv[1]), "--guarded"], cwd=ROOT)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    sys.exit(main())
