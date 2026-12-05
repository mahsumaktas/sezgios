# 0004 · One value on the virtual disk

[Türkçe](0004-kalici-deger.md)

**Date** 5 December 2026 · **Status** Accepted

We use two 512-byte record sectors for one `u32` so the previous valid value survives while its replacement is written. Sector 0 identifies the format. Increasing generations alternate between sectors 1 and 2. Each record contains a format signature, generation, value and CRC-32. The guest acknowledges a save after writing, flushing and reading back the entire sector for comparison.

If the new record fails its checksum, the guest can read the previous valid record. If the first write tears and leaves a checksum-damaged record, there is no earlier value to recover. Both `load` and `save` then return `ERR corrupt`. QEMU acceptance covers killing the emulator after an acknowledged write and deliberately corrupting the image. Physical power loss requires a separate experiment. [QEMU acceptance](../kanit/arm64-disk-001/vm-01/report.json)

A format change requires a new version and a migration test with an old image. The current reader reports `ERR format` and refuses writes for an unknown disk header or an unfamiliar record signature with a valid checksum.
