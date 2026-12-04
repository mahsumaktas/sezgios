"""Tek dosyalı Python deneylerini kaynakları ve sonuçlarıyla saklar."""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

KOK = Path(__file__).resolve().parent
KOSULAR = KOK / "kosular"
ZORUNLU = {"baslangic.json", "deney.py", "girdi.json", "kayit.py", "olaylar.jsonl",
           "stdout.log", "stderr.log"}


def simdi():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def oku(yol):
    return json.loads(yol.read_text(encoding="utf-8"))


def yaz(yol, veri):
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gecici.replace(yol)


def sha256(yol):
    h = hashlib.sha256()
    with yol.open("rb") as f:
        for parca in iter(lambda: f.read(1024 * 1024), b""):
            h.update(parca)
    return h.hexdigest()


def dosyalar(dizin):
    sonuc = {}
    for yol in sorted(dizin.rglob("*")):
        if yol.is_symlink():
            raise ValueError(f"Sembolik bağlantı kayda alınamaz: {yol.name}")
        if yol == dizin / "ozet.json" or yol.is_dir():
            continue
        if not yol.is_file():
            raise ValueError(f"Olağan dosya bekleniyordu: {yol.name}")
        sonuc[yol.relative_to(dizin).as_posix()] = sha256(yol)
    return sonuc


