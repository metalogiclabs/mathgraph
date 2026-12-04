"""The verification kernel can be imported without the optional scientific stack."""

import subprocess
import sys


def test_base_kernel_without_scientific_dependencies():
    script = """
import sys

class NoScientificPackages:
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] in {'numpy', 'pandas', 'matplotlib'}:
            raise AssertionError('base import loaded ' + fullname)

sys.meta_path.insert(0, NoScientificPackages())
from mathgraph import GeneralClaim, Kernel
import mathgraph
assert Kernel.__name__ == 'Kernel'
assert 'SAIRMotifHygieneConfig' in dir(mathgraph)
"""
    subprocess.run([sys.executable, "-c", script], check=True)


def test_scientific_exports_keep_their_public_identities():
    import importlib
    import pytest

    pytest.importorskip("pandas")
    import mathgraph

    # These exports historically supersede earlier imports of the same names.
    assert mathgraph.BenchmarkResult.__module__ == "mathgraph.sair_real_compounding_benchmark"
    assert mathgraph.MultiEpisodeConfig.__module__ == "mathgraph.multi_episode_compounding"
    assert mathgraph.compute_residual_compression_gain.__module__ == "mathgraph.sair_scale_evaluation"
    for public, module in mathgraph._scientific_exports.items():
        target = mathgraph._scientific_aliases.get(public, public)
        assert getattr(mathgraph, public) is getattr(importlib.import_module(module), target)
