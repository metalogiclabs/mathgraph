"""Source-isolated RoboOrchard reader, context, default factory and base converter replay."""
from importlib import import_module
from pathlib import Path
import json
import sys
import types
from release_check import view

lab,core = map(Path,sys.argv[1:3])
bag = Path(__file__).resolve().parent / "independent"
# Load only the production reader stack. Skip package initializers that register optional
# GPU/training and image converters. All executed reader/factory/converter code is upstream.
for checkout, names in [
    (core, ["robo_orchard_core", "robo_orchard_core.utils","robo_orchard_core.datatypes"]),
    (lab, ["robo_orchard_lab","robo_orchard_lab.dataset","robo_orchard_lab.dataset.experimental",
           "robo_orchard_lab.dataset.experimental.mcap","robo_orchard_lab.dataset.experimental.mcap.msg_converter",
           "robo_orchard_lab.dataset.experimental.mcap.msg_decoder"])
]:
    for name in names:
        mod = types.ModuleType(name)
        mod.__path__ = [str(checkout.resolve().joinpath(*name.split(".")))]
        sys.modules[name] = mod
prefix = "robo_orchard_lab.dataset.experimental.mcap."
base = import_module(prefix+"msg_converter.base")
for name in base.__all__:
    setattr(sys.modules[prefix+"msg_converter"],name,getattr(base,name))
Context = import_module(prefix+"msg_decoder.decoder_ctx").McapDecoderContext
Reader = import_module(prefix+"reader").McapReader
results = {}
for mode in ["reuse_after_reset","fresh_context"]:
    ctx = Context()
    reads = []
    for name in ["chatter","eloquent-twist"]:
        if mode == "fresh_context":
            ctx = Context()
        with (bag/name/(name+".mcap")).open("rb") as stream, ctx:
            reader = Reader.make_reader(stream)
            reads.append([view(row.decoded_message) for row in reader.iter_decoded_messages(ctx)])
        assert not ctx._decoders, "outer context did not reset at file boundary"
    results[mode] = reads
print(json.dumps(results,indent=2))
