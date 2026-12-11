"""Run first-time setup in the test VM and check curl's temporary workspace."""

from pathlib import Path
import runpy
import shutil
import stat
import sys


downloads = []


def check_curl(event, args):
    if event == "subprocess.Popen" and args[0] == "curl":
        argv = args[1]
        directory = Path(argv[argv.index("--output") + 1]).parent
        assert directory.parent == Path("/tmp"), f"curl cannot create downloads in {directory}"
        assert stat.S_IMODE(directory.stat().st_mode) == 0o700
        downloads.append(directory)


sys.addaudithook(check_curl)
sys.argv = [shutil.which("canon-linux-ufrii"), "setup"]
runpy.run_path(sys.argv[0], run_name="__main__")
assert downloads and all(not directory.exists() for directory in downloads)
