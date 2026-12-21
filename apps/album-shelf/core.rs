// SPDX-License-Identifier: MIT
//! Album Shelf. A deterministic eight-track sequencer and catalogue.
#![cfg_attr(not(test), no_std)]
#[cfg(not(test))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    #[cfg(target_arch = "wasm32")]
    core::arch::wasm32::unreachable();
    #[cfg(not(target_arch = "wasm32"))]
    loop {
        core::hint::spin_loop();
    }
}

const TRACKS: u32 = 8;
const RATE: usize = 24_000;
const BPM: [u32; 8] = [96, 78, 118, 108, 72, 128, 84, 102];

#[no_mangle]
pub extern "C" fn tempo(track: u32) -> u32 {
    BPM[(track % TRACKS) as usize]
}

#[no_mangle]
pub extern "C" fn artist(track: u32) -> u32 {
    (track % TRACKS) % 4
}

#[no_mangle]
pub extern "C" fn genre(track: u32) -> u32 {
    (track % TRACKS) % 3 + 1
}

// Views: all, saved, followed artists. Genre 0 accepts all genres.
#[no_mangle]
pub extern "C" fn catalogue(style: u32, saved: u32, follows: u32, view: u32, search: u32) -> u32 {
    let mut set = 0;
    for i in 0..TRACKS {
        if (style == 0 || genre(i) == style)
            && match view {
                0 => true,
                1 => saved & (1 << i) != 0,
                2 => follows & (1 << artist(i)) != 0,
                _ => false,
            }
        {
            set |= 1 << i;
        }
    }
    set & search
}

#[no_mangle]
pub extern "C" fn advance(track: u32, set: u32, back: u32) -> u32 {
    for n in 1..=TRACKS {
        let i = (track % TRACKS + if back == 0 { n } else { TRACKS - n }) % TRACKS;
        if set & (1 << i) != 0 {
            return i;
        }
    }
    track % TRACKS
}

#[no_mangle]
pub extern "C" fn sample_rate() -> u32 {
    RATE as u32
}

#[no_mangle]
pub extern "C" fn sample_count(track: u32) -> u32 {
    (RATE as u32 * 30 / tempo(track)) * 64
}

