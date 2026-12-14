// SPDX-License-Identifier: MIT
#![cfg_attr(not(test), no_std)]

#[cfg(not(test))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    #[cfg(target_arch = "wasm32")]
    core::arch::wasm32::unreachable();
    #[cfg(not(target_arch = "wasm32"))]
    loop {}
}

// Ages and intervals are whole UTC days. Zero represents an absent review.
#[no_mangle]
pub extern "C" fn review(today: u32, last: u32, interval: u32) -> i32 {
    if interval == 0 || interval > 365 || last > today || today > 3_000_000 {
        return -2;
    }
    if last == 0 {
        return -1;
    }
    (last + interval).saturating_sub(today) as i32
}

// A dispute needs two distinct citations. Claims marked unknown can remain open.
// Relations describe actual links, so an open question cannot establish one.
#[no_mangle]
pub extern "C" fn validate(status: u32, sources: u32, from: u32, to: u32) -> u32 {
    if status > 4 || from == 0 {
        return 1;
    }
    if from == to {
        return 2;
    }
    if to != 0 && status == 4 {
        return 3;
    }
    if status == 3 && sources < 2 {
        return 4;
    }
    if status != 4 && sources == 0 {
        return 5;
    }
    0
}

// Priority orders the manual worklist. A dispute can outrank a recent review.
// Unwatched profiles can still receive a manually requested review.
#[no_mangle]
pub extern "C" fn priority(watch: u32, queued: u32, days: i32, conflicts: u32, open: u32) -> u32 {
    if queued > 0 {
        return 5;
    }
    if watch == 0 || days < -1 {
        return 0;
    }
    if conflicts > 0 {
        return 4;
    }
    if days == -1 {
        return 3;
    }
    if days == 0 {
        return 2;
    }
    if open > 0 {
        return 1;
    }
    0
}

// Corrections are append-only. A claim can replace one current assertion
// on its own profile. The browser supplies whether the predecessor is current.
#[no_mangle]
pub extern "C" fn revision(subject: u32, prior_subject: u32, current: u32) -> bool {
    subject > 0 && (prior_subject == 0 || (prior_subject == subject && current == 1))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn review_edges() {
        assert_eq!(review(400, 396, 5), 1);
        assert_eq!(review(400, 395, 5), 0);
        assert_eq!(review(400, 0, 1), -1);
        assert_eq!(review(400, 401, 1), -2);
        assert_eq!(review(400, 397, 0), -2);
    }
    #[test]
    fn evidence() {
        assert_eq!(validate(3, 1, 1, 0), 4);
        assert_eq!(validate(3, 2, 1, 0), 0);
        assert_eq!(validate(4, 0, 1, 0), 0);
        assert_eq!(validate(4, 0, 1, 2), 3);
        assert_eq!(validate(0, 1, 1, 1), 2);
        assert_eq!(validate(1, 0, 1, 2), 5);
    }
    #[test]
    fn ordering() {
        assert!(priority(0, 1, 5, 0, 0) > priority(1, 0, 0, 2, 1));
        assert!(priority(1, 0, 20, 1, 0) > priority(1, 0, -1, 0, 1));
        assert_eq!(priority(0, 0, 0, 2, 1), 0);
        assert_eq!(priority(1, 0, 4, 0, 1), 1);
    }
    #[test]
    fn preserve_history() {
        assert!(revision(1, 0, 0));
        assert!(revision(2, 2, 1));
        assert!(!revision(1, 2, 1));
        assert!(!revision(1, 1, 0));
    }
}
