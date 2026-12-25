// SPDX-License-Identifier: MIT
//! Offline fare comparison. Build with rustc --edition=2021 -O scripts/compare.rs -o fares
//! Run tests with rustc --edition=2021 --test scripts/compare.rs -o fare_tests && ./fare_tests
#![forbid(unsafe_code)]
use std::{
    collections::BTreeSet,
    env,
    io::{self, Read, Write},
    process,
};

const HELP: &str = "fares --template | --demo | --help
fares [--max-stops N] [--max-road MIN] [--first-row] [--budget INR]
      [--min-checked KG] [--min-cabin KG] [--allow ROUTE]... < quotes.tsv

Offline only. No provider, freshness or availability checks.
Use --template to generate UTF-8 TSV, preserving header and column order.
Replace every example row. Keep seller names, sources and timestamps separately.
Use a unique anonymous ID per quote. Do not include personal information.
Evidence: manual (reviewed traveller entry) or demo (synthetic batch only).
Other evidence stays unranked. Mark stale quotes expired.
ROUTE: AAA-BBB@2030-01-01. Join return or multi-city legs with commas.
One route by default. For alternatives, repeat --allow for EACH approved route.
Party: adults/children/infants. Use one party and one cabin per batch.
Use INR-party cash totals, whole rupees only. Exclude award and mixed payments.
Base includes tax and cannot be 0. Enter only additional fees, bags, seat and ground costs.
Use 0 for included or inapplicable charges. Use ? for unknowns.
Set confirmed=yes only for eligible instant discounts absent from other prices.
Flight and road minutes cover the full itinerary, excluding check-in buffers.
Stops: highest number per leg. Bag limits: lowest per traveller and leg.
Set first_row=yes only when confirmed for every traveller on every flight.
Limits are inclusive. Budget covers seller payable, excluding ground.
Verify fare rules, timing, passenger eligibility and all other constraints first.
Use --demo alone to exercise the built-in example.";
const HEADER:&str="id\tevidence\troute\tparty\tcabin\tunit\tbase\tfees\tbags\tseat\tinstant\tconfirmed\tground\tflight_min\troad_min\tstops\tchecked_kg\tcabin_kg\tfirst_row";
const SAMPLE:&str="direct\tdemo\tAAA-BBB@2030-01-01\t1/0/0\teconomy\tINR-party\t4800\t0\t600\t0\t0\tno\t200\t90\t40\t0\t15\t7\tyes
agency\tdemo\tAAA-BBB@2030-01-01\t1/0/0\teconomy\tINR-party\t4650\t300\t600\t0\t250\tyes\t500\t110\t15\t0\t15\t7\t?";
fn template() -> String {
    format!("{HEADER}\n{SAMPLE}\n")
}
type Result<T> = std::result::Result<T, &'static str>;

fn number(value: &str) -> Result<u64> {
    if !value.bytes().all(|b| b.is_ascii_digit()) {
        return Err("expected unsigned integer");
    }
    value.parse().map_err(|_| "missing or oversized integer")
}
fn maybe(s: &str) -> Result<Option<u64>> {
    if s == "?" {
        Ok(None)
    } else {
        number(s).map(Some)
    }
}
// Keep kilograms in tenths for exact comparisons.
fn kg(s: &str) -> Result<u64> {
    let (whole, tenths) = s.split_once('.').unwrap_or((s, "0"));
    if tenths.len() != 1 {
        return Err("expected kilograms with at most one decimal place");
    }
    let frac = number(tenths)?;
    number(whole)?
        .checked_mul(10)
        .and_then(|v| v.checked_add(frac))
        .ok_or("oversized weight")
}
fn valid_date(s: &str) -> bool {
    if s.len() != 10 || !s.is_ascii() || &s[4..5] != "-" || &s[7..8] != "-" {
        return false;
    }
    let (Ok(y), Ok(m), Ok(d)) = (number(&s[..4]), number(&s[5..7]), number(&s[8..])) else {
        return false;
    };
    let days = match m {
        2 if y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        1 | 3 | 5 | 7 | 8 | 10 | 12 => 31,
        _ => 0,
    };
    y > 0 && d > 0 && d <= days
}
fn valid_route(s: &str) -> bool {
    let code = |x: &str| x.len() == 3 && x.bytes().all(|b| b.is_ascii_uppercase());
    let mut previous = "";
    for leg in s.split(',') {
        let Some((path, date)) = leg.split_once('@') else {
            return false;
        };
        let Some((a, b)) = path.split_once('-') else {
            return false;
        };
        if !code(a) || !code(b) || a == b || !valid_date(date) || date < previous {
            return false;
        }
        previous = date;
    }
    true
}
fn valid_party(s: &str) -> bool {
    let p: Vec<_> = s.split('/').collect();
    p.len() == 3 && p.iter().all(|x| number(x).is_ok()) && number(p[0]).unwrap_or(0) > 0
}
fn token(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 64
        && s.as_bytes()[0].is_ascii_alphanumeric()
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'-'))
}

