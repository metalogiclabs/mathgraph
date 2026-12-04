"""Proposed integration for applying one read configuration to a series of recordings."""

from collections.abc import Sequence
from pathlib import Path

from robo_orchard_lab.dataset.experimental.mcap.reader import (
    MakeIterMsgArgs,
    McapReader,
)


def read_series(recordings: Sequence[Path], options: MakeIterMsgArgs):
    """Return each recording's selected rows in order. Caller options are reusable."""
    rows = []
    for path in recordings:
        with path.open("rb") as stream:
            rows.append(list(McapReader.make_reader(stream).iter_messages(options)))
    return rows


def recording_count(recordings: Sequence[Path]) -> int:
    return len(recordings)


def selected_topics(options: MakeIterMsgArgs):
    return options.topics
