// SPDX-License-Identifier: MIT
//! Deterministic ZIP for reviewed, static UTF-8 release trees.
//! Use a trusted, separately reviewed manifest. Never package private installations.
//! File names cannot establish whether content is safe for publication.
//! Build: rustc --edition=2021 -O scripts/package.rs -o pack
//! Usage: pack SOURCE_DIR APPROVED_MANIFEST OUTPUT.zip
#![forbid(unsafe_code)]
use std::{
    collections::BTreeSet,
    env, fs,
    io::{self, Read, Write},
    path::{Component, Path, PathBuf},
    process::ExitCode,
};

type Result<T> = io::Result<T>;
const MIB: usize = 1024 * 1024;
fn require(ok: bool, msg: &'static str) -> Result<()> {
    if ok {
        Ok(())
    } else {
        Err(io::Error::new(io::ErrorKind::InvalidData, msg))
    }
}

fn clean_path(p: &Path) -> Result<PathBuf> {
    let mut path = env::current_dir()?;
    if p.is_absolute() {
        path.clear();
    }
    for part in p.components() {
        require(
            !matches!(part, Component::ParentDir),
            "Parent paths forbidden",
        )?;
        path.push(part);
        if !matches!(part, Component::Prefix(_)) {
            require(
                !path.symlink_metadata()?.file_type().is_symlink(),
                "Symlink forbidden",
            )?;
        }
    }
    path.canonicalize()
}

// Direction controls make a file read differently from its real bytes.
// Tag characters are invisible. Both can hide content from a human reviewer.
// Joiners stay, as Indic scripts need them. Other invisible characters can still pass.
fn hides_order(c: char) -> bool {
    matches!(c, '\u{61c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}'
        | '\u{2066}'..='\u{2069}' | '\u{e0000}'..='\u{e007f}')
}

fn text(path: &Path, limit: usize) -> Result<String> {
    let m = path.symlink_metadata()?;
    require(
        m.is_file() && m.len() <= limit as u64,
        "Expected bounded regular file",
    )?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        require(m.nlink() == 1, "Hard links forbidden")?;
    }
    let mut s = String::new();
    fs::File::open(path)?
        .take(limit as u64 + 1)
        .read_to_string(&mut s)?;
    require(
        s.len() <= limit
            && !s.trim().is_empty()
            && !s
                .chars()
                .any(|c| c.is_control() && !matches!(c, '\r' | '\n' | '\t')),
        "Expected nonempty UTF-8 text",
    )?;
    require(
        !s.chars().any(hides_order),
        "Text direction controls and tag characters forbidden",
    )?;
    Ok(s)
}

fn safe_name(s: &str) -> bool {
    let bytes = s.as_bytes();
    !s.is_empty()
        && s.len() <= 64
        && bytes[0].is_ascii_alphanumeric()
        && bytes
            .iter()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || matches!(b, b'-' | b'_'))
        && ![
            "private",
            "personal",
            "secret",
            "credential",
            "internal",
            "token",
            "password",
        ]
        .iter()
        .any(|word| s.contains(word))
        && !matches!(s, "con" | "prn" | "aux" | "nul")
        && !(s.len() == 4
            && (s.starts_with("com") || s.starts_with("lpt"))
            && bytes[3].is_ascii_digit())
}

fn allowed(s: &str) -> bool {
    matches!(s, "SKILL.md" | "LICENSE" | "CREDITS.md" | "agents/openai.yaml" | "assets/icon.svg")
        || [("references/", ".md"), ("scripts/", ".rs")]
            .iter()
            .any(|(dir, ext)| {
                s.strip_prefix(dir)
                    .and_then(|file| file.strip_suffix(ext))
                    .is_some_and(safe_name)
            })
}
fn approve(s: &str) -> Result<BTreeSet<&str>> {
    let mut list = BTreeSet::new();
    for line in s.lines() {
        require(
            allowed(line) && list.insert(line) && list.len() <= 128,
            "Invalid, duplicate or excess manifest entry",
        )?;
    }
    require(
        list.contains("SKILL.md") && list.contains("LICENSE"),
        "Manifest requires SKILL.md and LICENSE",
    )?;
    Ok(list)
}

