//! Run the scheduler against two synthetic FIFO queues on the development host.
use sezgi_scheduler::{decide, Policy, Queue};
use std::{env, process::ExitCode};

fn label(queue: Queue) -> &'static str {
    match queue {
        Queue::A => "A",
        Queue::B => "B",
    }
}

fn trace(policy: Policy, a_jobs: usize, b_jobs: usize) {
    let (mut a_done, mut b_done) = (0, 0);
    let mut slot = 0;
    while a_done < a_jobs || b_done < b_jobs {
        let decision = decide(policy, slot, a_done < a_jobs, b_done < b_jobs);
        let reserved = label(decision.reserved);
        if let Some(queue) = decision.selected {
            let done = match queue {
                Queue::A => &mut a_done,
                Queue::B => &mut b_done,
            };
            *done += 1;
            let selected = label(queue);
            println!(
                "{}\t{reserved}\t{selected}\t{selected}{done}\t{slot}",
                slot + 1
            );
        } else {
            println!("{}\t{reserved}\t-\t-\t-", slot + 1);
        }
        slot += 1;
    }
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    if let [name, a, b] = args.as_slice() {
        let policy = match name.as_str() {
            "sabit" => Some(Policy::Fixed),
            "odunc" => Some(Policy::Lend),
            _ => None,
        };
        if let (Some(policy), Ok(a), Ok(b)) = (policy, a.parse(), b.parse()) {
            trace(policy, a, b);
            return ExitCode::SUCCESS;
        }
    }
    eprintln!("check_trace <sabit|odunc> <A_COUNT> <B_COUNT>");
    ExitCode::FAILURE
}
