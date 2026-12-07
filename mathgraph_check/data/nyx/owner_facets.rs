//! Finite diagnostic facets; these do not discharge mission-owner obligations.
use anise::{constants::frames::EARTH_J2000, prelude::{Orbit, Almanac}};
use nyx_space::{Spacecraft, io::ExportCfg, md::prelude::Traj,
    time::{Epoch, TimeUnits, Duration}, dynamics::{SpacecraftDynamics, orbital::OrbitalDynamics},
    propagators::{Propagator, IntegratorOptions}};
use std::{path::PathBuf, sync::Arc, fs::File};
use arrow::array::Float64Array;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
fn path(tag: &str) -> PathBuf { std::env::temp_dir().join(format!("mg-owner-{}-{tag}.parquet",std::process::id())) }
fn craft(t: Epoch) -> Spacecraft { Spacecraft::from(Orbit::new(7000.,400.,100.,1.25,-2.5,0.125,t,EARTH_J2000)) }
fn trajectory(t: Epoch) -> Traj<Spacecraft> { Traj {name:None,states:vec![craft(t),craft(t+30.seconds())]} }
fn epoch() -> Epoch { Epoch::from_gregorian_utc_at_noon(2026,12,8) }

#[test]
fn epoch_residuals_for_eight_fractions() {
    let mut max_ns=0_i128;
    for ns in [0,1,789,999,1000,1001,123456789,999999999] {
        let input=trajectory(epoch()+Duration::from_total_nanoseconds(ns));
        let p=input.to_parquet(path("precision"),ExportCfg::default()).unwrap();
        let out=Traj::<Spacecraft>::from_parquet(&p).unwrap();
        assert_eq!(out.states.len(),input.states.len());
        for (row,(a,b)) in input.states.iter().zip(&out.states).enumerate() {
            let expected=a.orbit.epoch.to_tai_duration().total_nanoseconds();
            let observed=b.orbit.epoch.to_tai_duration().total_nanoseconds();
            println!("PRECISION_SAMPLE\tutc-{ns}-{row}\t{expected}\t{observed}\tns");
            max_ns=max_ns.max((observed-expected).abs());
        }
        std::fs::remove_file(p).unwrap();
    }
    println!("MEASURED max_abs_epoch_error_ns={max_ns}; owner budget not supplied");
    assert_eq!(max_ns,0,"finite exact-serialization diagnostic, not a mission tolerance");
}
#[test]
fn dry_and_propellant_mass_roundtrip() {
    let mut input=trajectory(epoch());
    for (i,s) in input.states.iter_mut().enumerate() { s.mass.dry_mass_kg=321.25+i as f64; s.mass.prop_mass_kg=45.125-i as f64; }
    let p=input.to_parquet(path("mass"),ExportCfg::default()).unwrap();
    let out=Traj::<Spacecraft>::from_parquet(&p).unwrap();
    assert_eq!(out.states.len(),input.states.len());
    for (a,b) in input.states.iter().zip(&out.states) {
        println!("MEASURED dry_kg={} -> {}; propellant_kg={} -> {}",a.mass.dry_mass_kg,b.mass.dry_mass_kg,a.mass.prop_mass_kg,b.mass.prop_mass_kg);
        assert_eq!(a.mass.dry_mass_kg,b.mass.dry_mass_kg);assert_eq!(a.mass.prop_mass_kg,b.mass.prop_mass_kg);
    }
    std::fs::remove_file(p).unwrap();
}
#[test]
fn nonfinite_cartesian_values_preserved_or_refused() {
    for (n,v) in [f64::NAN,f64::INFINITY,f64::NEG_INFINITY].into_iter().enumerate() {
        for velocity in [false,true] {
            let mut input=trajectory(epoch());
            if velocity { input.states[0].orbit.velocity_km_s.y=v; } else { input.states[0].orbit.radius_km.x=v; }
            match input.to_parquet(path(&format!("nonfinite-{n}-{velocity}")),ExportCfg::default()) {
                Err(e)=>println!("MEASURED input={v:?} velocity={velocity} refused={e}"),
                Ok(p)=>{
                    let out=Traj::<Spacecraft>::from_parquet(&p);
                    match out {
                        Err(e)=>println!("MEASURED input={v:?} velocity={velocity} import_refused={e}"),
                        Ok(out)=>{
                            assert_eq!(out.states.len(),input.states.len());
                            let got=if velocity {out.states[0].orbit.velocity_km_s.y} else {out.states[0].orbit.radius_km.x};
                            println!("MEASURED input={v:?} velocity={velocity} accepted={got:?}");
                            assert!(if v.is_nan(){got.is_nan()}else{got==v},"accepted nonfinite value must not silently become finite or change sign");
                        }
                    }
                    std::fs::remove_file(p).unwrap();
                }
            }
        }
    }
}
#[test]
fn time_frame_and_cartesian_transport() {
    // Explicit fixture: UTC epoch, EARTH_J2000, km and km/s. No mission binding inferred.
    let input=trajectory(Epoch::from_gregorian_str("2026-12-08T00:00:00.123456789 TAI").unwrap());
    let p=input.to_parquet(path("binding"),ExportCfg::default()).unwrap();
    // Inspect independent wire values/labels as well as the reader round trip:
    // matching writer/reader mistakes must not hide mislabeled units.
    let batch=ParquetRecordBatchReaderBuilder::try_new(File::open(&p).unwrap()).unwrap()
        .build().unwrap().next().unwrap().unwrap();
    for (name,unit,value) in [("X (km)","km",7000.),("Y (km)","km",400.),
                             ("VX (km/s)","km/s",1.25),("VY (km/s)","km/s",-2.5)] {
        let schema=batch.schema();let field=schema.field_with_name(name).unwrap();
        assert_eq!(field.metadata().get("unit").map(String::as_str),Some(unit));
        let column=batch.column_by_name(name).unwrap().as_any().downcast_ref::<Float64Array>().unwrap();
        assert_eq!(column.value(0),value,"wire quantity/label mismatch for {name}");
    }
    let out=Traj::<Spacecraft>::from_parquet(&p).unwrap();
    assert_eq!(out.states.len(),input.states.len());
    for (a,b) in input.states.iter().zip(&out.states) {
        assert_eq!(a.orbit.epoch,b.orbit.epoch);assert_eq!(a.orbit.frame,b.orbit.frame);
        assert_eq!(a.orbit.radius_km,b.orbit.radius_km);assert_eq!(a.orbit.velocity_km_s,b.orbit.velocity_km_s);
    }
    println!("MEASURED TAI instant -> UTC serialization -> same instant, EARTH_J2000, km, km/s; no monitor or sensor binding supplied");
    std::fs::remove_file(p).unwrap();
}
#[test]
fn circular_two_body_quarter_period() {
    let mu=398600.4418_f64;let radius=7000_f64;let speed=(mu/radius).sqrt();
    let frame=EARTH_J2000.with_mu_km3_s2(mu);
    let initial=Spacecraft::from(Orbit::new(radius,0.,0.,0.,speed,0.,epoch(),frame));
    let quarter=std::f64::consts::FRAC_PI_2*(radius.powi(3)/mu).sqrt();
    let setup=Propagator::rk89(SpacecraftDynamics::new(OrbitalDynamics::two_body()),IntegratorOptions::with_tolerance(1e-12));
    let mut prop=setup.with(initial,Arc::new(Almanac::default()));
    prop.for_duration(quarter.seconds()).unwrap();
    let state=prop.state.orbit;
    let position_error=(state.radius_km.x.powi(2)+(state.radius_km.y-radius).powi(2)+state.radius_km.z.powi(2)).sqrt();
    let velocity_error=((state.velocity_km_s.x+speed).powi(2)+state.velocity_km_s.y.powi(2)+state.velocity_km_s.z.powi(2)).sqrt();
    println!("MEASURED analytic_circular_quarter_period position_error_km={position_error:e} velocity_error_km_s={velocity_error:e}; diagnostic thresholds 1e-3 km, 1e-6 km/s, not mission budgets");
    assert!(position_error<1e-3);assert!(velocity_error<1e-6);
}
