import sys, json, os

def main():
    if len(sys.argv) != 2:
        print("usage: script.py '<json>'", file=sys.stderr)
        return 2
    try:
        data = json.loads(sys.argv[1])
        kuyruklar = data["kuyruklar"]
        beklenen = data["beklenen"]
    except Exception as e:
        print(f"invalid input: {e}", file=sys.stderr)
        return 2

    os.makedirs("ciktilar", exist_ok=True)
    ciktilar_path = os.path.join("ciktilar", "kararlar.jsonl")
    sonuc_path = os.path.join("ciktilar", "sonuc.json")

    def simulate(policy):
        queues = {k: list(v) for k, v in kuyruklar.items()}
        keys = list(queues.keys())
        # assume two queues A and B; generalize: reserved cycles through keys
        n = len(keys)
        dilim = 0
        bos_dilim = 0
        tamamlanan = []
        toplam_bekleme = 0
        lines = []
        while any(queues[k] for k in keys):
            reserved = keys[dilim % n]
            calisan = None
            is_name = None
            neden = ""
            if queues[reserved]:
                calisan = reserved
                is_name = queues[reserved].pop(0)
                neden = "rezerve kuyrukta iş var"
            else:
                if policy == "odunc":
                    other = None
                    for k in keys:
                        if k != reserved and queues[k]:
                            other = k
                            break
                    if other is not None:
                        calisan = other
                        is_name = queues[other].pop(0)
                        neden = "rezerve kuyruk boş, diğer kuyruğa ödünç"
                    else:
                        bos_dilim += 1
                        neden = "tüm kuyruklar boş"
                else:
                    bos_dilim += 1
                    neden = "rezerve kuyruk boş"
            if calisan is not None:
                tamamlanan.append(is_name)
                toplam_bekleme += dilim  # slot index as waiting time proxy
                bekleme = dilim
            else:
                bekleme = None
            lines.append({
                "politika": policy,
                "dilim": dilim,
                "ayrilan": reserved,
                "calisan": calisan,
                "is": is_name,
                "bekleme": bekleme,
                "neden": neden,
            })
            dilim += 1
        return {
            "dilim": dilim,
            "bos_dilim": bos_dilim,
            "tamamlanan": tamamlanan,
            "toplam_bekleme": toplam_bekleme,
            "lines": lines,
        }

    sabit = simulate("sabit")
    odunc = simulate("odunc")

    with open(ciktilar_path, "w", encoding="utf-8") as f:
        for line in sabit["lines"] + odunc["lines"]:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    sonuc = {
        "sabit": {k: v for k, v in sabit.items() if k != "lines"},
        "odunc": {k: v for k, v in odunc.items() if k != "lines"},
    }
    with open(sonuc_path, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)

    ok = True
    if sabit["dilim"] != beklenen.get("dilim"):
        print(f"mismatch sabit.dilim: beklenen {beklenen.get('dilim')}, elde {sabit['dilim']}", file=sys.stderr)
        ok = False
    if sabit["bos_dilim"] != beklenen.get("bos_dilim"):
        print(f"mismatch sabit.bos_dilim: beklenen {beklenen.get('bos_dilim')}, elde {sabit['bos_dilim']}", file=sys.stderr)
        ok = False
    if sabit["tamamlanan"] != beklenen.get("tamamlanan"):
        print(f"mismatch sabit.tamamlanan: beklenen {beklenen.get('tamamlanan')}, elde {sabit['tamamlanan']}", file=sys.stderr)
        ok = False

    print(f"sabit: dilim={sabit['dilim']} bos={sabit['bos_dilim']} tamamlanan={len(sabit['tamamlanan'])}")
    print(f"odunc: dilim={odunc['dilim']} bos={odunc['bos_dilim']} tamamlanan={len(odunc['tamamlanan'])}")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
