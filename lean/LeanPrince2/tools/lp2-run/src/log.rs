//! The observation log: `obs.jsonl`, one JSON object per line, append-only, fsync per line. Only `input` and
//! `obs` reach Lean (`LP2.Ptx.Observable`); `aux` is for people. Hand-written JSON: std only.

use std::fs::{File, OpenOptions};
use std::io::Write;
use std::path::Path;

pub struct Log {
    file: File,
}

/// A JSON string literal.
pub fn js(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 2);
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

/// `{"k":v,…}` from already-rendered values.
pub fn obj(fields: &[(&str, String)]) -> String {
    let mut o = String::from("{");
    for (i, (k, v)) in fields.iter().enumerate() {
        if i > 0 {
            o.push(',');
        }
        o.push_str(&js(k));
        o.push(':');
        o.push_str(v);
    }
    o.push('}');
    o
}

impl Log {
    pub fn create(path: &Path) -> Result<Log, String> {
        if path.exists() {
            return Err(format!("{}: exists; a log is never rewritten", path.display()));
        }
        let file = OpenOptions::new().create_new(true).append(true).open(path).map_err(|e| format!("{}: {e}", path.display()))?;
        Ok(Log { file })
    }

    /// Append one line and fsync it.
    pub fn line(&mut self, json: &str) -> Result<(), String> {
        self.file.write_all(json.as_bytes()).and_then(|_| self.file.write_all(b"\n")).and_then(|_| self.file.sync_data())
            .map_err(|e| format!("obs.jsonl: {e}"))
    }
}

/// Words as `8·n` hex digits, each word most significant digit first (the `.hex` form, without newlines).
pub fn words_hex(words: &[u32]) -> String {
    let mut s = String::with_capacity(words.len() * 8);
    for w in words {
        s.push_str(&format!("{w:08x}"));
    }
    s
}

/// Little-endian bytes as words.
pub fn words_of(bytes: &[u8]) -> Vec<u32> {
    bytes.chunks_exact(4).map(|c| u32::from_le_bytes([c[0], c[1], c[2], c[3]])).collect()
}

pub fn bytes_of(words: &[u32]) -> Vec<u8> {
    let mut b = Vec::with_capacity(words.len() * 4);
    for w in words {
        b.extend_from_slice(&w.to_le_bytes());
    }
    b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn json_strings() {
        assert_eq!(js("a\"b\\c\n"), "\"a\\\"b\\\\c\\n\"");
        assert_eq!(obj(&[("k", "1".into()), ("s", js("x"))]), "{\"k\":1,\"s\":\"x\"}");
    }

    #[test]
    fn words() {
        let w = vec![0x3f800000u32, 0x80000000];
        assert_eq!(words_hex(&w), "3f80000080000000");
        assert_eq!(words_of(&bytes_of(&w)), w);
    }
}
