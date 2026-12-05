//! Host-only timing harness. Input bits encode queue readiness and the policy.
use sezgi_scheduler::{decide, Policy, Queue};
use std::fs::{self, File};
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::time::Instant;
use std::{env, io};

fn label(queue: Queue) -> &'static str {
    match queue {
        Queue::A => "A",
        Queue::B => "B",
    }
}

fn reason(reserved: Queue, selected: Option<Queue>) -> String {
    let own = label(reserved);
    match selected {
        Some(q) if q == reserved => format!("Dilim {own} kuyruğuna ayrıldı. İlk iş işlendi."),
        Some(q) => format!("{own} boş olduğu için dilimi {} kullandı.", label(q)),
        None => {
            let other = if reserved == Queue::A { "B" } else { "A" };
            format!("{own} boş. Sabit pay yüzünden {other} kuyruğundaki iş bekliyor.")
        }
    }
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().collect();
    let mode = &args[1];
    let inputs = fs::read(&args[2])?;
    let mut results = vec![0; inputs.len()];
    let explain = mode == "reason" || mode == "log";
    let log = mode == "log";
    let mut writer = BufWriter::new(File::create(&args[4])?);
    let start = Instant::now();
    for (slot, (&bits, result)) in black_box(&inputs).iter().zip(&mut results).enumerate() {
        let policy = if bits & 4 == 0 {
            Policy::Fixed
        } else {
            Policy::Lend
        };
        let d = decide(policy, slot, bits & 1 != 0, bits & 2 != 0);
        let selected = match d.selected {
            None => 0,
            Some(Queue::A) => 1,
            Some(Queue::B) => 2,
        };
        *result = 3 * u8::from(d.reserved == Queue::B) + selected;
        if explain {
            let why = reason(d.reserved, d.selected);
            if log {
                writeln!(
                    writer,
                    "{}\t{}\t{why}",
                    label(d.reserved),
                    d.selected.map(label).unwrap_or("-")
                )?;
                writer.flush()?;
            } else {
                black_box(why);
            }
        }
    }
    let nanos = start.elapsed().as_nanos();
    fs::write(&args[3], results)?;
    println!("{nanos}");
    Ok(())
}
