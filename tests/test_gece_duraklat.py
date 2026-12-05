import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from tools import gece, gece_duraklat


@unittest.skipUnless(sys.platform == "darwin", "Mac queue launcher")
class PauseControl(unittest.TestCase):
    def test_real_signal_and_resume_with_the_original_design(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            folder = root / ".sezgios/gece/ana"
            (root / "tools").mkdir()
            (root / "gece/kabul").mkdir(parents=True)
            task = {"id":"one", "files":["boot/one.rs"], "context":[],
                    "probe":"gece/kabul/one.rs", "title_tr":"Bir", "title_en":"One",
                    "accept_tr":"Örnek", "accept_en":"Example"}
            (root / "gece/plan.json").write_text(json.dumps({"tasks":[task]}))
            (root / task["probe"]).write_text("test input")
            for name in ("MAP.md", "MAP.en.md"):
                (root / name).write_text("| A | B |\n|---|---|\n")
            # Use the actual CLI, locking, checkpoint and commit paths with
            # a controllable developer instead of loading a production model.
            script = f"""import sys, signal, time
from pathlib import Path
sys.path.insert(0, {str(gece.ROOT)!r})
from tools import gece
gece.ROOT = Path.cwd()
gece.check_private_lock = lambda: None
drive = gece.drive
def model(role, task, work, handoff, logs):
    if role == 'mimar': return 'preserved design'
    if role == 'gelistirici':
        while not (gece.ROOT / 'resume').exists(): time.sleep(0.05)
        (work / 'boot').mkdir(exist_ok=True)
        (work / task['files'][0]).write_text('pub fn one() {{}}\\n')
        return 'written'
    return 'ACCEPT\\nreviewed'
gece.drive = lambda *a, **kw: drive(*a, **kw, model=model, check=lambda *args:(True,'gate'))
signal.signal(signal.SIGTERM, signal.default_int_handler)
sys.exit(gece.main())
"""
            (root / "tools/gece.py").write_text(script)
            for command in (("init","-q"),("add","."),("commit","-qm","fixture")):
                gece.git(root, *command)
            args = [sys.executable, "-I", "-B", "-u", "tools/gece.py", "--onceki"]
            with subprocess.Popen(args, cwd=root, stdout=subprocess.DEVNULL) as child:
                try:
                    end = time.monotonic() + 12
                    while time.monotonic() < end:
                        state = gece_duraklat.checkpoint(folder)
                        if state.get("tasks", {}).get("one", {}).get("stage") == "develop":
                            break
                        time.sleep(0.05)
                    else:
                        self.fail("developer did not start")
                    self.assertEqual(gece_duraklat.pause(root, folder), 0)
                    self.assertEqual(child.wait(timeout=5), 0)
                finally:
                    if child.poll() is None:
                        child.terminate()
            state = gece_duraklat.checkpoint(folder)
            self.assertEqual(state["status"], "paused")
            self.assertEqual(state["tasks"]["one"]["design"], "preserved design")
            self.assertEqual(gece_duraklat.pause(root, folder), 0)
            (root / "resume").touch()
            subprocess.run(args, cwd=root, timeout=15, check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(gece_duraklat.checkpoint(folder)["status"], "complete")
            events = [json.loads(x)["event"] for x in (folder / "olaylar.jsonl").read_text().splitlines()]
            self.assertEqual(events.count("mimar"), 1)
            self.assertEqual(events.count("kabul"), 1)
