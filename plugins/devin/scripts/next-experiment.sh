#!/bin/sh
set -eu
exec "${MATHGRAPH_DEVIN_PYTHON:?set the installed MathGraph interpreter}" -I -m mathgraph_check.next_experiment
