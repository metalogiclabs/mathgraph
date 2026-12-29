"""Build a self-contained guarded C99 decision function and matching Lean certificate."""
from mgc import compile_table,certificate
from pathlib import Path
import argparse,hashlib,json,re
def generate(path,name):
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',name):
        raise ValueError('expected a simple ASCII identifier')
    data=Path(path).read_bytes()
    if len(data)>4096:raise ValueError('this frontend supports up to 4096 decisions')
    p,t=compile_table(data)
    sym='mg_'+name
    Path(sym+'.h').write_text(f"""#pragma once
#include <stddef.h>
/* -1 means outside the verified domain. Invoke the original function. */
static inline int {sym}(size_t x) {{
    static const unsigned char lut[{len(t)}] = {{{','.join(map(str,t))}}};
    if (x >= {len(data)}u) return -1;
    return lut[((x & {p['mask']}u) >> {p['shift']}) % {len(t)}u];
}}
""")
    Path(sym+'.lean').write_text('import Std\nset_option maxHeartbeats 32000000\ndef bit (v i : Nat) := (v >>> i) % 2\n'+certificate(name,data,p,t))
    p['source_sha256']=hashlib.sha256(data).hexdigest()
    Path(sym+'.json').write_text(json.dumps(p,sort_keys=True))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('raw',help='power of two count of binary bytes, one 0 or 1 per input')
    ap.add_argument('name')
    args=ap.parse_args()
    generate(args.raw,args.name)