// Equal-tempered semitone ratios. Phase in cycles. Bounded parabolic sine approximation.
const TUNE: [f32; 12] = [
    1., 1.05946, 1.12246, 1.18921, 1.25992, 1.33484, 1.41421, 1.49831, 1.5874, 1.68179, 1.7818,
    1.88775,
];
fn pitch(semitones: u32) -> f32 {
    55. * TUNE[(semitones % 12) as usize] * (1u32 << (semitones / 12)) as f32
}
fn wave(phase: f32) -> f32 {
    let t = phase - phase as u32 as f32;
    let x = if t < 0.5 { t * 2. } else { (t - 1.) * 2. };
    let y = 4. * x * (1. - x.abs());
    y * (0.775 + 0.225 * y.abs())
}
fn envelope(t: f32, attack: f32) -> f32 {
    (t * attack).min(1.) * (1. - t).max(0.)
}
const CHORDS: [[u32; 4]; 8] = [
    [0, 5, 3, 7],
    [0, 8, 3, 10],
    [0, 7, 5, 3],
    [0, 10, 8, 5],
    [0, 3, 8, 5],
    [0, 5, 10, 7],
    [0, 8, 5, 10],
    [0, 3, 5, 10],
];
const MELODY: [[u32; 8]; 8] = [
    [0, 7, 12, 0, 15, 12, 7, 12],
    [12, 0, 7, 0, 0, 15, 12, 0],
    [7, 12, 7, 15, 0, 7, 12, 0],
    [0, 0, 12, 19, 12, 0, 15, 7],
    [19, 0, 0, 12, 0, 0, 7, 0],
    [12, 7, 15, 19, 0, 12, 7, 17],
    [7, 0, 12, 0, 15, 0, 0, 7],
    [0, 19, 15, 7, 0, 12, 0, 15],
];
fn compose(track: u32, pcm: &mut [i16]) {
    let idx = (track % TRACKS) as usize;
    let step = sample_count(track) as usize / 64;
    let key = [3, 0, 5, 7, 2, 8, 0, 5][idx];
    let mut seed = 9817u32 + idx as u32;
    let beat = step * 2;
    let total = step * 64;
    let delay = 3 * step;
    let mut last_noise = 0.;
    for number in 0..64 {
        let bar = number / 8;
        let pulse = number % 8;
        let root = CHORDS[idx][bar % 4];
        let third = if matches!(root, 3 | 8 | 10) { 4 } else { 3 };
        let bass = pitch(key + root);
        let middle = pitch(key + root + third) * 2.;
        let note = MELODY[idx][(pulse + if bar >= 4 && bar % 2 == 1 { 2 } else { 0 }) % 8];
        let lead = pitch(key + root + note) * 4.;
        let drums = (bar != 0 || idx % 2 == 0) && bar != 7 && idx != 4;
        for i in 0..step {
            let at = number * step + i;
            let t = i as f32 / RATE as f32;
            let u = i as f32 / step as f32;
            let b = (at % beat) as f32 / beat as f32;
            let bt = b * beat as f32 / RATE as f32;
            let chord_t = (at % (step * 8)) as f32 / RATE as f32;
            let pad =
                (wave(chord_t * bass * 2.) + wave(chord_t * middle) + wave(chord_t * bass * 3.002))
                    * envelope((pulse as f32 + u) / 8., 6.)
                    * 0.058;
            let mut signal = pad + wave(bass * bt) * envelope(b, 22.) * 0.22;
            if note != 0 {
                let env = envelope(u, if idx % 3 == 1 { 12. } else { 50. });
                let melody = wave(t * lead)
                    + wave(t * lead * 2.003) * (1. - u) * 0.24
                    + wave(t * lead * 3.) * (idx % 3) as f32 * 0.045;
                signal += melody * env * env * 0.21;
            }
            if drums {
                seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                let noise = ((seed >> 16) as f32 / 32768.) - 1.;
                let high = noise - last_noise;
                last_noise = noise;
                if pulse % 2 == 0 && (idx % 3 == 2 || pulse == 0 || pulse == 4) {
                    let k = (t * 7.).min(1.);
                    signal += wave(48. * t + 3. * (2. - k) * k) * (1. - k) * (1. - k) * 0.29;
                }
                if pulse == 2 || pulse == 6 {
                    signal += noise * envelope(t * 8., 34.) * 0.08;
                }
                if pulse % 2 == 1 || idx == 5 {
                    signal += high * envelope(t * 27., 9.) * 0.036;
                }
            }
            if at >= delay {
                signal += pcm[at - delay] as f32 * (0.19 / 32768.);
            }
            let fade = ((total - at) as f32 / (2 * step) as f32).min(1.);
            pcm[at] = (signal * fade * 32767.) as i16;
        }
    }
}

// Single-threaded browser module. Copy the output before the next render call.
// SAFETY: the buffer never escapes as a mutable reference. There are no callbacks.
#[cfg(target_arch = "wasm32")]
#[no_mangle]
pub extern "C" fn render(track: u32) -> *const i16 {
    static mut PCM: [i16; RATE * 30] = [0; RATE * 30];
    let ptr = core::ptr::addr_of_mut!(PCM).cast::<i16>();
    let n = sample_count(track) as usize;
    if n > RATE * 30 {
        return core::ptr::null();
    }
    unsafe {
        compose(track, core::slice::from_raw_parts_mut(ptr, n));
    }
    ptr
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn library() {
        assert_eq!(catalogue(0, 0, 0, 0, !0), 255);
        assert_eq!(catalogue(0, 0, 1, 2, !0), 17);
        assert_eq!(catalogue(0, 5, 0, 1, 3), 1);
        assert_eq!(catalogue(1, 0, 0, 0, !0), 73);
        assert_eq!(advance(0, 17, 1), 4);
        assert_eq!(advance(4, 17, 0), 0);
        assert_eq!(advance(7, 0, 0), 7);
    }
    #[test]
    fn originals() {
        let mut previous = vec![];
        for i in 0..TRACKS {
            let n = sample_count(i) as usize;
            assert!(n <= RATE * 30);
            let mut track = vec![0; n];
            compose(i, &mut track);
            assert!(track.iter().all(|&v| v.abs_diff(0) < 32767));
            assert!(track.iter().any(|&v| v.abs_diff(0) > 6000));
            assert!(track.last().unwrap().abs_diff(0) < 3);
            let start = track[..2400].to_vec();
            assert!(!previous.contains(&start));
            previous.push(start);
        }
    }
}
