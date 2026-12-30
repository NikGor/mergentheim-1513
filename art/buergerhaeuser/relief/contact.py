"""Стык брусьев в одной плоскости. Одинаково ориентированная грань нужна снаружи."""


def joint_faces(faces):
    seen = {}
    for face in faces:
        v = tuple(map(tuple, face[2].astype("f")))
        key = tuple(sorted(v))
        if key not in seen:
            seen[key] = (face, v)
        else:
            other, prev = seen[key]
            if other is None:
                continue
            # Циклический сдвиг вершин сохраняет нормаль, обмен двух меняет.
            if v not in (prev, prev[1:] + prev[:1], prev[2:] + prev[:2]):
                seen[key] = (None, None)
    return [face for face, _ in seen.values() if face is not None]
