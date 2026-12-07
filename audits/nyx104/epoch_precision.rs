// SPDX-License-Identifier: AGPL-3.0-or-later
// Observe the time precision boundary without choosing a mission tolerance.
use anise::constants::frames::EARTH_J2000;
use anise::prelude::Orbit;
use nyx_space::{Spacecraft,io::ExportCfg,md::prelude::Traj,time::{Duration,Epoch,TimeUnits}};

fn main() {
    println!("input_fraction_ns\tobserved_fraction_ns\tdelta_ns\tinput_epoch\toutput_epoch");
    let zero=Epoch::from_gregorian_utc_at_noon(2026,12,7);
    for ns in [0_i128,1,789,999,1000,1001,123456789,999999999] {
        let epoch=zero+Duration::from_total_nanoseconds(ns);
        let make=|t| Spacecraft::from(Orbit::new(7000.0,400.0,100.0,1.25,-2.5,0.125,t,EARTH_J2000));
        let input=Traj {name:None,states:vec![make(epoch),make(epoch+30.seconds())]};
        let path=std::env::temp_dir().join(format!("nyx-104-precision-{}-{ns}.parquet",std::process::id()));
        let exported=input.to_parquet(&path,ExportCfg::default()).expect("precision observation export");
        let output=Traj::<Spacecraft>::from_parquet(&exported).expect("precision observation import");
        let actual=output.states[0].orbit.epoch;
        println!("{ns}\t{}\t{}\t{epoch}\t{actual}",(actual-zero).total_nanoseconds(),(actual-epoch).total_nanoseconds());
        let _=std::fs::remove_file(&exported);
    }
}
