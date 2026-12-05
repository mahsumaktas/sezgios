//! A versioned u32 record, alternating between two sectors on a dedicated disk.
//! Each save writes the other slot, flushes it, and reads back all its bytes.

pub trait Sectors {
    fn read(&mut self, sector: u64, buf: &mut [u8; 512]) -> Result<(), ()>;
    fn write(&mut self, sector: u64, buf: &[u8; 512]) -> Result<(), ()>;
    fn flush(&mut self) -> Result<(), ()>;
}

#[derive(Debug, Copy, Clone, Eq, PartialEq)]
pub enum Error {
    Io,
    Format,
    Corrupt,
    Exhausted,
}

const HEADER: &[u8] = b"SEZGI-DISK-1";
const MAGIC: &[u8; 8] = b"SZVALUE1";
const CRC_OFFSET: usize = 508;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc: u32 = 0xFFFF_FFFF;
    for &byte in bytes {
        crc ^= byte as u32;
        for _ in 0..8 {
            let mask = (crc & 1).wrapping_neg();
            crc = (crc >> 1) ^ (0xEDB8_8320 & mask);
        }
    }
    !crc
}

#[derive(Clone, Copy)]
struct Record {
    generation: u64,
    value: u32,
}

impl Record {
    fn sector(self) -> u64 {
        if self.generation % 2 == 1 {
            1
        } else {
            2
        }
    }

    fn encode(self) -> [u8; 512] {
        let mut data = [0; 512];
        data[..8].copy_from_slice(MAGIC);
        data[8..16].copy_from_slice(&self.generation.to_le_bytes());
        data[16..20].copy_from_slice(&self.value.to_le_bytes());
        let crc = crc32(&data[..CRC_OFFSET]);
        data[CRC_OFFSET..].copy_from_slice(&crc.to_le_bytes());
        data
    }
}

enum Slot {
    Empty,
    Damaged,
    Valid(Record),
}

fn read_slot(disk: &mut impl Sectors, sector: u64) -> Result<Slot, Error> {
    let mut data = [0; 512];
    disk.read(sector, &mut data).map_err(|()| Error::Io)?;
    if data == [0; 512] {
        return Ok(Slot::Empty);
    }
    if data[CRC_OFFSET..] != crc32(&data[..CRC_OFFSET]).to_le_bytes() {
        return Ok(Slot::Damaged);
    }
    if &data[..8] != MAGIC {
        // A checksummed future or foreign format is never reclaimed as a torn slot.
        return Err(Error::Format);
    }
    if data[20..CRC_OFFSET].iter().any(|&byte| byte != 0) {
        return Ok(Slot::Damaged);
    }
    let record = Record {
        generation: u64::from_le_bytes(data[8..16].try_into().unwrap()),
        value: u32::from_le_bytes(data[16..20].try_into().unwrap()),
    };
    if record.generation == 0 || record.sector() != sector {
        // A consistent checksum on an impossible generation makes the pair ambiguous.
        return Err(Error::Corrupt);
    }
    Ok(Slot::Valid(record))
}

fn latest(disk: &mut impl Sectors) -> Result<Option<Record>, Error> {
    let mut header = [0; 512];
    disk.read(0, &mut header).map_err(|()| Error::Io)?;
    if !header.starts_with(HEADER) || header[HEADER.len()..].iter().any(|&byte| byte != 0) {
        return Err(Error::Format);
    }
    let first = read_slot(disk, 1)?;
    let second = read_slot(disk, 2)?;
    match (first, second) {
        (Slot::Empty, Slot::Empty) => Ok(None),
        (Slot::Valid(a), Slot::Valid(b)) => {
            if a.generation.abs_diff(b.generation) != 1 {
                return Err(Error::Corrupt);
            }
            Ok(Some(if a.generation > b.generation { a } else { b }))
        }
        (Slot::Valid(record), _) | (_, Slot::Valid(record)) => Ok(Some(record)),
        _ => Err(Error::Corrupt),
    }
}

pub fn load(disk: &mut impl Sectors) -> Result<Option<u32>, Error> {
    Ok(latest(disk)?.map(|record| record.value))
}

pub fn save(disk: &mut impl Sectors, value: u32) -> Result<(), Error> {
    let previous = latest(disk)?.map_or(0, |record| record.generation);
    let next = Record {
        generation: previous.checked_add(1).ok_or(Error::Exhausted)?,
        value,
    };
    let sector = next.sector();
    let data = next.encode();
    disk.write(sector, &data).map_err(|()| Error::Io)?;
    disk.flush().map_err(|()| Error::Io)?;
    let mut actual = [0; 512];
    disk.read(sector, &mut actual).map_err(|()| Error::Io)?;
    if actual != data {
        return Err(Error::Io);
    }
    Ok(())
}
