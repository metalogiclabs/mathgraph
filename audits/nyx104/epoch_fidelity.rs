//! Finite regressions for the proposed nanosecond-preserving Parquet contract.
use anise::constants::frames::EARTH_J2000;
use anise::prelude::Orbit;
use arrow::array::{Array, StringArray};
use arrow::record_batch::RecordBatch;
use nyx_space::{
    Spacecraft,
    io::ExportCfg,
    md::prelude::Traj,
    time::{Duration, Epoch, TimeUnits},
};
use parquet::arrow::{ArrowWriter, arrow_reader::ParquetRecordBatchReaderBuilder};
use std::{fs::File, path::PathBuf, sync::Arc};

const FRACTIONS: [i128; 8] = [0, 1, 789, 999, 1000, 1001, 123456789, 999999999];

fn source(epoch: Epoch) -> Traj<Spacecraft> {
    let craft = |t| {
        Spacecraft::from(Orbit::new(
            7000.0,
            400.0,
            100.0,
            1.25,
            -2.5,
            0.125,
            t,
            EARTH_J2000,
        ))
    };
    Traj {
        name: None,
        states: vec![craft(epoch), craft(epoch + 30.seconds())],
    }
}

fn path(tag: &str) -> PathBuf {
    std::env::temp_dir().join(format!("nyx-epoch-{}-{tag}.parquet", std::process::id()))
}

fn batch(path: &PathBuf) -> RecordBatch {
    ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap())
        .unwrap()
        .build()
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
}

fn assert_epochs(batch: &RecordBatch, expected: &[Epoch]) {
    let strings = batch
        .column_by_name("Epoch (UTC)")
        .unwrap()
        .as_any()
        .downcast_ref::<StringArray>()
        .unwrap();
    assert_eq!(strings.len(), expected.len());
    for (i, epoch) in expected.iter().enumerate() {
        assert_eq!(
            Epoch::from_gregorian_str(strings.value(i)).unwrap(),
            *epoch,
            "{}",
            strings.value(i)
        );
    }
}

#[test]
fn ordinary_export_preserves_nanosecond_epochs_and_coordinates() {
    for base in [
        Epoch::from_gregorian_utc_at_noon(2026, 12, 7),
        Epoch::from_gregorian_utc_at_noon(1960, 1, 1),
        Epoch::from_gregorian_str("2026-12-31T23:59:59 UTC").unwrap(),
        Epoch::from_gregorian_str("2026-12-07T12:00:00 TAI").unwrap(),
    ] {
        for ns in FRACTIONS {
            let input = source(base + Duration::from_total_nanoseconds(ns));
            let file = input
                .to_parquet(path("ordinary"), ExportCfg::default())
                .unwrap();
            assert_epochs(
                &batch(&file),
                &input
                    .states
                    .iter()
                    .map(|s| s.orbit.epoch)
                    .collect::<Vec<_>>(),
            );
            let output = Traj::<Spacecraft>::from_parquet(&file).unwrap();
            assert_eq!(output.states.len(), input.states.len());
            for (a, b) in input.states.iter().zip(&output.states) {
                assert_eq!(a.orbit.epoch, b.orbit.epoch);
                assert_eq!(a.orbit.frame, b.orbit.frame);
                assert_eq!(a.orbit.radius_km, b.orbit.radius_km);
                assert_eq!(a.orbit.velocity_km_s, b.orbit.velocity_km_s);
            }
            std::fs::remove_file(file).unwrap();
        }
    }
}

#[test]
fn ric_difference_export_preserves_nanosecond_epochs() {
    for ns in FRACTIONS {
        let input = source(
            Epoch::from_gregorian_utc_at_noon(2026, 12, 7) + Duration::from_total_nanoseconds(ns),
        );
        let cfg = ExportCfg::builder().step(30.seconds()).build();
        let file = input.ric_diff_to_parquet(&input, path("ric"), cfg).unwrap();
        assert_epochs(
            &batch(&file),
            &input
                .states
                .iter()
                .map(|s| s.orbit.epoch)
                .collect::<Vec<_>>(),
        );
        std::fs::remove_file(file).unwrap();
    }
}

#[test]
fn legacy_six_digit_parquet_remains_readable() {
    let input = source(Epoch::from_gregorian_str("2026-12-07T12:00:00.123456 UTC").unwrap());
    let file = input
        .to_parquet(path("legacy-source"), ExportCfg::default())
        .unwrap();
    let original = batch(&file);
    let strings = original
        .column_by_name("Epoch (UTC)")
        .unwrap()
        .as_any()
        .downcast_ref::<StringArray>()
        .unwrap();
    let legacy = Arc::new(StringArray::from_iter_values(
        (0..strings.len()).map(|i| &strings.value(i)[..26]),
    ));
    let mut columns = original.columns().to_vec();
    columns[original.schema().index_of("Epoch (UTC)").unwrap()] = legacy;
    let rewritten = RecordBatch::try_new(original.schema(), columns).unwrap();
    let legacy_file = path("legacy");
    let mut writer = ArrowWriter::try_new(
        File::create(&legacy_file).unwrap(),
        rewritten.schema(),
        None,
    )
    .unwrap();
    writer.write(&rewritten).unwrap();
    writer.close().unwrap();
    let output = Traj::<Spacecraft>::from_parquet(&legacy_file).unwrap();
    for (a, b) in input.states.iter().zip(&output.states) {
        assert_eq!(a.orbit.epoch, b.orbit.epoch);
        assert_eq!(a.orbit.frame, b.orbit.frame);
        assert_eq!(a.orbit.radius_km, b.orbit.radius_km);
        assert_eq!(a.orbit.velocity_km_s, b.orbit.velocity_km_s);
    }
    std::fs::remove_file(file).unwrap();
    std::fs::remove_file(legacy_file).unwrap();
}
