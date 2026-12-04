import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


KOK = Path(__file__).resolve().parents[1]


class KayitTesti(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        shutil.copy(KOK / "kayit.py", self.kok)
        for ad in ["girdiler", "deneyler"]:
            shutil.copytree(KOK / ad, self.kok / ad)

    def komut(self, *arg, kod=0):
        islem = subprocess.run([sys.executable, "kayit.py", *arg], cwd=self.kok,
                               capture_output=True, text=True, timeout=15)
        self.assertEqual(islem.returncode, kod, islem.stdout + islem.stderr)
        return islem

    def yeni(self, girdi="ornek", kod=0):
        islem = self.komut("calistir", "deneyler/sabit_cpu.py", f"girdiler/{girdi}.json",
                           "--neden", "Kayıt davranışını sına", kod=kod)
        return self.kok / "kosular" / islem.stdout.strip()

    def test_basarili_kararlar(self):
        dizin = self.yeni()
        self.komut("dogrula", dizin.name)
        kararlar = [json.loads(s) for s in (dizin / "ciktilar/kararlar.jsonl").read_text().splitlines()]
        self.assertEqual([k["dilim"] for k in kararlar], list(range(1, 10)))
        self.assertTrue(all(k["neden"] for k in kararlar))
        self.assertEqual([k["dilim"] for k in kararlar if k["is"] is None], [8])
        self.assertIn("basarili", self.komut("listele").stdout)
        self.assertIn("Kayıt davranışını sına", self.komut("goster", dizin.name).stdout)

    def test_hata_ve_kaniti(self):
        dizin = self.yeni("kasitli-hata", kod=1)
        self.assertIn("hatali", self.komut("dogrula", dizin.name).stdout)
        self.assertTrue((dizin / "stdout.log").read_text().strip())
        self.assertIn("Beklenen", (dizin / "stderr.log").read_text())
        self.assertIn("Gerçek", (dizin / "stderr.log").read_text())

    def test_tekrar_eski_kaynagi_kullanir(self):
        dizin = self.yeni()
        (self.kok / "deneyler/sabit_cpu.py").write_text("raise SystemExit(17)")
        (self.kok / "girdiler/ornek.json").write_text("{}")
        yeni = dizin.parent / self.komut("tekrarla", dizin.name, "--neden", "Eski kodla tekrarla").stdout.strip()
        self.assertNotEqual(yeni, dizin)
        self.assertEqual(json.loads((yeni / "baslangic.json").read_text())["onceki"], dizin.name)
        for ad in ["ciktilar/kararlar.jsonl", "ciktilar/sonuc.json", "girdi.json", "deney.py"]:
            self.assertEqual((dizin / ad).read_bytes(), (yeni / ad).read_bytes())
        self.komut("dogrula", yeni.name)

    def test_degisiklik_eksik_ve_fazla_dosya(self):
        dizin = self.yeni()
        fazla = dizin / "ek.txt"
        fazla.touch()
        self.assertIn(fazla.name, self.komut("dogrula", dizin.name, kod=1).stderr)
        fazla.unlink()
        kaynak = dizin / "ciktilar/sonuc.json"
        kaynak.write_text("{}")
        self.assertIn(kaynak.name, self.komut("dogrula", dizin.name, kod=1).stderr)
        self.komut("tekrarla", dizin.name, "--neden", "Bozuk kayıt", kod=1)
        (dizin / "stdout.log").unlink()
        self.assertIn("eksik", self.komut("dogrula", dizin.name, kod=1).stderr)

    def test_son_ozeti_olmayan_kosu(self):
        dizin = self.yeni()
        (dizin / "ozet.json").unlink()
        self.assertIn("açık veya yarım", self.komut("listele").stdout)
        self.assertIn("deney_basladi", self.komut("goster", dizin.name).stdout)
        self.komut("dogrula", dizin.name, kod=1)

    def test_girdiyi_yazan_deneyin_asli_korunur(self):
        (self.kok / "deneyler/sabit_cpu.py").write_text(
            "from pathlib import Path\nimport sys\nPath(sys.argv[1]).write_text('degisti')\n")
        dizin = self.yeni()
        self.assertEqual((dizin / "girdi.json").read_bytes(), (self.kok / "girdiler/ornek.json").read_bytes())
        self.assertEqual((dizin / "calisma/girdi.json").read_text(), "degisti")
        self.komut("dogrula", dizin.name)
