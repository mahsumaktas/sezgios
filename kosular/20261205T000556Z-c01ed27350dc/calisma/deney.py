import json
import sys
from collections import deque
from pathlib import Path


def choose_queue(policy, reserved, queues):
    """Select one slot without consuming a job. At least one queue must have work."""
    if queues[reserved]:
        return reserved, f"Dilim {reserved} kuyruğuna ayrıldı. İlk iş işlendi."
    other = "B" if reserved == "A" else "A"
    if policy == "odunc" and queues[other]:
        return other, f"{reserved} boş olduğu için dilimi {other} kullandı."
    return None, f"{reserved} boş. Sabit pay yüzünden {other} kuyruğundaki iş bekliyor."


def simulate(policy, kuyruklar, log):
    queues = {q: deque(kuyruklar[q]) for q in ("A", "B")}
    reserve = ("A", "A", "B")
    slot = 0
    bos_dilim = 0
    tamamlanan = []
    toplam_bekleme = 0
    while queues["A"] or queues["B"]:
        slot += 1
        reserved = reserve[(slot - 1) % 3]
        calisan, neden = choose_queue(policy, reserved, queues)
        if calisan:
            is_name = queues[calisan].popleft()
            bekleme = slot - 1
            toplam_bekleme += bekleme
            tamamlanan.append(is_name)
        else:
            bos_dilim += 1
            is_name = None
            bekleme = None
        record = {
            "politika": policy,
            "dilim": slot,
            "ayrilan": reserved,
            "calisan": calisan,
            "is": is_name,
            "bekleme": bekleme,
            "neden": neden,
        }
        print(json.dumps(record, ensure_ascii=False), file=log, flush=True)
    return {
        "dilim": slot,
        "bos_dilim": bos_dilim,
        "tamamlanan": tamamlanan,
        "toplam_bekleme": toplam_bekleme,
    }


def main():
    if len(sys.argv) != 2:
        print("kullanim: script.py <girdi.json>", file=sys.stderr)
        return 1
    with open(sys.argv[1], encoding="utf-8") as f:
        girdi = json.load(f)
    beklenen = girdi["beklenen"]
    out_dir = Path("ciktilar")
    out_dir.mkdir(exist_ok=True)
    log_path = out_dir / "kararlar.jsonl"
    sonuc_path = out_dir / "sonuc.json"
    with open(log_path, "w", encoding="utf-8") as log:
        sabit = simulate("sabit", girdi["kuyruklar"], log)
        odunc = simulate("odunc", girdi["kuyruklar"], log)
    mismatch = False
    for key in ("dilim", "bos_dilim", "tamamlanan"):
        if sabit[key] != beklenen.get(key):
            print(f"uyusmazlik: sabit.{key} beklenen={beklenen.get(key)!r} alinan={sabit[key]!r}", file=sys.stderr)
            mismatch = True
    sonuc = {"sabit": sabit, "odunc": odunc}
    with open(sonuc_path, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if mismatch:
        return 1
    print("sabit beklenen ile uyumlu")
    return 0


if __name__ == "__main__":
    sys.exit(main())
