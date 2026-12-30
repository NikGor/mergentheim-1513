"""Датированные части, см. generations.md. Размеры в метрах."""

from dataclasses import dataclass
from bisect import bisect_right

from frame import Frame, OAK


@dataclass(frozen=True)
class Generation:
    frame: str
    jet: float
    spacing: float
    floor: float
    upper: float
    window: float
    slope: float
    sill: float
    plinth: float
    sag: float


PERIODS = (
    Generation("continuous", 0, 2.80, 2.57, 2.40, 0.62, 1.16, -0.06, 1.02, 0.18),
    Generation("continuous", 0, 2.45, 2.69, 2.48, 0.74, 1.23, -0.02, 0.82, 0.065),
    Generation("storeyed", 0.32, 1.95, 2.96, 2.66, 1.18, 1.35, 0.08, 0.36, 0.024),
    Generation("close_stud", 0.15, 1.15, 3.07, 2.90, 1.42, 1.39, 0.12, 0.32, 0),
    Generation("close_stud", 0.11, 1.02, 3.16, 2.98, 1.56, 1.43, 0.14, 0.30, 0),
)


def generation(year):
    if year > 1513:
        raise ValueError(year)
    return PERIODS[bisect_right((1400, 1445, 1476, 1506), year)]


class LapFrame(Frame):
    """Встречные выборки. В первой половине стены остаётся лицо связи,
    во второй половине непрерывен ригель. Участники могут меняться местами.
    """

    def __init__(self, plane, shape):
        super().__init__(plane, shape)
        self.rear = {}
        self.seats = []

    def lap(self, front, back):
        a, grain, mat = self.pieces[front]
        b, other, wood = self.pieces[back]
        assert mat == wood == OAK and front != back
        seat = a.intersection(b)
        assert seat.area > 1e-6
        self.rear.setdefault(back, b)
        self.rear.setdefault(front, a)
        assert all(seat.intersection(old).area < 1e-8 for old in self.seats)
        self.seats.append(seat)
        self.rear[front] = self.rear[front].difference(seat)
        self.cross(front, back)

    def close(self):
        # Два независимых сечения, даже когда изнанка упрощена.
        from shapely import union_all

        faces = [self.pieces[k][0] for k in self.rear]
        rear = union_all(list(self.rear.values()))
        assert rear.symmetric_difference(union_all(faces)).area < 1e-7
        assert abs(sum(g.area for g in self.rear.values()) - rear.area) < 1e-7
        if not self.plane.lod:
            for name, inside in self.rear.items():
                face, grain, mat = self.pieces[name]
                self.plane.solid(name, mat, face, 0, 0.1, grain, 0.0035)
                self.plane.solid(name, mat, inside, 0.1, 0.2, grain)
                self.pieces[name] = (face, grain, None)
        super().close()
