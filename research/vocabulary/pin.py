from pathlib import Path
import tomllib,os,hashlib,json,subprocess
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def inventory():
    files={}
    for label,root,ext in [('toml',Path(tomllib.__file__).parent,'*.py'),('js',Path(os.environ['SEMVER']),'*.js')]:
        assert root.is_dir()
        files.update({label+'/'+str(x.relative_to(root)):sha(x) for x in root.rglob(ext)})
    for name,path in [('perl',subprocess.check_output(['perl','-MJSON::PP','-e','print $INC{"JSON/PP.pm"}'],text=True)),('cpp','/usr/include/c++/14/charconv'),('lib',subprocess.check_output(['g++','-print-file-name=libstdc++.so.6'],text=True).strip())]:
        files[name]=sha(path)
    return files
if __name__=='__main__':Path('pins.json').write_text(json.dumps(inventory(),sort_keys=True,indent=2))
