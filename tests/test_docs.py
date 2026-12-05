import os
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


KOK = Path(__file__).resolve().parents[1]
URETILEN_DIZINLER = {"kosular", "ciktilar", "__pycache__", "build", "dist", "target", "node_modules"}
BAGLANTI = re.compile(r'(?<!!)\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+"[^"\n]*")?\s*\)')


def yerel_hedefler(belge):
    metin = belge.read_text(encoding="utf-8")
    metin = re.sub(r'^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$', '', metin,
                   flags=re.MULTILINE | re.DOTALL)
    metin = re.sub(r'(`+)[^\n]*?\1', '', metin)
    for acili, normal in BAGLANTI.findall(metin):
        adres = urlsplit(acili or normal)
        if adres.path and not (adres.scheme or adres.netloc or adres.path.startswith('/')):
            yield (belge.parent / unquote(adres.path)).resolve()


# GitHub ana sayfası olduğu için kök README tek istisnadır: İngilizcesi README.md, Türkçesi README.tr.md.
KOK_INGILIZCE, KOK_TURKCE = KOK / "README.md", KOK / "README.tr.md"


def es_belge(belge):
    if belge == KOK_INGILIZCE:
        return KOK_TURKCE
    if belge == KOK_TURKCE:
        return KOK_INGILIZCE
    if belge.name.endswith(".en.md"):
        return belge.with_suffix('').with_suffix('.md')
    return belge.with_suffix('.en.md')


def ingilizce_mi(belge):
    return belge == KOK_INGILIZCE or (belge.name.endswith(".en.md") and belge != KOK_TURKCE)


class BelgeTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            liste = subprocess.check_output(
                ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
                cwd=KOK, stderr=subprocess.DEVNULL)
            yollar = [Path(os.fsdecode(ad)) for ad in liste.split(b'\0') if ad]
        except (FileNotFoundError, subprocess.CalledProcessError):
            # Kaynak arşivinden, Git metaverisi veya komutu olmadan da çalıştırılabilir.
            yollar = []
            for dizin, altlar, dosyalar in os.walk(KOK):
                altlar[:] = [ad for ad in altlar if ad not in URETILEN_DIZINLER and not ad.startswith(".")]
                yollar.extend((Path(dizin) / ad).relative_to(KOK) for ad in dosyalar if ad.endswith(".md"))
        cls.belgeler = {KOK / yol for yol in yollar if not URETILEN_DIZINLER.intersection(yol.parts[:-1])
                        and (KOK / yol).is_file()}

    def test_dil_ciftleri_ve_karsilikli_baglantilar(self):
        self.assertIn(KOK_INGILIZCE, self.belgeler)
        self.assertIn(KOK_TURKCE, self.belgeler)
        for belge in sorted(self.belgeler):
            with self.subTest(belge=belge.relative_to(KOK)):
                es = es_belge(belge)
                self.assertIn(es, self.belgeler, f"Eş belge eksik: {es.relative_to(KOK)}")
                self.assertIn(es, set(yerel_hedefler(belge)), f"Eş belgeye bağlantı eksik: {es.name}")

    def test_yerel_baglantilar(self):
        for belge in sorted(self.belgeler):
            for hedef in yerel_hedefler(belge):
                with self.subTest(belge=belge.relative_to(KOK), hedef=hedef):
                    self.assertTrue(hedef.exists(), f"Bağlantı hedefi bulunamadı: {hedef}")

    def test_ceviriler_ayni_ham_kanita_baglanir(self):
        for turkce in sorted(self.belgeler):
            if ingilizce_mi(turkce):
                continue
            ingilizce = es_belge(turkce)
            with self.subTest(belge=turkce.relative_to(KOK)):
                self.assertTrue(ingilizce.is_file())
                self.assertEqual({p for p in yerel_hedefler(turkce) if p.suffix != ".md"},
                                 {p for p in yerel_hedefler(ingilizce) if p.suffix != ".md"})
