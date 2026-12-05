import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from deneyler.cpu_odunc import choose_queue


KOK = Path(__file__).resolve().parents[1]
SIRA = ("A", "A", "B")


class OduncTesti(unittest.TestCase):
    def test_politika_dosyasiz_karar_verir_kuyruga_dokunmaz(self):
        queues = {"A": (), "B": ("B1", "B2")}
        self.assertIsNone(choose_queue("sabit", "A", queues)[0])
        self.assertEqual(choose_queue("odunc", "A", queues)[0], "B")
        self.assertEqual(choose_queue("sabit", "B", queues)[0], "B")
        self.assertEqual(queues, {"A": (), "B": ("B1", "B2")})

    def setUp(self):
        alan = tempfile.TemporaryDirectory()
        self.addCleanup(alan.cleanup)
        self.dizin = Path(alan.name)
        self.cikti = self.dizin / "ciktilar"
        self.cikti.mkdir()

    def deney(self, girdi, betik="cpu_odunc", kod=0):
        yol = self.dizin / "girdi.json"
        yol.write_text(json.dumps(girdi), encoding="utf-8")
        kosu = subprocess.run(
            [sys.executable, "-I", str(KOK / "deneyler" / (betik + ".py")), str(yol)],
            cwd=self.dizin, capture_output=True, text=True, timeout=5)
        self.assertEqual(kosu.returncode, kod, kosu.stderr)
        sonuc = json.loads((self.cikti / "sonuc.json").read_text())
        kararlar = [json.loads(s) for s in (self.cikti / "kararlar.jsonl").read_text().splitlines()]
        return sonuc, kararlar, kosu.stderr

    def test_eski_deneyle_bire_bir(self):
        girdi = json.loads((KOK / "girdiler/ornek.json").read_text())
        eski, eski_adimlar, _ = self.deney(girdi, "sabit_cpu")
        yeni, adimlar, _ = self.deney(girdi)
        sabit = [a for a in adimlar if a["politika"] == "sabit"]
        self.assertEqual({k: yeni["sabit"][k] for k in eski}, eski)
        self.assertEqual([(a["dilim"], a["ayrilan"], a["is"]) for a in sabit],
                         [(a["dilim"], a["kuyruk"], a["is"]) for a in eski_adimlar])
        self.assertEqual((yeni["sabit"]["toplam_bekleme"], yeni["odunc"]["toplam_bekleme"]), (29, 28))
        self.assertEqual([(a["politika"], a["bekleme"]) for a in adimlar if a["is"] == "B3"],
                         [("sabit", 8), ("odunc", 7)])

    def test_bos_dilimde_diger_kuyruktaki_isi_aciklar(self):
        girdi = json.loads((KOK / "girdiler/ornek.json").read_text())
        _, adimlar, _ = self.deney(girdi)
        bos, = [a for a in adimlar if a["politika"] == "sabit" and a["is"] is None]
        self.assertEqual((bos["dilim"], bos["ayrilan"]), (8, "A"))
        self.assertIn("B kuyruğundaki iş bekliyor", bos["neden"])

    def test_farkli_kuyruk_uzunluklari(self):
        # Sabit sıranın bağımsız hesabı. A işleri 1,2,4,5,... ve B işleri 3,6,9,... dilimdedir.
        for a_sayi, b_sayi in [(0, 0), (0, 4), (4, 0), (4, 2), (7, 2), (1, 5)]:
            with self.subTest(a=a_sayi, b=b_sayi):
                a = [f"A{i}" for i in range(a_sayi)]
                b = [f"B{i}" for i in range(b_sayi)]
                yerler = sorted([(1 + 3 * (i // 2) + i % 2, is_) for i, is_ in enumerate(a)]
                                + [(3 * (i + 1), is_) for i, is_ in enumerate(b)])
                bitis = yerler[-1][0] if yerler else 0
                n = len(a) + len(b)
                beklenen = {"dilim": bitis, "bos_dilim": bitis - n, "tamamlanan": [is_ for _, is_ in yerler]}
                sonuc, adimlar, _ = self.deney({"kuyruklar": {"A": a, "B": b}, "beklenen": beklenen})
                self.assertEqual(sonuc["sabit"]["toplam_bekleme"], sum(d - 1 for d, _ in yerler))
                odunc = sonuc["odunc"]
                self.assertEqual((odunc["dilim"], odunc["bos_dilim"], odunc["toplam_bekleme"]),
                                 (n, 0, n * (n - 1) // 2))
                adim = [k for k in adimlar if k["politika"] == "odunc"]
                self.assertEqual([k["is"] for k in adim], odunc["tamamlanan"])
                kalan = {"A": list(a), "B": list(b)}
                for i, k in enumerate(adim):
                    sahip = SIRA[i % 3]
                    isleyen = sahip if kalan[sahip] else ("B" if sahip == "A" else "A")
                    self.assertEqual((k["dilim"], k["ayrilan"], k["calisan"], k["is"], k["bekleme"]),
                                     (i + 1, sahip, isleyen, kalan[isleyen].pop(0), i))
                    self.assertTrue(k["neden"])
                self.assertEqual(kalan, {"A": [], "B": []})

    def test_yanlis_beklenti(self):
        girdi = json.loads((KOK / "girdiler/kasitli-hata.json").read_text())
        _, _, hata = self.deney(girdi, kod=1)
        self.assertTrue(hata.strip())
