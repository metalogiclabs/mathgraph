from legacy_labels import label_at


def selected_label(labels, position):
    return label_at(labels, position)


# Maintainer annotation: callers keep their public position convention.
