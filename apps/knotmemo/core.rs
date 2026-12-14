//! KnotMemo's closed set of fictional fixtures and export rules.
#![cfg_attr(not(test), no_std)]

#[cfg(not(test))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    loop {
        core::hint::spin_loop()
    }
}

struct Card {
    fields: [&'static str; 7],
    vcf: [&'static str; 5],
}

// Keep export lines separate from display data. Fixtures use short, plain ASCII values.
macro_rules! sample {
    ($first:literal,$last:literal,$job:literal,$org:literal,$mail:literal,$num:literal,$old:literal,$note:literal) => {
        Card {
            fields: [
                concat!($first, " ", $last),
                $job,
                $org,
                concat!($mail, "@example.org"),
                concat!("+1 202 555 ", $num),
                $note,
                concat!("+1 202 555 ", $old),
            ],
            vcf: [
                concat!(
                    "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:",
                    $first,
                    " ",
                    $last,
                    "\r\nN:",
                    $last,
                    ";",
                    $first,
                    ";;;\r\n"
                ),
                concat!("TITLE:", $job, "\r\n"),
                concat!("ORG:", $org, "\r\n"),
                concat!("EMAIL;TYPE=INTERNET:", $mail, "@example.org\r\n"),
                concat!("TEL;TYPE=CELL:+1 202 555 ", $num, "\r\n"),
            ],
        }
    };
}

const CARDS: [Card; 9] = [
    sample!(
        "Alba",
        "Example",
        "Print designer",
        "Folio House",
        "alba",
        "0101",
        "0141",
        "Met at a letterpress workshop. Ask about the spring poster series."
    ),
    sample!(
        "Bram",
        "Sample",
        "Type designer",
        "Arc Type",
        "bram",
        "0102",
        "0142",
        "Shared a type specimen at the book fair."
    ),
    sample!(
        "Cleo",
        "Demo",
        "Ceramic artist",
        "Umber Kiln",
        "cleo",
        "0103",
        "0143",
        "Ask about testing the new glaze."
    ),
    sample!(
        "Dara",
        "Example",
        "Bookbinder",
        "Linen Editions",
        "dara",
        "0104",
        "0144",
        "Suggested a cloth cover for the next issue."
    ),
    sample!(
        "Emil",
        "Sample",
        "Photographer",
        "Soft Focus",
        "emil",
        "0105",
        "0145",
        "Discussed a portrait session in natural light."
    ),
    sample!(
        "Fia",
        "Demo",
        "Illustrator",
        "Dapple Studio",
        "fia",
        "0106",
        "0146",
        "Interested in an illustrated city guide."
    ),
    sample!(
        "Gio",
        "Example",
        "Curator",
        "Grid Gallery",
        "gio",
        "0107",
        "0147",
        "Scanned at the winter exhibition."
    ),
    sample!(
        "Hana",
        "Sample",
        "Paper artist",
        "Petal Press",
        "hana",
        "0108",
        "0148",
        "Scanned at a recycled paper demonstration."
    ),
    sample!(
        "Ira",
        "Demo",
        "Editor",
        "Ink Journal",
        "ira",
        "0109",
        "0149",
        "Scanned at the independent publishing fair."
    ),
];

const COUNT: u32 = CARDS.len() as u32;
const BASE: u32 = 6;

#[no_mangle]
pub extern "C" fn count() -> u32 {
    COUNT
}

// Low bits track cards in the book. Upper bits track confirmed phone numbers.
// No action reinstates the crossed-out number. Reload discards the entire state.
#[no_mangle]
pub extern "C" fn initial() -> u32 {
    let visible = (1 << BASE) - 1;
    visible | (visible << COUNT)
}

#[no_mangle]
pub extern "C" fn visible(state: u32, id: u32) -> u32 {
    if id >= COUNT {
        return 0;
    }
    (state >> id) & 1
}

// action 0 = remove, 1 = save without phone, 2 = confirm correction and save.
#[no_mangle]
pub extern "C" fn apply(state: u32, id: u32, action: u32) -> u32 {
    if id >= COUNT || action > 2 {
        return state;
    }
    let bit = 1 << id;
    let clear = state & !(bit | (bit << COUNT));
    match action {
        0 => clear,
        1 => clear | bit,
        _ => clear | bit | (bit << COUNT),
    }
}

#[no_mangle]
pub extern "C" fn next_sample(state: u32) -> u32 {
    (BASE..COUNT)
        .chain(0..BASE)
        .find(|&id| visible(state, id) == 0)
        .unwrap_or(COUNT)
}

// Read-only fixed UTF-8 slices. View 0 displays saved fields. View 1 reviews
// a fixture. View 2 exposes exactly one selected vCard fragment per call.
fn value(state: u32, id: u32, view: u32, key: u32, mask: u32) -> &'static str {
    if id >= COUNT {
        return "";
    }
    let card = &CARDS[id as usize];
    let index = key as usize;
    if view == 1 {
        return card.fields.get(index).copied().unwrap_or("");
    }
    if visible(state, id) == 0 || (key == 4 && state & (1 << (id + COUNT)) == 0) {
        return "";
    }
    match view {
        0 if key <= 5 => card.fields[index],
        2 if key == 5 => "END:VCARD\r\n",
        2 if key == 0 || (key <= 4 && mask & (1 << key) != 0) => card.vcf[index],
        _ => "",
    }
}

#[no_mangle]
pub extern "C" fn pointer(state: u32, id: u32, view: u32, key: u32, mask: u32) -> *const u8 {
    value(state, id, view, key, mask).as_ptr()
}

#[no_mangle]
pub extern "C" fn length(state: u32, id: u32, view: u32, key: u32, mask: u32) -> usize {
    value(state, id, view, key, mask).len()
}

#[cfg(test)]
mod tests {
    use super::*;
    fn export(state: u32, id: u32, mask: u32) -> String {
        (0..6).map(|k| value(state, id, 2, k, mask)).collect()
    }
    #[test]
    fn selective_exports() {
        for id in 0..COUNT {
            let s = apply(0, id, 2);
            for mask in 0..32 {
                let v = export(s, id, mask);
                assert!(v.starts_with("BEGIN:VCARD\r\nVERSION:3.0\r\nFN:"));
                assert!(v.ends_with("END:VCARD\r\n"));
                assert!(v.lines().all(|line| line.len() <= 75));
                for key in 1..=4 {
                    assert_eq!(v.contains(value(s, id, 1, key, 0)), mask & (1 << key) != 0);
                }
                assert!(!v.contains(value(s, id, 1, 5, 0)));
                assert!(!v.contains(value(s, id, 1, 6, 0)));
            }
        }
    }
    #[test]
    fn corrections_are_explicit() {
        let mut s = initial();
        for id in BASE..COUNT {
            assert_eq!(next_sample(s), id);
            assert_eq!(export(s, id, 31), "");
            s = apply(s, id, 1);
            assert!(!export(s, id, 31).contains("TEL:"));
            assert!(!export(s, id, 31).contains("TEL;"));
            s = apply(s, id, 2);
            assert!(export(s, id, 31).contains("TEL;"));
        }
        assert_eq!(next_sample(s), COUNT);
        assert_eq!(next_sample(apply(s, 1, 0)), 1);
        assert_eq!(apply(s, u32::MAX, 1), s);
        assert_eq!(value(s, 1, 2, u32::MAX, 31), "");
    }
}
