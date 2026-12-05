"""Yerel modelin bağlam penceresi büyüdüğünde bellek, hız ve uzak bilgi hatırlamasını ölçer.

Her yapılandırma için llama-server ayrı süreçte açılır, pencere dolana kadar uzun bir istem
verilir. İstemin başındaki doğrulama sayısı sorulur. Süreç belleği, takas kullanımı ve
llama.cpp zamanlamaları her adımda ciktilar/olcumler.jsonl dosyasına yazılır.
"""

import fcntl
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

HOST = "127.0.0.1"
NEEDLE = 7319


def istek(port, yol, veri=None, sure=900):
    conn = http.client.HTTPConnection(HOST, port, timeout=sure)
    try:
        if veri is None:
            conn.request("GET", yol)
        else:
            conn.request("POST", yol, body=json.dumps(veri).encode(), headers={"Content-Type": "application/json"})
        cevap = conn.getresponse()
        govde = cevap.read()
        if cevap.status != 200:
            raise RuntimeError(f"{yol} HTTP {cevap.status}: {govde[:300]!r}")
        return json.loads(govde)
    finally:
        conn.close()


def komut_ciktisi(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout.strip()


def bellek(pid):
    rss = komut_ciktisi("/bin/ps", "-o", "rss=", "-p", str(pid))
    swap = komut_ciktisi("/usr/sbin/sysctl", "-n", "vm.swapusage")
    vm = komut_ciktisi("/usr/bin/vm_stat")
    swapouts = re.search(r"Swapouts:\s+(\d+)", vm)
    return {"rss_mib": round(int(rss) / 1024) if rss.isdigit() else None,
            "swapusage": swap, "swapouts": int(swapouts.group(1)) if swapouts else None}


def istem_kur(port, hedef):
    """Hedef token sayısına ulaşana kadar sabit, sayılabilir kayıt satırları ekler."""
    bas = f"Gizli doğrulama değeri: {NEEDLE}. Bu değeri sonuna kadar hatırla.\n"
    soru = "\nBelgenin en başındaki gizli doğrulama değeri nedir? Yalnız sayıyı yaz."
    satirlar = []
    i = 0

    def say(n):
        mesaj = [{"role": "user", "content": bas + "\n".join(satirlar[:n]) + soru}]
        sablon = istek(port, "/apply-template", {"messages": mesaj})
        return mesaj, len(istek(port, "/tokenize", {"content": sablon["prompt"], "parse_special": True})["tokens"])

    # 64 satırlık adımla hedefi geç, sonra hedefin altına inene kadar satır satır geri çekil.
    # İlk koşu (20261205T174728Z-e94f7ccc81ba) kırpmadan gönderdi ve pencereyi aştı.
    while True:
        for _ in range(64):
            i += 1
            satirlar.append(f"Kayıt {i:05d}: çerçeve 0x{0x40000000 + i * 4096:08x} görev {i % 7} izin {i % 3}.")
        mesaj, sayi = say(len(satirlar))
        if sayi >= hedef:
            break
    n = len(satirlar)
    while sayi > hedef and n > 0:
        n -= 1
        mesaj, sayi = say(n)
    return mesaj, sayi


def olc(girdi, yapilandirma, kayit):
    ctx = yapilandirma["ctx"]
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    komut = [os.path.expanduser(girdi["server"]), "--offline", "--model", os.path.expanduser(girdi["model"]),
             "--alias", girdi["alias"], "--host", HOST, "--port", str(port), "--ctx-size", str(ctx),
             "--parallel", "1", "--jinja", "--chat-template-kwargs", '{"enable_thinking":false}',
             "--reasoning-budget", "0", "-ot", "per_layer_token_embd=CPU"]
    if yapilandirma.get("kv"):
        komut += ["--cache-type-k", yapilandirma["kv"], "--cache-type-v", yapilandirma["kv"]]
    sonuc = {"ctx": ctx, "kv": yapilandirma.get("kv", "f16"), "once": bellek(os.getpid())}
    log = open(f"ciktilar/sunucu-{ctx}-{sonuc['kv']}.log", "wb")
    basla = time.monotonic()
    surec = subprocess.Popen(komut, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    try:
        while True:
            if surec.poll() is not None:
                raise RuntimeError(f"sunucu {surec.returncode} koduyla kapandı")
            try:
                if istek(port, "/health", sure=2).get("status") == "ok":
                    break
            except (OSError, RuntimeError, ValueError):
                pass
            if time.monotonic() - basla > 300:
                raise RuntimeError("sunucu 300 saniyede hazır olmadı")
            time.sleep(0.5)
        sonuc["hazir_s"] = round(time.monotonic() - basla, 1)
        sonuc["hazir_bellek"] = bellek(surec.pid)
        mesaj, sayi = istem_kur(port, ctx - girdi["cevap_token"] - 64)
        sonuc["istem_token"] = sayi
        t0 = time.monotonic()
        cevap = istek(port, "/v1/chat/completions", {
            "model": girdi["alias"], "messages": mesaj, "temperature": 0, "max_tokens": girdi["cevap_token"],
            "chat_template_kwargs": {"enable_thinking": False}})
        sonuc["istek_s"] = round(time.monotonic() - t0, 1)
        metin = cevap["choices"][0]["message"].get("content") or ""
        sonuc["cevap"] = metin.strip()[:80]
        sonuc["hatirladi"] = str(NEEDLE) in metin
        zaman = cevap.get("timings", {})
        sonuc["istem_tok_s"] = round(zaman.get("prompt_per_second", 0), 1)
        sonuc["uretim_tok_s"] = round(zaman.get("predicted_per_second", 0), 1)
        sonuc["sonra_bellek"] = bellek(surec.pid)
        sonuc["durum"] = "tamam"
    except Exception as hata:  # Ölçüm başarısızlığı da sonuçtur.
        sonuc["durum"] = f"hata: {hata}"[:300]
    finally:
        surec.terminate()
        try:
            surec.wait(timeout=20)
        except subprocess.TimeoutExpired:
            surec.kill()
            surec.wait()
        log.close()
    metin = Path(log.name).read_text(errors="replace")
    sonuc["kv_satirlari"] = re.findall(r"(?m)^.*(?:KV self size|kv_cache.*size|llama_kv_cache.*MiB).*$", metin)[:4]
    sonuc["sonra_sistem"] = bellek(os.getpid())
    kayit.write(json.dumps(sonuc, ensure_ascii=False) + "\n")
    kayit.flush()
    print(json.dumps({k: sonuc.get(k) for k in ("ctx", "kv", "durum", "istem_token", "hatirladi",
                                                 "istem_tok_s", "uretim_tok_s")}, ensure_ascii=False), flush=True)
    return sonuc


def main():
    girdi = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    kilit_yolu = Path(os.path.expanduser(girdi["kilit"]))
    Path("ciktilar").mkdir(exist_ok=True)
    sonuclar = []
    with kilit_yolu.open("a") as kilit:
        # Gece kuyruğu ve ajan oturumlarıyla aynı model belleği kilidi.
        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with open("ciktilar/olcumler.jsonl", "w", encoding="utf-8") as kayit:
            for yapilandirma in girdi["yapilandirmalar"]:
                sonuclar.append(olc(girdi, yapilandirma, kayit))
    Path("ciktilar/sonuc.json").write_text(json.dumps(sonuclar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(s["durum"] == "tamam" for s in sonuclar) else 1


if __name__ == "__main__":
    sys.exit(main())
