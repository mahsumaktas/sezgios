#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![allow(dead_code)]

#[path = "../../boot/note_command.rs"]
mod note_command;
#[path = "../../boot/note_text.rs"]
mod note_text;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn acceptance() {
        for (cmd, op, payload) in [
            (&b"set "[..], 1, &b""[..]),
            (b"add  X ", 2, b" X "),
            (b"clear", 0, b""),
            (b"set clear", 1, b"clear"),
        ] {
            assert_eq!(note_command::parse(cmd), Some((op, payload)));
        }
        for cmd in [
            &b""[..],
            b"add",
            b"set",
            b"set\tfoo",
            b"clear ",
            b"Set x",
            b" add X",
            b"add \xff",
            b"set x\n",
        ] {
            assert_eq!(note_command::parse(cmd), None);
        }
        let mut full = [b'x'; 69];
        full[..4].copy_from_slice(b"set ");
        assert_eq!(note_command::parse(&full[..68]), Some((1, &full[4..68])));
        assert_eq!(note_command::parse(&full), None);
    }
}
