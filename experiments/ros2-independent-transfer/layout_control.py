"""Keep an explicitly declared field even when a serializer uses its name for padding."""

import importlib.util
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def check(checker):
    spec = importlib.util.spec_from_file_location("checker", checker)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    name = "example/msg/One"
    field = "structure_needs_at_least_one_member"
    with TemporaryDirectory() as tmp:
        p = Path(tmp) / "One.msg"
        for declaration, expected in (("", {}), ("uint8 " + field, {field: 7})):
            p.write_text(declaration)
            ref, declared, _ = module.custom_reference([name + "=" + str(p)])
            observed = module.canonical(ref.types[name](**{field: 7}), declared)
            assert observed == {"$type": name, **expected}
        bad = module.inspect(
            [p, p], reference_msgs=[name + "=" + str(p.with_suffix(".absent"))]
        )
        assert bad["status"] == "UNKNOWN"


if __name__ == "__main__":
    check(Path(sys.argv[1]))