fn check_tree(root: &Path, dir: &str, list: &BTreeSet<&str>) -> Result<()> {
    for entry in fs::read_dir(root.join(dir))? {
        let entry = entry?;
        let file = entry.file_name();
        let name = file.to_str().unwrap_or("");
        let kind = entry.file_type()?;
        if dir.is_empty() && kind.is_dir() && matches!(name, "agents" | "scripts" | "references" | "assets") {
            let prefix = format!("{name}/");
            require(
                list.iter().any(|f| f.starts_with(&prefix)),
                "Unlisted directory",
            )?;
            check_tree(root, &prefix, list)?;
        } else {
            require(
                !name.is_empty()
                    && kind.is_file()
                    && list.contains(format!("{dir}{name}").as_str()),
                "Unexpected entry in release tree",
            )?;
        }
    }
    Ok(())
}

fn crc32(data: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &byte in data {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = (crc >> 1) ^ if crc & 1 != 0 { 0xedb88320 } else { 0 };
        }
    }
    !crc
}
fn short(out: &mut Vec<u8>, n: u16) {
    out.extend(n.to_le_bytes());
}
fn long(out: &mut Vec<u8>, n: u32) {
    out.extend(n.to_le_bytes());
}

// ZIP32, stored entries, ASCII paths, fixed 1980-01-01, no host metadata.
// Limits above keep offsets and sizes within u32, paths and counts within u16.
#[derive(Default)]
struct Zip {
    data: Vec<u8>,
    directory: Vec<u8>,
    count: u16,
}
impl Zip {
    fn append(&mut self, name: &str, body: &[u8]) {
        let start = self.data.len() as u32;
        let mut common = Vec::new();
        for n in [20, 0, 0, 0, 33] {
            short(&mut common, n);
        }
        long(&mut common, crc32(body));
        for _ in 0..2 {
            long(&mut common, body.len() as u32);
        }
        short(&mut common, name.len() as u16);
        short(&mut common, 0);
        long(&mut self.data, 0x04034b50);
        self.data.extend(&common);
        self.data.extend(name.as_bytes());
        self.data.extend(body);
        long(&mut self.directory, 0x02014b50);
        short(&mut self.directory, 20);
        self.directory.extend(&common);
        self.directory.extend([0u8; 10]);
        long(&mut self.directory, start);
        self.directory.extend(name.as_bytes());
        self.count += 1;
    }
    fn finish(mut self) -> Vec<u8> {
        let start = self.data.len() as u32;
        self.data.extend(&self.directory);
        long(&mut self.data, 0x06054b50);
        for n in [0, 0, self.count, self.count] {
            short(&mut self.data, n);
        }
        long(&mut self.data, self.directory.len() as u32);
        long(&mut self.data, start);
        short(&mut self.data, 0);
        self.data
    }
}
fn build(source: &Path, manifest: &Path) -> Result<Vec<u8>> {
    let root = clean_path(source)?;
    let prefix = root.file_name().and_then(|s| s.to_str()).unwrap_or("");
    require(
        safe_name(prefix)
            && !prefix.contains('_')
            && !prefix.ends_with('-')
            && !prefix.contains("--"),
        "Invalid skill directory name",
    )?;
    let raw = text(&clean_path(manifest)?, 32 * 1024)?;
    let list = approve(&raw)?;
    check_tree(&root, "", &list)?;
    let mut zip = Zip::default();
    let mut total = 0;
    for file in list {
        let content = text(&root.join(file), 2 * MIB)?;
        total += content.len();
        require(total <= 8 * MIB, "Release exceeds 8 MiB")?;
        zip.append(&format!("{prefix}/{file}"), content.as_bytes());
    }
    Ok(zip.finish())
}
fn pack(source: &Path, manifest: &Path, dest: &Path) -> Result<()> {
    require(
        dest.extension().is_some_and(|s| s == "zip"),
        "Expected .zip destination",
    )?;
    let parent = clean_path(dest.parent().unwrap_or(Path::new(".")))?;
    require(
        !parent.starts_with(clean_path(source)?),
        "Output must be outside source",
    )?;
    let bytes = build(source, manifest)?;
    let mut options = fs::OpenOptions::new();
    options.create_new(true).write(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut file = options.open(dest)?;
    if let Err(e) = file.write_all(&bytes).and_then(|_| file.sync_all()) {
        drop(file);
        let _ = fs::remove_file(dest);
        return Err(e);
    }
    Ok(())
}
fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).map(PathBuf::from).collect();
    let [source, manifest, dest] = args.as_slice() else {
        eprintln!("Usage: pack SOURCE_DIR APPROVED_MANIFEST OUTPUT.zip");
        return ExitCode::from(2);
    };
    match pack(source, manifest, dest) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("Packaging refused: {e}");
            ExitCode::FAILURE
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn known_checksum() {
        assert_eq!(crc32(b"123456789"), 0xcbf43926);
    }
    #[test]
    fn manifest_is_explicit() {
        let base = "SKILL.md\nLICENSE\n";
        for s in [
            "../file",
            "scripts/../../data.rs",
            "references/private-key.md",
            "references/.hidden.md",
            "scripts/back\\slash.rs",
            "scripts/aux.rs",
            "SKILL.md",
            "agents/other.yaml",
            "CREDITS.txt",
            "credits.md",
            "assets/other.svg",
            "scripts/x.md",
            "",
        ] {
            assert!(approve(&format!("{base}{s}\n")).is_err());
        }
        assert!(approve("SKILL.md").is_err());
        assert!(approve(&format!(
            "{base}CREDITS.md\nscripts/parse_json.rs\nreferences/example.md\nagents/openai.yaml\nassets/icon.svg"
        ))
        .is_ok());
    }
    #[test]
    fn release_checks() -> Result<()> {
        let temp = env::temp_dir().join(format!("zip-check-{}", std::process::id()));
        fs::create_dir(&temp)?;
        let dir = temp.join("example");
        fs::create_dir(&dir)?;
        let manifest = temp.join("approved");
        let dest = temp.join("demo.zip");
        fs::write(&manifest, "SKILL.md\nLICENSE")?;
        fs::write(dir.join("SKILL.md"), "sample")?;
        assert!(build(&dir, &manifest).is_err());
        let license = dir.join("LICENSE");
        fs::write(&license, "test")?;
        pack(&dir, &manifest, &dest)?;
        assert!(pack(&dir, &manifest, &dest).is_err());
        fs::write(&manifest, "LICENSE\r\nSKILL.md\r\n")?;
        assert_eq!(build(&dir, &manifest)?, fs::read(&dest)?);
        assert!(pack(&dir, &manifest, &dir.join("out.zip")).is_err());
        let extra = dir.join(".hidden");
        fs::write(&extra, "unexpected")?;
        assert!(build(&dir, &manifest).is_err());
        fs::remove_file(extra)?;
        for input in [vec![0], vec![255], vec![b'a'; 2 * MIB + 1]] {
            fs::write(&license, input)?;
            assert!(build(&dir, &manifest).is_err());
        }
        for hidden in ["a\u{61c}b", "a\u{200e}b", "a\u{200f}b", "a\u{202e}b", "a\u{2066}b", "a\u{e0041}b"] {
            fs::write(&license, hidden)?;
            assert!(build(&dir, &manifest).is_err());
        }
        fs::write(&license, "joined \u{200d} text")?;
        assert!(build(&dir, &manifest).is_ok());
        #[cfg(unix)]
        {
            use std::os::unix::fs::symlink;
            fs::remove_file(&license)?;
            symlink(&manifest, &license)?;
            assert!(build(&dir, &manifest).is_err());
            fs::remove_file(&license)?;
            fs::write(&license, "test")?;
            symlink(&dir, temp.join("alias"))?;
            assert!(build(&temp.join("alias"), &manifest).is_err());
        }
        fs::remove_dir_all(&temp)
    }
}
