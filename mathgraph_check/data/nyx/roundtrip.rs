// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional finite Nyx serialization cases, not physical mission validation.
use anise::constants::frames::{EARTH_J2000, IAU_EARTH_FRAME};
use anise::prelude::{Frame, Orbit};
use nyx_space::{Spacecraft, io::ExportCfg, md::prelude::Traj, time::{Epoch, TimeUnits}};

fn craft(epoch: Epoch, frame: Frame, n: usize, large: bool) -> Spacecraft {
    let k = n as f64 + 1.0;
    let (x,y,z,vx,vy,vz) = if large {
        (1e12*k, -1e10*k, 1e-12*k, -1e-9*k, 1e-6*k, 1e3*k)
    } else { (7000.0+k, -400.0*k, 100.0/k, 1.25*k, -2.5*k, 0.125*k) };
    Spacecraft::from(Orbit::new(x,y,z,vx,vy,vz,epoch,frame))
}

fn source(frame: Frame, count: usize, epoch: Epoch, large: bool) -> Traj<Spacecraft> {
    Traj { name: Some("104-prompt finite serialization audit".to_owned()),
        states: (0..count).map(|n| craft(epoch + (30.0*n as f64).seconds(), frame, n, large)).collect() }
}

fn compare(tag: &str, input: &Traj<Spacecraft>, cfg: ExportCfg, selected: &[usize]) {
    let path = std::env::temp_dir().join(format!("nyx-104-{}-{tag}.parquet",std::process::id()));
    let exported = input.to_parquet(&path,cfg).expect("finite export must succeed");
    let actual = Traj::<Spacecraft>::from_parquet(&exported).expect("finite import must succeed");
    let _ = std::fs::remove_file(&exported);
    assert_eq!(actual.states.len(),selected.len(),"row count");
    for (after,index) in actual.states.iter().zip(selected) {
        let before=&input.states[*index];
        assert_eq!(before.orbit.frame,after.orbit.frame,"frame");
        assert_eq!(before.orbit.epoch,after.orbit.epoch,"epoch");
        assert_eq!(before.orbit.radius_km,after.orbit.radius_km,"position");
        assert_eq!(before.orbit.velocity_km_s,after.orbit.velocity_km_s,"velocity");
    }
}

fn epoch() -> Epoch { Epoch::from_gregorian_utc_at_noon(2026,12,7) }

#[test] fn all_axes_nonzero_two_rows() {
    compare("axes",&source(EARTH_J2000,2,epoch(),false),ExportCfg::default(),&[0,1]);
}
#[test] fn fractional_utc_epoch() {
    compare("fractional",&source(EARTH_J2000,2,epoch()+0.123456789.seconds(),false),ExportCfg::default(),&[0,1]);
}
#[test] fn fixed_earth_frame() {
    compare("fixed",&source(IAU_EARTH_FRAME,2,epoch(),false),ExportCfg::default(),&[0,1]);
}
#[test] fn three_distinct_rows() {
    compare("three",&source(EARTH_J2000,3,epoch(),false),ExportCfg::default(),&[0,1,2]);
}
#[test] fn hundred_distinct_rows() {
    compare("hundred",&source(EARTH_J2000,100,epoch(),false),ExportCfg::default(),&(0..100).collect::<Vec<_>>());
}
#[test] fn large_and_small_finite_components() {
    compare("finite",&source(EARTH_J2000,2,epoch(),true),ExportCfg::default(),&[0,1]);
}
#[test] fn pre_unix_epoch() {
    compare("preunix",&source(EARTH_J2000,2,Epoch::from_gregorian_utc_at_noon(1960,1,1),false),ExportCfg::default(),&[0,1]);
}
#[test] fn filtered_last_row_of_mixed_frames() {
    let mut input=source(EARTH_J2000,3,epoch(),false);
    input.states[2].orbit.frame=IAU_EARTH_FRAME;
    let chosen=input.states[2].orbit.epoch;
    let cfg=ExportCfg::builder().start_epoch(chosen).end_epoch(chosen).step(30.seconds()).build();
    compare("filtered",&input,cfg,&[2]);
}
#[test] fn unfiltered_mixed_frames_refused() {
    let mut input=source(EARTH_J2000,3,epoch(),false);
    input.states[2].orbit.frame=IAU_EARTH_FRAME;
    let path=std::env::temp_dir().join(format!("nyx-104-mixed-{}.parquet",std::process::id()));
    let result=input.to_parquet(&path,ExportCfg::default());
    let _=std::fs::remove_file(&path);
    assert!(result.expect_err("mixed frames must be refused").to_string().contains("Cannot export mixed-frame trajectory to Parquet"));
}