def git(*arg):
    try:
        return subprocess.check_output(["git", "-C", str(KOK), *arg],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def kaynak_yolu(ad, alt, uzanti):
    yol = (KOK / ad).resolve()
    if not yol.is_relative_to(KOK / alt) or not yol.is_file() or yol.suffix != uzanti:
        raise ValueError(f"{alt}/ altında bir {uzanti} dosyası gerekli")
    return yol


def kayit_dizini(kimlik):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{12}", kimlik):
        raise ValueError("Geçersiz koşu kimliği")
    dizin = KOSULAR / kimlik
    if not dizin.is_dir() or dizin.is_symlink():
        raise ValueError(f"Koşu dizini bulunamadı: {kimlik}")
    return dizin


def dogrula(dizin):
    if not (dizin / "ozet.json").exists():
        raise ValueError("Son özet yok. Koşu sürüyor veya yarım kaldı.")
    ozet = oku(dizin / "ozet.json")
    if ozet["sema"] != 1 or ozet["kimlik"] != dizin.name:
        raise ValueError("Koşu özeti bu kayıtla eşleşmiyor")
    beklenen = ozet["sha256"]
    gercek = dosyalar(dizin)
    if not isinstance(beklenen, dict) or not ZORUNLU.issubset(gercek):
        raise ValueError("Zorunlu kayıt dosyası veya özeti eksik")
    farklar = sorted(k for k in gercek.keys() | beklenen.keys() if gercek.get(k) != beklenen.get(k))
    if farklar:
        raise ValueError("Kayıt değişmiş: " + ", ".join(farklar))
    with (dizin / "olaylar.jsonl").open(encoding="utf-8") as f:
        son = None
        ilk_kopyalar = None
        for satir in f:
            son = json.loads(satir)
            if son["olay"] == "kaynaklar_kopyalandi":
                ilk_kopyalar = son["sha256"]
    if ilk_kopyalar != {ad: gercek[ad] for ad in ("deney.py", "girdi.json", "kayit.py")}:
        raise ValueError("Başlangıçta kaydedilen kaynak veya girdi değişmiş")
    if not son or son["olay"] != "deney_bitti" or son["cikis_kodu"] != ozet["cikis_kodu"]:
        raise ValueError("Çıkış kodu olay günlüğüyle uyuşmuyor")
    if ozet["durum"] != ("basarili" if ozet["cikis_kodu"] == 0 else "hatali"):
        raise ValueError("Özet durumu çıkış koduyla uyuşmuyor")
    return ozet


def calistir(deney, girdi, neden, onceki=None):
    if not neden.strip():
        raise ValueError("Deney gerekçesi boş olamaz")
    kimlik = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12]
    KOSULAR.mkdir(exist_ok=True)
    dizin = KOSULAR / kimlik
    dizin.mkdir(mode=0o700)
    bas = time.monotonic_ns()
    sira = 0

    def olay(ad, **alanlar):
        nonlocal sira
        sira += 1
        veri = {"sira": sira, "utc": simdi(), "gecen_ns": time.monotonic_ns() - bas,
                "olay": ad, **alanlar}
        with (dizin / "olaylar.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(veri, ensure_ascii=False) + "\n")

    print(kimlik, flush=True)
    komut = ["-I", "-B", "-u", "calisma/deney.py", "calisma/girdi.json"]
    bas_metin = simdi()
    olay("kayit_acildi", neden=neden)
    (dizin / "ciktilar").mkdir()
    degisiklik = git("status", "--porcelain", "--", ".", ":(exclude)kosular")
    yaz(dizin / "baslangic.json", {
        "sema": 1, "kimlik": kimlik, "onceki": onceki, "neden": neden, "baslangic_utc": bas_metin,
        "kaynak": deney.relative_to(KOK).as_posix(), "girdi": girdi.relative_to(KOK).as_posix(),
        "sistem": platform.system(), "surum": platform.release(), "mimari": platform.machine(),
        "python": platform.python_version(), "yorumlayici": platform.python_implementation(),
        "komut": [Path(sys.executable).name, *komut], "git_commit": git("rev-parse", "--verify", "HEAD"),
        "kaynak_degisik": None if degisiklik is None else bool(degisiklik),
    })
    for kaynak, ad in [(deney, "deney.py"), (girdi, "girdi.json"), (Path(__file__), "kayit.py")]:
        shutil.copyfile(kaynak, dizin / ad)
    (dizin / "calisma").mkdir()
    for ad in ["deney.py", "girdi.json"]:
        shutil.copyfile(dizin / ad, dizin / "calisma" / ad)
    olay("kaynaklar_kopyalandi", sha256={ad: sha256(dizin / ad)
                                        for ad in ("deney.py", "girdi.json", "kayit.py")})
    with (dizin / "stdout.log").open("wb") as cikti, (dizin / "stderr.log").open("wb") as hata:
        olay("deney_basladi")
        try:
            kosu = subprocess.run([sys.executable, *komut], cwd=dizin, stdin=subprocess.DEVNULL,
                                  stdout=cikti, stderr=hata, env={"PATH": os.defpath, "LC_ALL": "C", "TZ": "UTC"})
        except (OSError, KeyboardInterrupt) as hata_nedeni:
            olay("deney_kesildi", tur=type(hata_nedeni).__name__, ayrinti=str(hata_nedeni))
            raise
    olay("deney_bitti", cikis_kodu=kosu.returncode)
    durum = "basarili" if kosu.returncode == 0 else "hatali"
    yaz(dizin / "ozet.json", {"sema": 1, "kimlik": kimlik, "durum": durum,
                              "cikis_kodu": kosu.returncode, "bitis_utc": simdi(),
                              "gecen_ns": time.monotonic_ns() - bas, "sha256": dosyalar(dizin)})
    return kosu.returncode if kosu.returncode >= 0 else 128 - kosu.returncode


def durum(dizin):
    if not (dizin / "ozet.json").exists():
        return "açık veya yarım"
    return oku(dizin / "ozet.json")["durum"]


def goster(dizin):
    print(dizin.name, durum(dizin))
    if (dizin / "baslangic.json").is_file():
        bilgi = oku(dizin / "baslangic.json")
        print("Gerekçe:", bilgi["neden"])
        print("Kaynak:", bilgi["kaynak"], " Girdi:", bilgi["girdi"])
        if bilgi["onceki"]:
            print("Tekrarlanan koşu:", bilgi["onceki"])
    if (dizin / "ozet.json").is_file():
        print("Çıkış kodu:", oku(dizin / "ozet.json")["cikis_kodu"])
    olaylar = dizin / "olaylar.jsonl"
    if olaylar.is_file():
        with olaylar.open(encoding="utf-8") as f:
            for satir in f:
                print(satir, end="")
    print("Dosyalar:", ", ".join(str(p.relative_to(dizin)) for p in sorted(dizin.rglob("*")) if p.is_file()))


def ana():
    p = argparse.ArgumentParser(description=__doc__)
    alt = p.add_subparsers(dest="islem", required=True)
    cal = alt.add_parser("calistir")
    cal.add_argument("deney")
    cal.add_argument("girdi")
    cal.add_argument("--neden", required=True)
    alt.add_parser("listele")
    for ad in ["goster", "dogrula", "tekrarla"]:
        komut = alt.add_parser(ad)
        komut.add_argument("kimlik")
        if ad == "tekrarla":
            komut.add_argument("--neden", required=True)
    a = p.parse_args()
    if a.islem == "calistir":
        return calistir(kaynak_yolu(a.deney, "deneyler", ".py"),
                        kaynak_yolu(a.girdi, "girdiler", ".json"), a.neden)
    if a.islem == "listele":
        for dizin in sorted(KOSULAR.glob("*")):
            if dizin.is_dir() and not dizin.is_symlink():
                print(dizin.name, durum(dizin))
        return 0
    dizin = kayit_dizini(a.kimlik)
    if a.islem == "goster":
        goster(dizin)
    elif a.islem == "dogrula":
        ozet = dogrula(dizin)
        print(f"{len(ozet['sha256'])} dosya doğrulandı. Deney sonucu: {ozet['durum']}.")
    else:
        dogrula(dizin)
        return calistir(dizin / "deney.py", dizin / "girdi.json", a.neden, a.kimlik)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(ana())
    except (OSError, ValueError, KeyError, TypeError) as hata:
        sys.exit(f"Kayıt hatası: {hata}")
