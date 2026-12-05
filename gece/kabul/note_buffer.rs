#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_buffer.rs"]
mod note_buffer;
#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        let mut buf = [b'x'; 64];
        let mut n = 63;
        assert!(note_buffer::apply(&mut buf, &mut n, 2, b"!"));
        assert_eq!((buf[63], n), (b'!', 64));
        assert!(note_buffer::apply(&mut buf, &mut n, 1, b"OK"));
        assert_eq!((&buf[..2], n), (&b"OK"[..], 2));
        assert_eq!(buf[2..], [0; 62]);
        assert!(note_buffer::apply(&mut buf, &mut n, 0, b""));
        assert_eq!((buf, n), ([0; 64], 0));
    }
    #[test]
    fn rejects_without_touching_state() {
        for (start, op, text, fill) in [
            (63, 2, &b"zz"[..], b'a'),
            (3, 0, b"x", b'a'),
            (3, 9, b"", b'a'),
            (usize::MAX, 1, b"ok", b'a'),
            (3, 1, b"ok", 0xff),
            (3, 1, b"\0", b'a'),
        ] {
            let mut buf = [fill; 64];
            let mut n = start;
            assert!(!note_buffer::apply(&mut buf, &mut n, op, text));
            assert_eq!((buf, n), ([fill; 64], start));
        }
    }
}
