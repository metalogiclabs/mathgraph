// SPDX-License-Identifier: AGPL-3.0-or-later
// Native probe for Nyx's accepted one-frame-per-Parquet-table contract (#615).
use anise::constants::frames::{EARTH_J2000, IAU_EARTH_FRAME};
use anise::prelude::{Frame, Orbit};
use nyx_space::Spacecraft;
use nyx_space::io::ExportCfg;
use nyx_space::md::prelude::Traj;
use nyx_space::time::{Epoch, TimeUnits};
use serde_json::{Value, json};

fn state(epoch: Epoch, frame: Frame) -> Spacecraft {
    Spacecraft::from(Orbit::new(7000.0, 400.0, 100.0, 0.0, 7.6, 0.1, epoch, frame))
}

fn observation(s: &Spacecraft) -> Value {
    json!({"frame": format!("{:?}", s.orbit.frame),
           "position_km": s.orbit.radius_km.as_slice(),
           "velocity_km_s": s.orbit.velocity_km_s.as_slice()})
}

fn main() {
    let claim = std::env::args().nth(1).expect("claim name");
    assert!(["filtered-frame", "mixed-refusal", "homogeneous"].contains(&claim.as_str()), "unknown claim");
    let root = std::path::PathBuf::from(std::env::args().nth(2).expect("Nyx checkout"));
    let fixture: Value = serde_json::from_str(&std::fs::read_to_string(
        root.join(format!(".mathgraph/nyx-cases/{claim}.json"))).expect("missing fixture")).expect("invalid fixture");
    let wanted_frame = if claim == "homogeneous" { "EARTH_J2000" } else { "IAU_EARTH_FRAME" };
    assert_eq!(fixture, json!({"second_frame": wanted_frame, "select_second_only": claim == "filtered-frame"}), "unreviewed fixture");
    let epoch = Epoch::from_gregorian_utc_at_noon(2026, 11, 11);
    let second = match fixture["second_frame"].as_str().unwrap() {
        "EARTH_J2000" => EARTH_J2000,
        "IAU_EARTH_FRAME" => IAU_EARTH_FRAME,
        _ => panic!("unsupported frame"),
    };
    let source = Traj { name: Some("MathGraph frame contract".to_string()),
                       states: vec![state(epoch, EARTH_J2000), state(epoch + 30.seconds(), second)] };
    let path = std::env::temp_dir().join(format!("mathgraph-nyx-{}-{}.parquet", std::process::id(), claim));
    let cfg = if fixture["select_second_only"].as_bool().unwrap() {
        ExportCfg::builder().start_epoch(epoch + 30.seconds()).end_epoch(epoch + 30.seconds()).step(30.seconds()).build()
    } else { ExportCfg::default() };
    let result = source.to_parquet(&path, cfg);
    let (expected, observed) = match claim.as_str() {
        "mixed-refusal" => {
            let refused = match result {
                Err(e) => e.to_string().contains("Cannot export mixed-frame trajectory to Parquet"),
                Ok(_) => false,
            };
            (json!({"explicit_mixed_frame_refusal": true}), json!({"explicit_mixed_frame_refusal": refused}))
        }
        "filtered-frame" => {
            let exported = result.expect("filtered export failed");
            let recovered = Traj::<Spacecraft>::from_parquet(&exported).expect("filtered import failed");
            (json!({"rows": 1, "selected": observation(&source.states[1])}),
             json!({"rows": recovered.states.len(), "selected": observation(&recovered.states[0])}))
        }
        "homogeneous" => {
            let exported = result.expect("homogeneous export failed");
            let recovered = Traj::<Spacecraft>::from_parquet(&exported).expect("homogeneous import failed");
            (json!(source.states.iter().map(observation).collect::<Vec<_>>()),
             json!(recovered.states.iter().map(observation).collect::<Vec<_>>()))
        }
        _ => panic!("unknown claim: {claim}"),
    };
    let _ = std::fs::remove_file(&path);
    let passed = expected == observed;
    println!("{}", json!({"expected": expected, "observed": observed,
        "case": {"name": claim, "source": "Nyx #615 two-state fixture", "scope": "finite exporter/importer observations"}}));
    std::process::exit(if passed { 0 } else { 1 });
}
