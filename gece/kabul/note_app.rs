#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_app.rs"]
mod note_app;
#[path = "../../boot/note_buffer.rs"]
mod note_buffer;
#[path = "../../boot/note_command.rs"]
mod note_command;
#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let mut buf = [0xaa; 64];
        let mut n = 0;
        for (cmd, expected) in [
            (&b"set A"[..], &b"A"[..]),
            (b"add  B", b"A B"),
            (b"add ", b"A B"),
            (b"set ", b""),
            (b"add Q", b"Q"),
            (b"clear", b""),
        ] {
            assert!(note_app::edit(&mut buf, &mut n, cmd));
            assert_eq!(&buf[..n], expected);
            assert!(buf[n..].iter().all(|&b| b == 0));
        }
        for (len, cmd) in [
            (63, &b"add xx"[..]),
            (1, b"clear now"),
            (1, b"set bad\n"),
            (usize::MAX, b"clear"),
        ] {
            buf = [b'_'; 64];
            n = len;
            assert!(!note_app::edit(&mut buf, &mut n, cmd));
            assert_eq!((buf, n), ([b'_'; 64], len));
        }
    }
}
