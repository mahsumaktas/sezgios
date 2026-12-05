//! Product commands share the existing UART editor, scheduler and block device.
use crate::{console as base_console, store::Sectors};
use core::fmt::{self, Write};
use product_features::{monitor_app, note_app, note_record};
#[path = "files.rs"]
mod files;

const NOTE: u64 = 3;
const BACKUP: u64 = 4;

pub struct Console {
    base: base_console::Console,
    note: [u8; 64],
    len: usize,
    monitor: [u16; 4],
    hint: u8,
}

fn put(disk: &mut impl Sectors, sector: u64, data: &[u8; 512]) -> Result<(), ()> {
    disk.write(sector, data)?;
    disk.flush()?;
    let mut check = [0; 512];
    disk.read(sector, &mut check)?;
    if check == *data {
        Ok(())
    } else {
        Err(())
    }
}

impl Console {
    pub fn counts(&self) -> (u8, u8) {
        self.base.counts()
    }

    pub fn enqueue(&mut self, queue: sezgi_scheduler::Queue) -> bool {
        self.base.enqueue(queue)
    }

    pub fn draw(&self) {
        crate::display::product_panel(&self.note[..self.len], self.monitor[0], self.hint);
    }

    pub fn new() -> Self {
        Self {
            base: base_console::Console::new(),
            note: [0; 64],
            len: 0,
            monitor: [0; 4],
            hint: 0,
        }
    }

    fn show(&self, out: &mut impl Write) -> fmt::Result {
        write!(
            out,
            "NOTE {}\r\n",
            core::str::from_utf8(&self.note[..self.len]).unwrap_or("?")
        )
    }

    fn status(&self, out: &mut impl Write) -> fmt::Result {
        let [pressure, constrained, samples, total] = self.monitor;
        write!(out, "pressure={pressure} constrained={constrained} samples={samples} budget={} total={total}\r\n", self.hint)
    }

    fn sample(&mut self, pressure: u8, runnable: u8, out: &mut impl Write) -> fmt::Result {
        self.hint = monitor_app::update(&mut self.monitor, pressure, runnable);
        self.status(out)
    }

    fn storage(
        &mut self,
        cmd: &[u8],
        disk: Option<&mut impl Sectors>,
        out: &mut impl Write,
    ) -> fmt::Result {
        let Some(disk) = disk else {
            return out.write_str("ERR disk\r\n");
        };
        let mut data = [0; 512];
        if disk.read(0, &mut data).is_err() {
            return out.write_str("ERR disk\r\n");
        }
        let header = b"SEZGI-DISK-1";
        if !data.starts_with(header) || data[header.len()..].iter().any(|&b| b != 0) {
            return out.write_str("ERR format\r\n");
        }
        let sector = if cmd == b"recover" { BACKUP } else { NOTE };
        if disk.read(sector, &mut data).is_err() {
            return out.write_str("ERR disk\r\n");
        }
        let mut note = [0; 64];
        if cmd == b"write" {
            let mut next = [0; 512];
            if !note_record::encode(&self.note[..self.len], &mut next) {
                return out.write_str("ERR note\r\n");
            }
            // Keep the last valid backup if the current record is damaged.
            if note_record::decode(&data, &mut note).is_some() && put(disk, BACKUP, &data).is_err()
            {
                return out.write_str("ERR disk\r\n");
            }
            return out.write_str(if put(disk, NOTE, &next).is_ok() {
                "WRITTEN\r\n"
            } else {
                "ERR disk\r\n"
            });
        }
        if data == [0; 512] {
            return out.write_str("EMPTY\r\n");
        }
        match note_record::decode(&data, &mut note) {
            Some(len) if len <= note.len() => {
                self.note = note;
                self.len = len;
                self.show(out)
            }
            _ => out.write_str("ERR corrupt\r\n"),
        }
    }

    pub fn execute(
        &mut self,
        cmd: &[u8],
        mut disk: Option<&mut impl Sectors>,
        out: &mut impl Write,
    ) -> fmt::Result {
        match cmd {
            b"help" => out.write_str("set TEXT | add TEXT | clear | show | write | read | recover\r\nlist | put NAME | get NAME\r\nmonitor | observe | sample PRESSURE RUNNABLE | step\r\nhelp ping a b next fixed lend status save N load tasks\r\n"),
            cmd if matches!(cmd, b"list" | b"put" | b"get") || cmd.starts_with(b"put ") || cmd.starts_with(b"get ") => {
                files::execute(cmd, disk, &mut self.note, &mut self.len, out)
            }
            b"show" => self.show(out),
            b"read" | b"write" | b"recover" => self.storage(cmd, disk, out),
            b"monitor" => self.status(out),
            b"observe" | b"step" => {
                let (a,b) = self.base.counts();
                self.sample((self.len * 100 / 64) as u8, a.saturating_add(b), out)?;
                if cmd == b"step" {
                    for _ in 0..self.hint {
                        if self.base.counts() == (0, 0) { break; }
                        self.base.execute(b"next", disk.as_deref_mut(), out)?;
                    }
                    self.base.execute(b"status", disk, out)?;
                }
                Ok(())
            }
            cmd if cmd.starts_with(b"sample ") => {
                let mut fields = cmd[7..].split(|&b| b == b' ');
                let parse = |value: Option<&[u8]>| {
                    let value = value?;
                    if !value.iter().all(u8::is_ascii_digit) { return None; }
                    core::str::from_utf8(value).ok()?.parse::<u8>().ok()
                };
                match (parse(fields.next()), parse(fields.next()), fields.next()) {
                    (Some(p), Some(r), None) => self.sample(p,r,out),
                    _ => out.write_str("ERR sample\r\n"),
                }
            }
            cmd if cmd == b"clear" || cmd.starts_with(b"set ") || cmd.starts_with(b"add ") => {
                let mut note = self.note;
                let mut len = self.len;
                if note_app::edit(&mut note, &mut len, cmd) && len <= note.len() {
                    self.note = note;
                    self.len = len;
                    self.show(out)
                } else {
                    out.write_str("ERR note\r\n")
                }
            }
            _ => self.base.execute(cmd, disk, out)
        }
    }
}
