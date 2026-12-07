//! Finite probes for author-proposed export promises; independently scoped from frame regressions.

#[path = "../nyx-core/tests/parquet_frame_fidelity.rs"]
mod original;

use anise::analysis::prelude::OrbitalElement;
use anise::constants::frames::EARTH_J2000;
use anise::prelude::Orbit;
use nyx_space::io::ExportCfg;
use nyx_space::md::prelude::{StateParameter, Traj};
use nyx_space::time::{Epoch, TimeUnits};
use nyx_space::Spacecraft;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use parquet::file::reader::{FileReader, SerializedFileReader};
use std::collections::HashMap;
use std::fs::File;
use std::path::PathBuf;

fn trajectory() -> Traj<Spacecraft> {
    let start = Epoch::from_gregorian_utc_at_noon(2026, 11, 11);
    Traj {
        name: Some("configuration-contract".to_owned()),
        states: [0_i64, 13, 47].into_iter().map(|offset| {
            Spacecraft::from(Orbit::new(7000.0 + offset as f64, 400.0, 100.0,
                                      1.25, 7.6, 0.1, start + offset.seconds(), EARTH_J2000))
        }).collect(),
    }
}

fn destination(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!("mathgraph-config-{}-{name}.parquet", std::process::id()))
}

#[test]
fn selected_fields_are_honored() {
    let fields = vec![StateParameter::Element(OrbitalElement::X),
                      StateParameter::Element(OrbitalElement::VX)];
    let expected = vec!["Epoch (UTC)".to_owned(), format!("{}", fields[0]), format!("{}", fields[1])];
    let path = trajectory().to_parquet(destination("fields"), ExportCfg {
        fields: Some(fields), ..Default::default()
    }).expect("valid selected-field export");
    let builder = ParquetRecordBatchReaderBuilder::try_new(File::open(&path).unwrap()).unwrap();
    let actual: Vec<_> = builder.schema().fields().iter().map(|f| f.name().clone()).collect();
    let _ = std::fs::remove_file(&path);
    assert_eq!(actual, expected, "explicit field selection must govern the exported columns");
}

#[test]
fn user_metadata_is_retained() {
    let path = trajectory().to_parquet(destination("metadata"), ExportCfg {
        metadata: Some(HashMap::from([("mathgraph-user-key".to_owned(), "value-314159".to_owned())])),
        ..Default::default()
    }).expect("valid metadata export");
    let reader = SerializedFileReader::new(File::open(&path).unwrap()).unwrap();
    let entries = reader.metadata().file_metadata().key_value_metadata().unwrap();
    let kept = entries.iter().any(|kv| kv.key == "mathgraph-user-key"
                                 && kv.value.as_deref() == Some("value-314159"));
    let _ = std::fs::remove_file(&path);
    assert!(kept, "caller metadata must survive export");
}

#[test]
fn enabled_timestamp_changes_filename() {
    let requested = destination("timestamp");
    let actual = trajectory().to_parquet(&requested, ExportCfg {
        timestamp: true, ..Default::default()
    }).expect("valid timestamped export");
    assert!(actual.is_file(), "returned path must name the written file");
    assert_ne!(actual, requested, "enabling timestamps must change a supported filename");
    assert_eq!(actual.extension(), requested.extension());
    assert!(actual.file_stem().unwrap().to_str().unwrap()
            .starts_with(&format!("{}-", requested.file_stem().unwrap().to_str().unwrap())));
    let _ = std::fs::remove_file(&actual);
}

#[test]
fn range_without_step_preserves_stored_epochs() {
    let source = trajectory();
    let path = source.to_parquet(destination("sampling"), ExportCfg {
        start_epoch: Some(source.states.first().unwrap().orbit.epoch),
        end_epoch: Some(source.states.last().unwrap().orbit.epoch),
        ..Default::default()
    }).expect("valid full-range export");
    let reader = SerializedFileReader::new(File::open(&path).unwrap()).unwrap();
    let count = reader.metadata().file_metadata().num_rows();
    let expected: Vec<_> = source.states.iter().map(|s| format!("{}", s.orbit.epoch)).collect();
    assert_eq!(count, source.states.len() as i64,
               "omitted step should preserve every stored epoch; expected {expected:?}");
    let recovered = Traj::<Spacecraft>::from_parquet(&path)
        .expect("the sampled trajectory should remain readable");
    let _ = std::fs::remove_file(&path);
    let actual: Vec<_> = recovered.states.iter().map(|s| s.orbit.epoch).collect();
    assert_eq!(actual, source.states.iter().map(|s| s.orbit.epoch).collect::<Vec<_>>());
}
