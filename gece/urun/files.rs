//! Four fixed document slots on the owned virtual volume, one sector per document.
use crate::store::Sectors;
use core::fmt::{self, Write};
use product_features::{doc_name, doc_pack, doc_slot, doc_unpack};

const FIRST: u64 = 8;
const DAMAGED: [u8; 12] = [0xff; 12];
const HEADER: &[u8] = b"SEZGI-DISK-1";

pub fn execute(
    cmd: &[u8],
    disk: Option<&mut impl Sectors>,
    note: &mut [u8; 64],
    len: &mut usize,
    out: &mut impl Write,
) -> fmt::Result {
    let create = cmd.starts_with(b"put ");
    let list = cmd == b"list";
    let wanted = cmd.get(4..).unwrap_or_default();
    if !list && !doc_name::valid(wanted) {
        return out.write_str("ERR name\r\n");
    }
    let Some(disk) = disk else {
        return out.write_str("ERR disk\r\n");
    };
    let mut sector = [0; 512];
    if disk.read(0, &mut sector).is_err() {
        return out.write_str("ERR disk\r\n");
    }
    if !sector.starts_with(HEADER) || sector[HEADER.len()..].iter().any(|&b| b != 0) {
        return out.write_str("ERR format\r\n");
    }
    let mut names = [[0; 12]; 4];
    let mut texts = [[0; 64]; 4];
    let mut sizes = [0; 4];
    for i in 0..4 {
        if disk.read(FIRST + i as u64, &mut sector).is_err() {
            return out.write_str("ERR disk\r\n");
        }
        if sector == [0; 512] {
            continue;
        }
        match doc_unpack::unpack(&sector, &mut names[i], &mut texts[i]) {
            Some((n, t)) if (1..=12).contains(&n) && t <= 64 && doc_name::valid(&names[i][..n]) => {
                sizes[i] = t
            }
            _ => names[i] = DAMAGED,
        }
    }
    if list {
        out.write_str("FILES")?;
        for name in names {
            if name == DAMAGED {
                out.write_str(" [corrupt]")?;
            } else if name != [0; 12] {
                let end = name.iter().position(|&b| b == 0).unwrap_or(12);
                write!(
                    out,
                    " {}",
                    core::str::from_utf8(&name[..end]).unwrap_or("?")
                )?;
            }
        }
        return out.write_str("\r\n");
    }
    let index = match doc_slot::select(&names, wanted, create) {
        Ok(i) if i < 4 => i,
        Err(1) => return out.write_str("ERR missing\r\n"),
        Err(2) if !names.contains(&DAMAGED) => return out.write_str("ERR full\r\n"),
        _ => return out.write_str("ERR corrupt\r\n"),
    };
    if !create {
        *note = texts[index];
        *len = sizes[index];
        return write!(
            out,
            "NOTE {}\r\n",
            core::str::from_utf8(&note[..*len]).unwrap_or("?")
        );
    }
    // A damaged entry could own this name. Keep the volume available for reads.
    if names.contains(&DAMAGED) {
        return out.write_str("ERR corrupt\r\n");
    }
    let Some(text) = note.get(..*len) else {
        return out.write_str("ERR note\r\n");
    };
    let mut fresh = [0; 512];
    if !doc_pack::pack(wanted, text, &mut fresh) {
        return out.write_str("ERR note\r\n");
    }
    let target = FIRST + index as u64;
    if disk.write(target, &fresh).is_err()
        || disk.flush().is_err()
        || disk.read(target, &mut sector).is_err()
        || sector != fresh
    {
        return out.write_str("ERR disk\r\n");
    }
    out.write_str("STORED\r\n")
}