#[derive(Default)]
struct Limits {
    stops: Option<u64>,
    road: Option<u64>,
    first: bool,
    budget: Option<u64>,
    checked: Option<u64>,
    cabin: Option<u64>,
    routes: BTreeSet<String>,
}
fn options(args: Vec<String>) -> Result<Limits> {
    let mut args = args.into_iter();
    let mut limits = Limits::default();
    let mut seen = BTreeSet::new();
    while let Some(flag) = args.next() {
        if flag != "--allow" && !seen.insert(flag.clone()) {
            return Err("duplicate option");
        }
        if flag == "--first-row" {
            limits.first = true;
            continue;
        }
        let value = args.next().ok_or("missing option value")?;
        match flag.as_str() {
            "--max-stops" => limits.stops = Some(number(&value)?),
            "--max-road" => limits.road = Some(number(&value)?),
            "--budget" => limits.budget = Some(number(&value)?),
            "--min-checked" => limits.checked = Some(kg(&value)?),
            "--min-cabin" => limits.cabin = Some(kg(&value)?),
            "--allow" if valid_route(&value) => {
                limits.routes.insert(value);
            }
            _ => return Err("unknown option or invalid route"),
        }
    }
    Ok(limits)
}

#[derive(Debug)]
struct Fare<'a> {
    id: &'a str,
    payable: u64,
    door: Option<u64>,
    flight: Option<u64>,
    journey: Option<u64>,
}
fn evaluate<'a>(f: &[&'a str], l: &Limits, mixed: bool) -> Result<Fare<'a>> {
    match f[1] {
        "demo" if mixed => return Err("example excluded from real batch"),
        "manual" | "demo" => {}
        _ => return Err("ineligible evidence"),
    }
    if !l.routes.is_empty() && !l.routes.contains(f[2]) {
        return Err("route outside approved list");
    }
    if f[5] != "INR-party" {
        return Err("expected INR-party cash amount");
    }
    if number(f[6]) == Ok(0) {
        return Err("base fare cannot be 0, use ? if unknown");
    }
    let mut payable = 0u64;
    for field in &f[6..10] {
        payable = payable
            .checked_add(number(field).map_err(|_| "missing or invalid required price")?)
            .ok_or("price overflow")?;
    }
    let instant = maybe(f[10])?;
    match f[11] {
        "yes" => {
            payable = payable
                .checked_sub(instant.ok_or("unknown confirmed discount")?)
                .ok_or("discount exceeds total")?
        }
        "no" | "?" => {}
        _ => return Err("invalid discount status"),
    }
    if payable == 0 {
        return Err("payable cannot be 0, check the discount");
    }
    if let Some(limit) = l.budget {
        if payable > limit {
            return Err("over budget");
        }
    }
    let ground = maybe(f[12])?;
    let flight = maybe(f[13])?;
    let road = maybe(f[14])?;
    let stops = maybe(f[15])?;
    if flight == Some(0) {
        return Err("invalid flight duration");
    }
    if let Some(max) = l.road {
        if road.ok_or("unknown road time")? > max {
            return Err("road time exceeds limit");
        }
    }
    if let Some(max) = l.stops {
        if stops.ok_or("unknown stops")? > max {
            return Err("too many stops");
        }
    }
    for (value, min, reason) in [
        (f[16], l.checked, "checked baggage insufficient or unknown"),
        (f[17], l.cabin, "cabin baggage insufficient or unknown"),
    ] {
        let actual = if value == "?" { None } else { Some(kg(value)?) };
        if actual.unwrap_or(0) < min.unwrap_or(0) {
            return Err(reason);
        }
    }
    if !matches!(f[18], "yes" | "no" | "?") {
        return Err("invalid first-row status");
    }
    if l.first && f[18] != "yes" {
        return Err("first row unavailable or unconfirmed");
    }
    let door = ground
        .map(|g| payable.checked_add(g).ok_or("ground total overflow"))
        .transpose()?;
    let journey = match (flight, road) {
        (Some(a), Some(b)) => Some(a.checked_add(b).ok_or("duration overflow")?),
        _ => None,
    };
    Ok(Fare {
        id: f[0],
        payable,
        flight,
        door,
        journey,
    })
}

