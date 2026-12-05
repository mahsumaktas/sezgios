import io
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from deneyler.cpu_odunc import simulate


KOK = Path(__file__).resolve().parents[1]
MANIFEST = KOK / "crates/scheduler/Cargo.toml"
ALANLAR = ("dilim", "ayrilan", "calisan", "is", "bekleme")


class RustPolitikaTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cargo = shutil.which("cargo")
        if cargo is None:
            raise RuntimeError("Rust politika testi için Cargo ve Rust derleyicisi gerekiyor.")
        hedef = tempfile.TemporaryDirectory()
        cls.addClassCleanup(hedef.cleanup)
        subprocess.run(
            [cargo, "build", "--offline", "--locked", "--manifest-path", str(MANIFEST),
             "--example", "check_trace"],
            cwd=KOK, env={**os.environ, "CARGO_TARGET_DIR": hedef.name},
            check=True, timeout=120,
        )
        cls.program = Path(hedef.name) / "debug/examples" / ("check_trace.exe" if os.name == "nt" else "check_trace")

    def test_her_dilim_python_ile_eslesir(self):
        ornekler = list(itertools.product(range(5), repeat=2))
        ornekler.extend([(5, 3), (12, 1), (1, 12)])
        for politika in ("sabit", "odunc"):
            for a_sayi, b_sayi in ornekler:
                with self.subTest(politika=politika, a=a_sayi, b=b_sayi):
                    kuyruklar = {
                        "A": [f"A{i + 1}" for i in range(a_sayi)],
                        "B": [f"B{i + 1}" for i in range(b_sayi)],
                    }
                    kayit = io.StringIO()
                    simulate(politika, kuyruklar, kayit)
                    beklenen = []
                    for satir in kayit.getvalue().splitlines():
                        karar = json.loads(satir)
                        beklenen.append([
                            "-" if karar[alan] is None else str(karar[alan])
                            for alan in ALANLAR
                        ])
                    islem = subprocess.run(
                        [self.program, politika, str(a_sayi), str(b_sayi)],
                        capture_output=True, text=True, timeout=5,
                    )
                    self.assertEqual(islem.returncode, 0, islem.stderr)
                    alinan = [satir.split("\t") for satir in islem.stdout.splitlines()]
                    self.assertEqual(alinan, beklenen)
