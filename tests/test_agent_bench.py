import tempfile
from pathlib import Path
import json
import subprocess
import sys
import unittest
import zlib

from tools import agent_bench as bench


class BenchTests(unittest.TestCase):
    def test_frozen_inputs_and_independent_checks(self):
        with tempfile.TemporaryDirectory() as temp:
            suite = Path(temp)
            root = suite / "one"
            other = suite / "two"
            bench.initialize(suite, root)
            bench.initialize(suite, other)
            self.assertEqual(bench.files(root), bench.files(other))
            bench.seed_review(other)
            self.assertEqual(set(bench.git(other, "diff", "--name-only").decode().splitlines()), {bench.LIB})
            run = subprocess.run([sys.executable, "tools/agent_check.py", "policy"], cwd=other,
                                 capture_output=True, text=True, timeout=45)
            self.assertEqual(run.returncode, 101)
            report_path = Path(run.stdout.strip())
            report = json.loads(report_path.read_text())
            log = (report_path.parent / report["commands"][0]["stdout"]).read_text()
            self.assertIn("lending_a_slot_preserves_the_fixed_cycle ... FAILED", log)
            self.assertFalse(bench.check_api(root, suite))
            with (root / bench.LIB).open("a") as lib:
                lib.write("\npub mod ticks;\n")
            module = root / bench.MODULE
            module.write_text("pub const fn remaining(now: u32, deadline: u32) -> Option<u32> {\n"
                              "    let d = deadline.wrapping_sub(now);\n"
                              "    if d < (1 << 31) { Some(d) } else { None }\n}\n")
            self.assertTrue(bench.check_api(root, suite))
            module.write_text(module.read_text().replace("d <", "d <="))
            self.assertFalse(bench.check_api(root, suite))

    def test_disk_scenario_against_guest_sources(self):
        def crc(generation, value):
            data = b"SZVALUE1" + generation.to_bytes(8, "little") + value.to_bytes(4, "little")
            return zlib.crc32(data.ljust(508, b"\0"))

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bench.initialize(root, root / "checkout")
            cases = root / "checkout/tests/storage_cases.rs"
            with cases.open("a") as output:
                output.write(f'''
#[path = "../boot/disk_commands.rs"]
mod disk_commands;
#[test]
fn architect_scenario() {{
    let mut disk = Disk::tagged();
    disk.sectors[1] = fixture(3, 11, {crc(3, 11)});
    disk.sectors[2] = fixture(8, 22, {crc(8, 22)});
    let mut out = String::new();
    disk_commands::load(Some(&mut disk), &mut out).unwrap();
    disk_commands::save(Some(&mut disk), b"33", &mut out).unwrap();
    assert_eq!(out, "ERR corrupt\\r\\nERR corrupt\\r\\n");
    assert!(disk.writes.is_empty());
}}
''')
            binary = root / "cases"
            subprocess.run(["rustc", "--edition=2021", "--test", cases, "-o", binary], check=True)
            subprocess.run([binary, "--exact", "architect_scenario"], check=True, capture_output=True)