fn display(n: Option<u64>) -> String {
    n.map_or_else(|| "?".to_owned(), |v| v.to_string())
}
fn best(rows: &[Fare], metric: fn(&Fare) -> Option<u64>) -> String {
    let mut winners = Vec::new();
    let mut low = None;
    for row in rows {
        if let Some(x) = metric(row) {
            if low.is_none() || Some(x) < low {
                low = Some(x);
                winners.clear()
            }
            if low == Some(x) {
                winners.push(row.id)
            }
        }
    }
    if winners.is_empty() {
        "?".to_owned()
    } else {
        winners.join(",")
    }
}
fn compare(input: &str, l: &Limits) -> Result<String> {
    let mut lines = input.lines();
    if lines.next() != Some(HEADER) {
        return Err("expected exact TSV header from --template");
    }
    let mut ids = BTreeSet::new();
    let mut rows = Vec::new();
    let mut scope = None;
    let mut route = None;
    let mut has_non_demo = false;
    for line in lines {
        if line.len() > 4096 || rows.len() >= 10000 {
            return Err("batch or row too large");
        }
        let f: Vec<_> = line.split('\t').collect();
        if f.len() != 19 {
            return Err("expected 19 tab-separated fields per quote");
        }
        if !token(f[0]) || !ids.insert(f[0]) {
            return Err("invalid or duplicate quote ID");
        }
        if !valid_route(f[2]) || !valid_party(f[3]) || !token(f[4]) {
            return Err("invalid route, party or cabin");
        }
        has_non_demo |= f[1] != "demo";
        rows.push(f);
    }
    if rows.is_empty() {
        return Err("no quotes");
    }
    let mut accepted = Vec::new();
    let mut output = if has_non_demo {
        "# Offline entries. No live verification.\n"
    } else {
        "# Synthetic examples only.\n"
    }
    .to_string();
    for f in rows {
        match evaluate(&f, l, has_non_demo) {
            Ok(row) => {
                if scope.get_or_insert((f[3], f[4])) != &(f[3], f[4]) {
                    return Err("compare one party and cabin per batch");
                }
                if l.routes.is_empty() && *route.get_or_insert(f[2]) != f[2] {
                    return Err("different routes require explicit --allow for each");
                }
                accepted.push(row)
            }
            Err(reason) => output.push_str(&format!("# excluded {}: {}\n", f[0], reason)),
        }
    }
    accepted.sort_unstable_by_key(|row| (row.payable, row.id));
    output.push_str("id\tpayable_INR\tdoor_INR\tflight_min\tjourney_min\n");
    for row in &accepted {
        output.push_str(&format!(
            "{}\t{}\t{}\t{}\t{}\n",
            row.id,
            row.payable,
            display(row.door),
            display(row.flight),
            display(row.journey)
        ));
    }
    output.push_str(&format!(
        "# eligible={} among known values: payable={} door={} flight={} journey={}\n",
        accepted.len(),
        best(&accepted, |r| Some(r.payable)),
        best(&accepted, |r| r.door),
        best(&accepted, |r| r.flight),
        best(&accepted, |r| r.journey)
    ));
    Ok(output)
}
fn run() -> Result<String> {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.len() == 1 {
        match args[0].as_str() {
            "--help" | "-h" => return Ok(format!("{HELP}\n")),
            "--template" => return Ok(template()),
            "--demo" => return compare(&template(), &Limits::default()),
            _ => (),
        }
    }
    let limits = options(args)?;
    let mut input = String::new();
    const MAX: u64 = 4 * 1024 * 1024;
    let n = io::stdin()
        .take(MAX + 1)
        .read_to_string(&mut input)
        .map_err(|_| "expected UTF-8 TSV")?;
    if n as u64 > MAX {
        return Err("input exceeds 4 MiB");
    }
    compare(&input, &limits)
}
// A closed pipe, as with head, is a normal end. Other write errors are reported.
fn emit(out: &mut impl Write, text: &str) -> io::Result<()> {
    match out.write_all(text.as_bytes()).and_then(|_| out.flush()) {
        Err(e) if e.kind() == io::ErrorKind::BrokenPipe => Ok(()),
        done => done,
    }
}
fn main() {
    match run() {
        Ok(output) => {
            if let Err(err) = emit(&mut io::stdout().lock(), &output) {
                eprintln!("fares: cannot write output: {err}");
                process::exit(1)
            }
        }
        Err(err) => {
            eprintln!("fares: {err}. See --help.");
            process::exit(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn calc(text: &str, args: &str) -> Result<String> {
        compare(
            text,
            &options(args.split_whitespace().map(String::from).collect())?,
        )
    }
    #[test]
    fn independent_metrics() {
        let s = calc(&template(), "").unwrap();
        assert!(s.contains("agency\t5300\t5800\t110\t125"));
        assert!(s.contains("direct\t5400\t5600\t90\t130"));
        assert!(s.contains("payable=agency door=direct flight=direct journey=agency"));
    }
    #[test]
    fn unknown_is_not_zero() {
        let s = calc(
            &template()
                .replace("4800", "?")
                .replace("500\t110", "?\t110"),
            "",
        )
        .unwrap();
        assert!(s.contains("eligible=1"));
        assert!(s.contains("door=?"));
    }
    #[test]
    fn zero_base_is_not_a_price() {
        for zero in ["0", "00"] {
            let s = calc(&template().replace("4800", zero), "").unwrap();
            assert!(s.contains("# excluded direct: base fare cannot be 0"));
            assert!(s.contains("eligible=1 among known values: payable=agency"));
        }
    }
    #[test]
    fn discount() {
        let s = calc(&template().replace("250\tyes", "250\tno"), "").unwrap();
        assert!(s.contains("agency\t5550"));
        assert!(calc(&template().replace("250\tyes", "5551\tyes"), "")
            .unwrap()
            .contains("discount exceeds"));
    }
    #[test]
    fn discount_cannot_reach_zero() {
        let s = calc(&template().replace("250\tyes", "5550\tyes"), "").unwrap();
        assert!(s.contains("# excluded agency: payable cannot be 0"));
        assert!(s.contains("eligible=1 among known values: payable=direct"));
        let s = calc(&template().replace("250\tyes", "5549\tyes"), "").unwrap();
        assert!(s.contains("agency\t1\t"));
    }
    #[test]
    fn constraints() {
        let s = calc(
            &template(),
            "--max-stops 0 --max-road 40 --budget 5400 --min-checked 15 --min-cabin 7 --first-row",
        )
        .unwrap();
        assert!(s.contains("eligible=1"));
        assert!(s.contains("payable=direct"));
        for arg in [
            "--max-road 14",
            "--min-checked 15.1",
            "--min-cabin 7.1",
            "--budget 5299",
        ] {
            assert!(calc(&template(), arg).unwrap().contains("eligible=0"));
        }
    }
    #[test]
    fn mixed_sources() {
        for kind in ["verified", "expired", "observed"] {
            let s = calc(&template().replacen("demo", kind, 1), "").unwrap();
            assert!(s.contains("eligible=0"));
        }
        assert!(calc(&template().replacen("demo", "manual", 1), "")
            .unwrap()
            .contains("payable=direct"));
    }
    #[test]
    fn scope() {
        let s = template().replacen("AAA", "CCC", 1);
        assert!(calc(&s, "").is_err());
        assert!(calc(&s, "--allow AAA-BBB@2030-01-01")
            .unwrap()
            .contains("eligible=1"));
        assert!(
            calc(&s, "--allow AAA-BBB@2030-01-01 --allow CCC-BBB@2030-01-01")
                .unwrap()
                .contains("eligible=2")
        );
        for x in [
            ("economy", "business"),
            ("1/0/0", "1/1/0"),
            ("agency", "direct"),
        ] {
            assert!(calc(&template().replacen(x.0, x.1, 1), "").is_err());
        }
    }
    #[test]
    fn invalid_numbers() {
        for amount in ["-1", "0.01", "NaN", "18446744073709551615"] {
            assert!(calc(&template().replace("4800", amount), "")
                .unwrap()
                .contains("eligible=1"));
        }
        assert!(calc(&template(), "--max-stops 0 --max-stops 1").is_err());
    }
    #[test]
    fn dates() {
        assert!(valid_route("AAA-BBB@2000-02-29,BBB-AAA@2000-03-01"));
        for route in [
            "AAA-BBB@2100-02-29",
            "AAA-BBB@2030-01-01,BBB-AAA@2029-12-30",
            "AAA-AAA@2030-01-01",
            "AAA-BBB@2030-04-31",
        ] {
            assert!(!valid_route(route));
        }
    }
    #[test]
    fn output_errors_do_not_panic() {
        struct Sink(io::ErrorKind);
        impl Write for Sink {
            fn write(&mut self, _: &[u8]) -> io::Result<usize> {
                Err(self.0.into())
            }
            fn flush(&mut self) -> io::Result<()> {
                Ok(())
            }
        }
        assert!(emit(&mut Sink(io::ErrorKind::BrokenPipe), "x").is_ok());
        assert!(emit(&mut Sink(io::ErrorKind::Other), "x").is_err());
        let mut kept = Vec::new();
        emit(&mut kept, "x").unwrap();
        assert_eq!(kept, b"x");
    }
    #[test]
    fn ties() {
        let s = calc(&template().replace("4800", "4700"), "").unwrap();
        assert!(s.contains("payable=agency,direct"));
    }
}
