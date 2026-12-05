use crate::store::{self, Error, Sectors};
use core::fmt::{self, Write};

fn decimal(bytes: &[u8]) -> Option<u32> {
    if bytes.is_empty() {
        return None;
    }
    let mut value = 0u32;
    for &byte in bytes {
        if !byte.is_ascii_digit() {
            return None;
        }
        value = value.checked_mul(10)?.checked_add(u32::from(byte - b'0'))?;
    }
    Some(value)
}

fn report(error: Error, out: &mut impl Write) -> fmt::Result {
    out.write_str(match error {
        Error::Io => "ERR disk\r\n",
        Error::Format => "ERR format\r\n",
        Error::Corrupt => "ERR corrupt\r\n",
        Error::Exhausted => "ERR generation\r\n",
    })
}

pub fn load(disk: Option<&mut impl Sectors>, out: &mut impl Write) -> fmt::Result {
    match disk.ok_or(Error::Io).and_then(store::load) {
        Ok(Some(value)) => write!(out, "VALUE {value}\r\n"),
        Ok(None) => out.write_str("EMPTY\r\n"),
        Err(error) => report(error, out),
    }
}

pub fn save(disk: Option<&mut impl Sectors>, bytes: &[u8], out: &mut impl Write) -> fmt::Result {
    let Some(value) = decimal(bytes) else {
        return out.write_str("ERR value\r\n");
    };
    match disk.ok_or(Error::Io).and_then(|d| store::save(d, value)) {
        Ok(()) => write!(out, "SAVED {value}\r\n"),
        Err(error) => report(error, out),
    }
}
