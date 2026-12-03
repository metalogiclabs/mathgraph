def selected_label(labels, position):
    # Directly access the label at the given position using L4YAML sequence indexing
    # and convert to string using as_str()
    return labels[position].as_str()


# Maintainer annotation: callers keep their public position convention.
