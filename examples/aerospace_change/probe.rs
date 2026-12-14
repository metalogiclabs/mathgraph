// SPDX-License-Identifier: MPL-2.0
// Native observations only. The separate scalar oracle judges the matrices.
use anise::{almanac::Almanac, analysis::{prelude::VectorExpr, specs::OrthogonalFrame}};
use hifitime::Epoch;
use serde_json::{Value, json};

fn unit(values: &Value) -> VectorExpr {
    VectorExpr::Unit(Box::new(VectorExpr::Fixed {
        x: values[0].as_f64().unwrap(),
        y: values[1].as_f64().unwrap(),
        z: values[2].as_f64().unwrap(),
    }))
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let contract: Value = serde_json::from_slice(&std::fs::read(&args[1]).unwrap()).unwrap();
    let variant = &args[2];
    let epoch = Epoch::from_gregorian_utc_at_noon(2026, 12, 7);
    let almanac = Almanac::default();
    let rows: Vec<Value> = contract["fixtures"].as_array().unwrap().iter().map(|case| {
        let a = unit(&case["primary"]);
        let b = unit(&case["secondary"]);
        let frame = match variant.as_str() {
            "XZ" => OrthogonalFrame::XZ { x: a, z: b },
            "XY" => OrthogonalFrame::XY { x: a, y: b },
            "YZ" => OrthogonalFrame::YZ { y: a, z: b },
            _ => panic!("unsupported variant"),
        };
        match frame.evaluate(epoch, &almanac) {
            Ok(dcm) => {
                let matrix: Vec<Vec<f64>> = (0..3).map(|r|
                    (0..3).map(|c| dcm.rot_mat[(r,c)]).collect()).collect();
                json!({"id": case["id"], "matrix": matrix})
            },
            Err(error) => json!({"id": case["id"], "error": error.to_string()}),
        }
    }).collect();
    println!("{}", json!({"variant": variant, "matrices": rows}));
}
