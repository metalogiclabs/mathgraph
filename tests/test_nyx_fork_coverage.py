"""Real Git/HTTP orchestration with explicitly simulated Cargo, not native evidence."""
import importlib.util
import os
from pathlib import Path
import subprocess


def test_coverage_gap_requires_explicit_adoption_before_it_is_closed(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("coverage_challenge", Path(__file__).parents[1] / "examples/nyx_fork_coverage.py")
    challenge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(challenge)
    demo = challenge.demo
    root, binaries = tmp_path / "source", tmp_path / "bin"
    root.mkdir()
    binaries.mkdir()
    files = {demo.EXPORTER: "old exporter", demo.TEST: "// SIMULATED native test source\n", "README.md": "fixture\n",
        demo.COMPAT: 'use crate::dynamics::{SolidTides, SpacecraftDynamics};\n'
        '        if let Some(solid_tides) = &self.accel_models.solid_tides {\n'
        '    pub solid_tides: Option<SolidTides>,\n'
        '        fields.insert(\n            "solid_tides".to_string(),\n',
        "Cargo.toml": "fixture", "nyx-core/Cargo.toml": "fixture", "nyx-py/Cargo.toml": "fixture"}
    for name, content in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
    git("init", "-q")
    git("config", "user.name", "Simulation")
    git("config", "user.email", "simulation@example.invalid")
    git("add", ".")
    git("commit", "-qm", "simulated old exporter")
    monkeypatch.setattr(demo, "OLD", git("rev-parse", "HEAD"))
    (root / demo.EXPORTER).write_text('''// SIMULATED repaired source
        if let Some(state) = states.iter().find(|state| state.frame() != frame) {
            reject mixed frame;
        }
        let more_meta = metadata;
        Ok(value) => data.append_value(value),
''')
    git("add", ".")
    git("commit", "-qm", "simulated repaired exporter")
    monkeypatch.setattr(demo, "FIXED", git("rev-parse", "HEAD"))
    monkeypatch.setattr(demo, "FIXED_BLOB", git("hash-object", demo.EXPORTER))
    monkeypatch.setattr(demo, "TEST_BLOB", git("hash-object", demo.TEST))
    fake = '''#!/usr/bin/env python3
import pathlib,sys
if sys.argv[1]=='--version':print('SIMULATED TOOLCHAIN');sys.exit(0)
if sys.argv[1]=='generate-lockfile':
 pathlib.Path(sys.argv[sys.argv.index('--manifest-path')+1]).with_name('Cargo.lock').write_text('simulated lock')
 sys.exit(0)
name=sys.argv[sys.argv.index('parquet_frame_fidelity')+1]
source=(pathlib.Path(sys.argv[sys.argv.index('--manifest-path')+1]).resolve().parents[2]/'nyx-core/src/md/trajectory/traj.rs').read_text()
if 'intentionally invalid Rust' in source:print('error: SIMULATED compile failure');sys.exit(101)
holdout=name.startswith('nonzero')
mixed=name.startswith('mixed')
filtered=name.startswith('filtered')
uniform=name.startswith('uniform')
failed=(source.startswith('old') and (mixed or filtered))
failed=failed or ('reject mixed frame' not in source and not source.startswith('old') and mixed)
failed=failed or ('::VY)' in source and (uniform or holdout)) or ('::VX)' in source and holdout)
print('running 1 test')
print('test '+name+' ... '+('FAILED' if failed else 'ok'))
print('test result: '+('FAILED. 0 passed; 1 failed;' if failed else 'ok. 1 passed; 0 failed;')+' 3 filtered out;')
sys.exit(101 if failed else 0)
'''
    for name in ("cargo", "rustc"):
        p = binaries / name
        p.write_text(fake)
        p.chmod(0o755)
    monkeypatch.setenv("PATH", str(binaries) + os.pathsep + os.environ["PATH"])
    output = tmp_path / "evidence"
    report = challenge.run(root, output)
    assert report["original_detected"] == 3
    assert report["expanded_detected"] == 4
    missed = report["matrix"]["original"]["seeded-vx-times-two"]
    assert missed["declared_status"] == "PASS" and missed["holdout"]["status"] == "FAIL"
    assert report["matrix"]["expanded"]["seeded-vx-times-two"]["claims"]["holdout"] == "FAIL"
    assert report["repository_adequacy"] == "UNRESOLVED"
    assert report["build_error_control"] == "UNKNOWN"
    assert report["harmless_control"] == "PASS"
    assert report["history"]["events"] == 13
    assert (output / "rejected-expansion.txt").is_file()


def test_affine_completion_candidate_mechanics():
    path = Path(__file__).parents[1] / "examples/nyx_affine_adequacy.py"
    spec = importlib.util.spec_from_file_location("affine_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.completion([[2, 4], [3, 4]]) == {
        "dimension": 2, "rank_before": 1, "rank_after": 2, "axes": [1]}
    assert module.completion([[0, 0], [1, 0], [0, 1]])["axes"] == []
    source = """Orbit::new(7000.0,400.0,100.0,0.0,7.6,0.1,epoch,frame)
    spacecraft(epoch, EARTH_J2000)
    spacecraft(epoch + 30.seconds(), second_frame)"""
    p = module.plan(source)
    assert p["rank_before"] == 0 and p["rank_after"] == 6
    assert p["axes"] == list(range(6))
    generated = module.render(p)
    assert all(f"fn {n}()" in generated for n in p["names"])
    assert all(f"orbit.{f} += 1.0" in generated for f in module.FIELDS)
    names = p["names"]
    log = "\n".join(f"test {name} ... ok" for name in names)
    assert module.classify(names, log, 0)[0] == "PASS"
    assert module.classify(names, log.replace("ok", "FAILED", 1), 101)[0] == "FAIL"
    assert module.classify(names, log, 101)[0] == "UNKNOWN"
    assert module.classify(names, log.splitlines()[0], 0)[0] == "UNKNOWN"
    assert module.classify(names, log + "\n" + log, 0)[0] == "UNKNOWN"
    assert module.classify(names, log.replace("ok", "ignored", 1), 0)[0] == "UNKNOWN"
    assert module.classify([], "", 0)[0] == "UNKNOWN"
