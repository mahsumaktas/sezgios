"""İki kuyruğun sabit CPU paylarını soyut zaman dilimleriyle canlandırır."""

from collections import deque
import json
from pathlib import Path
import sys


def main():
    girdi = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    kuyruklar = {ad: deque(kuyruk) for ad, kuyruk in girdi["kuyruklar"].items()}
    sira = ("A", "A", "B")
    dilim = 0
    bos = 0
    tamamlanan = []
    cikti = Path("ciktilar")
    with (cikti / "kararlar.jsonl").open("w", encoding="utf-8") as kayit:
        while kuyruklar["A"] or kuyruklar["B"]:
            yuva = dilim % len(sira)
            ad = sira[yuva]
            dilim += 1
            is_adi = None
            neden = f"Çevrimin {yuva + 1}. dilimi {ad} kuyruğuna ayrılmıştır."
            if kuyruklar[ad]:
                is_adi = kuyruklar[ad].popleft()
                tamamlanan.append(is_adi)
                neden += " Kuyruğun başındaki bir dilimlik iş işlendi."
            else:
                bos += 1
                neden += " Kuyruk boş olduğu için dilim boş geçti."
            karar = {"dilim": dilim, "kuyruk": ad, "is": is_adi, "neden": neden}
            print(json.dumps(karar, ensure_ascii=False), file=kayit, flush=True)

    sonuc = {"dilim": dilim, "bos_dilim": bos, "tamamlanan": tamamlanan}
    (cikti / "sonuc.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{len(tamamlanan)} iş, {dilim} dilim, {bos} boş dilim.")
    beklenen = girdi["beklenen"]
    if sonuc != beklenen:
        print(f"Beklenen: {json.dumps(beklenen, ensure_ascii=False)}", file=sys.stderr)
        print(f"Gerçek: {json.dumps(sonuc, ensure_ascii=False)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
