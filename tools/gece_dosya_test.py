"""Named-document acceptance on the disposable product QEMU volume."""
if __package__:
    from . import boot
else:
    import boot


def run(session, disk):
    initial = disk.read_bytes()
    with session("documents-create") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("list", "FILES")
        vm.line("set first entry", "NOTE first entry")
        vm.line("put memo", "STORED")
        vm.line("set second entry", "NOTE second entry")
        vm.line("put memo2", "STORED")
        vm.line("list", "FILES memo memo2")
        vm.line("get other", "ERR missing")
        vm.line("put ../memo", "ERR name")
        vm.line("get 1", "ERR name")
        vm.line("show", "NOTE second entry")
    with session("documents-reopen") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("get memo2", "NOTE second entry")
        vm.line("get memo", "NOTE first entry")
        vm.line("set revised", "NOTE revised")
        vm.line("put memo", "STORED")
        vm.line("clear", "NOTE ")
        vm.line("put empty", "STORED")
        vm.line("put fourth", "STORED")
        vm.line("put fifth", "ERR full")
        vm.line("list", "FILES memo memo2 empty fourth")
        vm.line("get memo", "NOTE revised")
        vm.line("get empty", "NOTE ")
        vm.line("get memo2", "NOTE second entry")
    saved = disk.read_bytes()
    if initial[:8*512] != saved[:8*512] or initial[12*512:] != saved[12*512:]:
        raise ValueError("named document wrote outside reserved sectors")
    with disk.open("r+b") as raw:
        raw.seek(8*512)
        raw.write(b"BAD!")
    damaged = disk.read_bytes()
    with session("documents-damaged") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("list", "FILES [corrupt] memo2 empty fourth")
        vm.line("get memo2", "NOTE second entry")
        vm.line("get memo", "ERR missing")
        vm.line("put memo", "ERR corrupt")
        vm.line("show", "NOTE second entry")
    if disk.read_bytes() != damaged:
        raise ValueError("damaged document volume changed")
    with disk.open("r+b") as raw:
        raw.seek(64)
        raw.write(b"X")
    foreign = disk.read_bytes()
    with session("documents-foreign") as vm:
        vm.check("boot", boot.BOOT)
        vm.line("set draft", "NOTE draft")
        vm.line("put memo", "ERR format")
        vm.line("get memo", "ERR format")
        vm.line("show", "NOTE draft")
    if disk.read_bytes() != foreign:
        raise ValueError("foreign document volume changed")
    with disk.open("r+b") as raw:
        raw.write(saved[:512])
