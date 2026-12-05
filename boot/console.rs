use crate::{disk_commands, store::Sectors};
use core::fmt::{self, Write};
use sezgi_scheduler::{decide, Policy, Queue};

pub enum Event {
    None,
    Insert(u8),
    Erase,
    Submit,
    TooLong,
}

#[cfg(sezgi_product)]
const LINE_CAPACITY: usize = 68; // "set " plus a full note.
#[cfg(not(sezgi_product))]
const LINE_CAPACITY: usize = 32;

pub struct Line {
    bytes: [u8; LINE_CAPACITY],
    len: usize,
    overflow: bool,
    after_cr: bool,
}

impl Line {
    pub const fn new() -> Self {
        Self {
            bytes: [0; LINE_CAPACITY],
            len: 0,
            overflow: false,
            after_cr: false,
        }
    }

    pub fn value(&self) -> &[u8] {
        &self.bytes[..self.len]
    }

    pub fn clear(&mut self) {
        self.len = 0;
        self.overflow = false;
    }

    pub fn feed(&mut self, byte: u8) -> Event {
        let follows_cr = self.after_cr;
        self.after_cr = byte == b'\r';
        match byte {
            b'\n' if follows_cr => Event::None,
            b'\r' | b'\n' if self.overflow => Event::TooLong,
            b'\r' | b'\n' => Event::Submit,
            _ if self.overflow => Event::None,
            8 | 127 if self.len != 0 => {
                self.len -= 1;
                Event::Erase
            }
            32..=126 if self.len == self.bytes.len() => {
                self.overflow = true;
                Event::None
            }
            32..=126 => {
                self.bytes[self.len] = byte;
                self.len += 1;
                Event::Insert(byte)
            }
            _ => Event::None,
        }
    }
}

pub struct Console {
    a: u8,
    b: u8,
    slot: usize,
    policy: Policy,
}

impl Console {
    pub const fn new() -> Self {
        Self {
            a: 0,
            b: 0,
            slot: 0,
            policy: Policy::Fixed,
        }
    }

    #[cfg(sezgi_screen)]
    pub fn counts(&self) -> (u8, u8) {
        (self.a, self.b)
    }

    pub fn enqueue(&mut self, queue: Queue) -> bool {
        let count = match queue {
            Queue::A => &mut self.a,
            Queue::B => &mut self.b,
        };
        if let Some(next) = count.checked_add(1) {
            *count = next;
            return true;
        }
        false
    }

    pub fn execute(
        &mut self,
        command: &[u8],
        disk: Option<&mut impl Sectors>,
        out: &mut impl Write,
    ) -> fmt::Result {
        match command {
            b"" => Ok(()),
            b"help" => out.write_str("help ping a b next fixed lend status save N load tasks\r\n"),
            b"tasks" => match crate::timer::run() {
                Ok(sample) => write!(
                    out,
                    "ticks={} A={} B={}\r\n",
                    sample.ticks, sample.a, sample.b
                ),
                Err(reason) => write!(out, "ERR tasks {reason}\r\n"),
            },
            b"load" => disk_commands::load(disk, out),
            b"save" => out.write_str("ERR value\r\n"),
            line if line.starts_with(b"save ") => disk_commands::save(disk, &line[5..], out),
            b"ping" => out.write_str("pong\r\n"),
            b"a" | b"b" => {
                let queue = if command == b"a" { Queue::A } else { Queue::B };
                if !self.enqueue(queue) {
                    return out.write_str("ERR full\r\n");
                }
                self.status(out)
            }
            b"status" => self.status(out),
            b"fixed" => {
                self.policy = Policy::Fixed;
                out.write_str("policy=fixed\r\n")
            }
            b"lend" => {
                self.policy = Policy::Lend;
                out.write_str("policy=lend\r\n")
            }
            b"next" => {
                let decision = decide(self.policy, self.slot, self.a != 0, self.b != 0);
                self.slot = (self.slot + 1) % 3;
                let selected = match decision.selected {
                    Some(Queue::A) => {
                        self.a -= 1;
                        "A"
                    }
                    Some(Queue::B) => {
                        self.b -= 1;
                        "B"
                    }
                    None => "-",
                };
                let reserved = match decision.reserved {
                    Queue::A => "A",
                    Queue::B => "B",
                };
                write!(out, "reserved={} selected={}\r\n", reserved, selected)
            }
            _ => out.write_str("ERR command\r\n"),
        }
    }

    fn status(&self, out: &mut impl Write) -> fmt::Result {
        write!(out, "A={} B={}\r\n", self.a, self.b)
    }
}
