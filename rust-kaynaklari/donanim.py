"""Install and verify the pinned offline hardware references (Python 3.9+).

Official files are downloaded once, checked against fixed SHA-256 values and
converted to text. The QEMU device tree is generated from the installed QEMU.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

from hazirla import CACHE


DIRECTORY = CACHE / "donanim"
STATUS = DIRECTORY / "durum.json"
AGENT = "sezgios-donanim/1"
ARM = "https://documentation-service.arm.com/static/"
RPI = ("https://raw.githubusercontent.com/raspberrypi/documentation/"
       "dca9d9cedacc285d6376b89a3079dfea04a304d2/documentation/asciidoc/computers/")
ARM_NOTE = ("Arm non-confidential document. Arm's proprietary notice allows review and use "
            "for development, not redistribution. Kept out of git.")
RPI_NOTE = "Raspberry Pi documentation repository, pinned commit dca9d9c (2026-12-02). CC BY-SA 4.0."
LINUX = ("https://raw.githubusercontent.com/raspberrypi/linux/"
         "c9052a63bb0e133439573d6eb78cfa98c36f19bf/arch/arm64/boot/dts/broadcom/")
LINUX_NOTE = ("Raspberry Pi Linux rpi-6.18.y, pinned commit c9052a6 (2026-12-03). GPL-2.0 OR MIT. "
              "Broadcom publishes no full BCM2712 datasheet; the device tree is the address source.")

# Mirrors the machine options in tools/boot.py:qemu_command (a test compares them).
QEMU_OPTIONS = ["-no-user-config", "-nodefaults", "-machine", "virt-10.0,gic-version=2",
                "-cpu", "cortex-a53", "-accel", "tcg", "-m", "128M", "-smp", "1",
                "-nic", "none", "-monitor", "none"]
DTS_NAME = "qemu-virt-dts"
DTS_TITLE = "QEMU virt device tree for the machine used by tools/boot.py"


@dataclass(frozen=True)
class Document:
    name: str
    title: str
    version: str
    url: str
    sha256: str
    kind: str  # pdf or text
    license: str


DOCUMENTS = (
    Document("mmu", "Learn the architecture - AArch64 Memory Management Guide (101811)", "1.6",
             ARM + "6ac508d3f59e042617c76666",
             "748b8d1889be9b0fa9e75324dd0f584e0747687ce0142b451ecd6f4f418ea2c6", "pdf", ARM_NOTE),
    Document("exceptions", "Learn the architecture - AArch64 Exception Model (102412)", "1.3",
             ARM + "67ac57fb091bfc3e0a9479cc",
             "147c6be114189e7764ed467a377c28185d36db75fd5ddf474041a9dc682db7f9", "pdf", ARM_NOTE),
    Document("timer", "Learn the architecture - Generic Timer (102379)", "1.4",
             ARM + "66c4754f32f35b31ceb317ff",
             "c8fb557a14970b8302e2f12560fc9038d650da9aaaf97d4bb85327bfa401e82c", "pdf", ARM_NOTE),
    Document("gicv2", "Arm Generic Interrupt Controller Architecture Specification v2.0 (IHI0048B.b)",
             "2.0 (B.b)", ARM + "5f8ff196f86e16515cdbf969",
             "ab1874e354b3ca1c522ea0f53f8cb6174b6caeff1e4d055dcdf18bca5bc20ce1", "pdf", ARM_NOTE),
    Document("pl011", "Arm PrimeCell UART (PL011) Technical Reference Manual (DDI0183G)", "r1p5",
             ARM + "5e8e36c2fd977155116a90b5",
             "9cfe1a296ebe7accd905fb569e4c545ed9ca01d8341603568017319abe7e51e7", "pdf", ARM_NOTE),
    Document("arm-arm", "Arm Architecture Reference Manual for A-profile architecture (DDI0487)", "M.d",
             ARM + "6abbec2a6db85c5e6614a4a1",
             "80d589a4645feba6bdb9d77edfaf04d4394d5d5444a4c41f97cf4fdd20eee3d5", "pdf", ARM_NOTE),
    Document("virtio", "Virtual I/O Device (VIRTIO) Version 1.2", "1.2 (OASIS Standard)",
             "https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.pdf",
             "42c7d2b9da95b4763e5416e18eab08d9a5d715dd98390cb5fb727205c15f5e45", "pdf",
             "Copyright OASIS Open 2022. OASIS IPR policy permits copying the specification with "
             "this notice. v1.3 is still a committee draft, so v1.2 is pinned."),
    Document("devicetree", "Devicetree Specification", "v0.4",
             "https://github.com/devicetree-org/devicetree-specification/releases/download/"
             "v0.4/devicetree-specification-v0.4.pdf",
             "c141dd78af0971fffed19433f84af5beab6aa058cfff2e33076805cef9f92e02", "pdf",
             "devicetree.org release asset. The project's specification repository is "
             "Apache-2.0; see the document's own notice."),
    Document("qemu-virt", "QEMU 'virt' board documentation (docs/system/arm/virt.rst)", "QEMU v11.1.4",
             "https://raw.githubusercontent.com/qemu/qemu/v11.1.4/docs/system/arm/virt.rst",
             "9fbcc9fc3040ef695e3058cd4bab05e10f6282ab7ba0846a93ee9f524933e3e1", "text",
             "QEMU source tag v11.1.4 matching the installed QEMU; QEMU is GPL-2.0-or-later."),
    Document("rp1", "RP1 Peripherals (Raspberry Pi 5 I/O controller)", "build 2023-11-07",
             "https://datasheets.raspberrypi.com/rp1/rp1-peripherals.pdf",
             "87fb7b24e8d9add075b849d095a107827610c0409ea194785af624c1ea986c3d", "pdf",
             "Copyright Raspberry Pi Ltd 2023. CC BY-ND 4.0: keep unmodified; the text is a derived "
             "local copy for lookup only."),
    Document("rpi-boot", "Raspberry Pi config.txt boot options (config_txt/boot.adoc)", "commit dca9d9c",
             RPI + "config_txt/boot.adoc",
             "d4be7bf9a1e29c09c4592176d04cd8bc4ff146d8f38fe03108e738fa5aa1fee3", "text", RPI_NOTE),
    Document("rpi-config", "What is config.txt (config_txt/what_is_config_txt.adoc)", "commit dca9d9c",
             RPI + "config_txt/what_is_config_txt.adoc",
             "e42b112f7e45d88b31d1cb94aa0b13bf64718f85b0aa20959bb87daeaa60259c", "text", RPI_NOTE),
    Document("rpi-memory", "Raspberry Pi config.txt memory options (config_txt/memory.adoc)",
             "commit dca9d9c", RPI + "config_txt/memory.adoc",
             "417d7ed1624d7facce253cdc95f9cfe92bdf11a2498f538d366948989ccc1f07", "text", RPI_NOTE),
    Document("rpi-uart", "Raspberry Pi interfaces including UART (configuration/interfaces.adoc)",
             "commit dca9d9c", RPI + "configuration/interfaces.adoc",
             "20c0c5f8dcf2ba501ec7888028aa576be2c965f9b06dd04022e3c9d187b33cef", "text", RPI_NOTE),
    Document("rpi-bootflow", "Raspberry Pi EEPROM boot flow (raspberry-pi/bootflow-eeprom.adoc)",
             "commit dca9d9c", RPI + "raspberry-pi/bootflow-eeprom.adoc",
             "ce56f9359d2a0535a9aa4020784c5ff32e5a996f5736d173b3b7024bed06c461", "text", RPI_NOTE),
    Document("bcm2712-dtsi", "BCM2712 SoC device tree (Raspberry Pi 5 core addresses)", "commit c9052a6",
             LINUX + "bcm2712.dtsi",
             "55e90e6c4da17a107ebaa631e145421b0ffbb84e0bd460acb377cfe225749a2f", "text", LINUX_NOTE),
    Document("rpi5-dts", "Raspberry Pi 5 Model B board device tree", "commit c9052a6",
             LINUX + "bcm2712-rpi-5-b.dts",
             "072d44b935be9041a7b18f4e8237b4940814492a5e1ad6928f6a14abcb40658e", "text", LINUX_NOTE),
)
TITLES = {document.name: document.title for document in DOCUMENTS}
TITLES[DTS_NAME] = DTS_TITLE


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def clean_text(path):
    """Fold ligatures and drop page-break characters, in place."""
    text = unicodedata.normalize("NFKC", path.read_text(encoding="utf-8", errors="replace"))
    path.write_text(text.replace("\f", "\n"), encoding="utf-8")


def load_status():
    try:
        return json.loads(STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_status(status):
    scratch = STATUS.with_suffix(".tmp")
    scratch.write_text(json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(scratch, STATUS)


def raw_path(document):
    return DIRECTORY / (document.name + (".pdf" if document.kind == "pdf" else ".src"))


def fetch(document, destination):
    request = Request(document.url, headers={"User-Agent": AGENT})
    with urlopen(request, timeout=120) as source, destination.open("wb") as output:
        shutil.copyfileobj(source, output)
    if digest(destination) != document.sha256:
        raise ValueError(f"SHA-256 mismatch: {document.url}")


def pdftotext_version():
    result = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
    return (result.stderr or result.stdout).splitlines()[0].strip()


def convert(document, status):
    raw = raw_path(document)
    text = DIRECTORY / f"{document.name}.txt"
    entry = status[document.name]
    if text.is_file() and not text.is_symlink() and digest(text) == entry.get("text_sha256"):
        return
    with tempfile.TemporaryDirectory(dir=DIRECTORY) as scratch:
        target = Path(scratch) / "out.txt"
        if document.kind == "pdf":
            subprocess.run(["pdftotext", "-layout", str(raw), str(target)], check=True, timeout=3600)
            entry["converter"] = pdftotext_version()
        else:
            shutil.copyfile(raw, target)
            entry["converter"] = "verbatim copy"
        clean_text(target)
        os.replace(target, text)
    entry["text_sha256"] = digest(text)


def prepare(document, status):
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    raw = raw_path(document)
    entry = status.setdefault(document.name, {})
    entry.update(title=document.title, version=document.version, url=document.url,
                 sha256=document.sha256, license=document.license)
    if raw.is_symlink():
        raise ValueError(f"Unexpected link: {raw}")
    if raw.exists():
        if digest(raw) != document.sha256:
            raise ValueError(f"File differs from the pinned hash: {raw}. Move it aside, then rerun.")
    else:
        with tempfile.TemporaryDirectory(dir=DIRECTORY) as scratch:
            download = Path(scratch) / "download"
            try:
                fetch(document, download)
            except OSError as error:
                entry.update(status="indirilemedi", reason=f"{type(error).__name__}: {error}")
                entry.pop("bytes", None)
                return False
            os.replace(download, raw)
    entry.update(status="indirildi", bytes=raw.stat().st_size)
    entry.pop("reason", None)
    convert(document, status)
    return True


def qemu_dts(status):
    binary = shutil.which("qemu-system-aarch64")
    dtc = shutil.which("dtc")
    entry = status.setdefault(DTS_NAME, {"title": DTS_TITLE})
    if not binary or not dtc:
        entry.update(status="indirilemedi", reason="qemu-system-aarch64 or dtc is not installed")
        return False
    version = subprocess.run([binary, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    text = DIRECTORY / f"{DTS_NAME}.txt"
    if (text.is_file() and not text.is_symlink() and entry.get("qemu_version") == version
            and digest(text) == entry.get("text_sha256")):
        entry["status"] = "uretildi"
        return True
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIRECTORY) as scratch:
        blob = Path(scratch) / "virt.dtb"
        command = [binary, *QEMU_OPTIONS]
        command[command.index("-machine") + 1] += f",dumpdtb={blob}"
        subprocess.run(command, check=True, capture_output=True, timeout=60)
        source = subprocess.run([dtc, "-I", "dtb", "-O", "dts", str(blob)], check=True,
                                capture_output=True, text=True).stdout
        target = Path(scratch) / "out.txt"
        target.write_text(source, encoding="utf-8")
        os.replace(target, text)
        entry["dtb_sha256"] = digest(blob)
        entry["dtc_version"] = subprocess.run([dtc, "--version"], capture_output=True,
                                              text=True).stdout.strip()
    entry.update(status="uretildi", qemu_version=version, text_sha256=digest(text),
                 command=" ".join([Path(binary).name, *QEMU_OPTIONS]) + ",dumpdtb=<file>",
                 note="Authoritative memory map for this installed QEMU; generated, not downloaded.")
    return True


def main():
    status = load_status()
    failed = []
    try:
        for document in DOCUMENTS:
            ok = prepare(document, status)
            entry = status[document.name]
            if ok:
                print(f"{document.name}: {entry['bytes']:,} bytes, sha256 {document.sha256[:12]}", flush=True)
            else:
                failed.append(document.name)
                print(f"{document.name}: not downloaded ({entry['reason']})", flush=True)
        try:
            if qemu_dts(status):
                print(f"{DTS_NAME}: {status[DTS_NAME]['qemu_version']}", flush=True)
            else:
                failed.append(DTS_NAME)
                print(f"{DTS_NAME}: not generated ({status[DTS_NAME]['reason']})", flush=True)
        except (OSError, subprocess.SubprocessError) as error:
            status[DTS_NAME].update(status="indirilemedi", reason=f"{type(error).__name__}: {error}")
            failed.append(DTS_NAME)
            print(f"{DTS_NAME}: not generated ({error})", flush=True)
    finally:
        if DIRECTORY.is_dir():
            save_status(status)
    if failed:
        print("Missing: " + ", ".join(failed) + ". Rerun later; others are already verified.")
    print(DIRECTORY)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
