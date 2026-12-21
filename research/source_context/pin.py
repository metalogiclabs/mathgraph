from pathlib import Path
from hashlib import sha256
import json
paths=sorted(Path('/usr/share/locale').glob('*/LC_MESSAGES/inkscape.mo'))
assert len(paths)==54
Path('pins.json').write_text(json.dumps({str(p):sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))
