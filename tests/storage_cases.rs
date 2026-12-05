#[path = "../boot/store.rs"]
mod store;

use store::{load, save, Error, Sectors};

type Sector = [u8; 512];

#[derive(Default, PartialEq, Clone, Copy)]
enum Fault {
    #[default]
    None,
    Read,
    Write,
    Flush,
    LostWrite,
}

struct Disk {
    sectors: [Sector; 3],
    pending: Option<(usize, Sector)>,
    fault: Fault,
    writes: Vec<u64>,
}

impl Disk {
    fn tagged() -> Self {
        let mut sectors = [[0; 512]; 3];
        sectors[0][..12].copy_from_slice(b"SEZGI-DISK-1");
        Self {
            sectors,
            pending: None,
            fault: Fault::None,
            writes: vec![],
        }
    }
}

impl Sectors for Disk {
    fn read(&mut self, sector: u64, buf: &mut Sector) -> Result<(), ()> {
        if self.fault == Fault::Read {
            return Err(());
        }
        *buf = self.sectors[sector as usize];
        Ok(())
    }
    fn write(&mut self, sector: u64, buf: &Sector) -> Result<(), ()> {
        if self.fault == Fault::Write {
            return Err(());
        }
        self.writes.push(sector);
        self.pending = Some((sector as usize, *buf));
        Ok(())
    }
    fn flush(&mut self) -> Result<(), ()> {
        if self.fault == Fault::Flush {
            return Err(());
        }
        let (index, data) = self.pending.take().expect("no write in progress");
        if self.fault != Fault::LostWrite {
            self.sectors[index] = data;
        }
        Ok(())
    }
}

// Golden checksums calculated independently with Python zlib.crc32.
fn fixture(generation: u64, value: u32, checksum: u32) -> Sector {
    let mut bytes = [0; 512];
    bytes[..8].copy_from_slice(b"SZVALUE1");
    bytes[8..16].copy_from_slice(&generation.to_le_bytes());
    bytes[16..20].copy_from_slice(&value.to_le_bytes());
    bytes[508..].copy_from_slice(&checksum.to_le_bytes());
    bytes
}

fn refuses_changes(disk: &mut Disk, expect: Error) {
    let before = disk.sectors;
    let count = disk.writes.len();
    assert_eq!(load(disk), Err(expect));
    assert_eq!(save(disk, 18), Err(expect));
    assert_eq!(disk.sectors, before);
    assert_eq!(disk.writes.len(), count);
}

#[test]
fn empty_disk_and_three_alternating_writes() {
    let mut disk = Disk::tagged();
    let header = disk.sectors[0];
    assert_eq!(load(&mut disk), Ok(None));
    save(&mut disk, 0).unwrap();
    let first = fixture(1, 0, 0xc182bf41);
    assert_eq!(disk.sectors[1], first);
    assert_eq!(load(&mut disk), Ok(Some(0)));
    save(&mut disk, u32::MAX).unwrap();
    let second = fixture(2, u32::MAX, 0xfa01c41c);
    assert_eq!(disk.sectors[1], first);
    assert_eq!(disk.sectors[2], second);
    assert_eq!(load(&mut disk), Ok(Some(u32::MAX)));
    save(&mut disk, 9).unwrap();
    assert_eq!(disk.sectors[2], second);
    assert_eq!(load(&mut disk), Ok(Some(9)));
    assert_eq!(disk.writes, [1, 2, 1]);
    assert_eq!(disk.sectors[0], header);
}

#[test]
fn every_byte_of_latest_slot_is_covered_and_recovery_keeps_previous() {
    let mut disk = Disk::tagged();
    let first = fixture(1, 42, 0xb1e7fa06);
    let latest = fixture(2, 99, 0x5e489768);
    disk.sectors[1] = first;
    for offset in 0..512 {
        disk.sectors[2] = latest;
        disk.sectors[2][offset] ^= 1;
        assert_eq!(load(&mut disk), Ok(Some(42)), "offset {offset}");
    }
    save(&mut disk, 44).unwrap();
    assert_eq!(disk.sectors[1], first);
    assert_eq!(disk.sectors[2], fixture(2, 44, 0xb42f9389));
}

#[test]
fn header_foreign_valid_version_and_unknown_padding_are_not_initialized() {
    let mut disk = Disk::tagged();
    disk.sectors[0][12] = 1;
    refuses_changes(&mut disk, Error::Format);
    disk.sectors[0] = [0; 512];
    refuses_changes(&mut disk, Error::Format);
    disk = Disk::tagged();
    disk.sectors[1] = fixture(1, 0, 0xc182bf41);
    disk.sectors[2] = fixture(4, 42, 0x070f95e7);
    disk.sectors[2][7] = b'2';
    refuses_changes(&mut disk, Error::Format);
    disk = Disk::tagged();
    disk.sectors[1] = fixture(1, 42, 0xc6e0ca90);
    disk.sectors[1][507] = 1;
    refuses_changes(&mut disk, Error::Corrupt);
}

#[test]
fn damage_no_valid_copy_and_ambiguous_generations_are_refused() {
    let mut disk = Disk::tagged();
    disk.sectors[1][33] = 9;
    refuses_changes(&mut disk, Error::Corrupt);
    disk.sectors[2][300] = 7;
    refuses_changes(&mut disk, Error::Corrupt);
    disk.sectors[1] = fixture(5, 11, 0xb4077990);
    disk.sectors[2] = fixture(2, 99, 0x5e489768);
    refuses_changes(&mut disk, Error::Corrupt);
    disk.sectors[1] = fixture(1, 77, 0xcdd98119);
    disk.sectors[2] = fixture(1, 42, 0xb1e7fa06);
    refuses_changes(&mut disk, Error::Corrupt);
    disk.sectors[2] = fixture(0, 0, 0x24f95d7d);
    refuses_changes(&mut disk, Error::Corrupt);
}

#[test]
fn generation_exhaustion_preserves_data() {
    let mut disk = Disk::tagged();
    disk.sectors[1] = fixture(u64::MAX, 90, 0x325f53df);
    assert_eq!(load(&mut disk), Ok(Some(90)));
    assert_eq!(save(&mut disk, 7), Err(Error::Exhausted));
    assert!(disk.writes.is_empty());
}

#[test]
fn read_write_flush_and_readback_failures_are_reported() {
    for fault in [Fault::Read, Fault::Write, Fault::Flush, Fault::LostWrite] {
        let mut disk = Disk::tagged();
        disk.sectors[1] = fixture(1, 42, 0xb1e7fa06);
        let stable = disk.sectors;
        disk.fault = fault;
        assert_eq!(save(&mut disk, 99), Err(Error::Io));
        assert_eq!(disk.sectors, stable);
        // Simulate discard of outstanding writes on power loss.
        disk.pending = None;
        disk.fault = Fault::None;
        assert_eq!(load(&mut disk), Ok(Some(42)));
    }
}
