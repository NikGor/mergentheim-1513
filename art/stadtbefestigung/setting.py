"""Местные оси ворот. X на восток вдоль стены, Y через проезд к полю. План X, Z."""
from math import cos, radians, sin

ANGLE = radians(16.949210)
W, DEPTH, WALL, HEIGHT = 6.4, 7., 17.4, 22.6
ANCHOR, GRADE, FIELD = (45., -231.5), -1.097345, 9.0135517/2
ROOM = (2.16, 5.40, -2.56, 0)
TX, TZ = cos(ANGLE), sin(ANGLE)


def plan_point(x, y):
    along = FIELD - DEPTH + y
    return (ANCHOR[0]+x*TX+along*TZ, ANCHOR[1]+x*TZ-along*TX)


def gate_point(x, z):
    a,b = x-ANCHOR[0],z-ANCHOR[1]
    return a*TX+b*TZ,a*TZ-b*TX+DEPTH-FIELD


def outline(a, b, front, back):
    return [plan_point(x,y) for x,y in [(b,back),(b,front),(a,front),(a,back)]]
