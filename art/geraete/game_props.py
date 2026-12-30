"""Основные образцы. Одна строка на тип, одна локальная система для вида и COL."""
import bpy
from game_mesh import asset
from trades import TRADES
from running import rig, loose_wheel, rim
from small import barrel, well, bench, trough, ladder, wood, stall, crossing
from spec import DECKS

WAGON=(12000,2500,250)
WELL=(3000,700,100)
SMALL=(800,200,40)
WOOD=(600,150,30)
MODELS=[
    ('Wagon',rig,('Wagon',),WAGON,(0,0,0)),
    ('Leiter',rig,('Leiter',),WAGON,(0,3.8,0)),
    ('Barrel',barrel,(),SMALL,(-2.87,-1,0)),
    ('FireBarrel',barrel,(True,),SMALL,(-3.87,-1,0)),
    ('Well',well,(),WELL,(-3.52,1,0)),
    ('Bench',bench,(),SMALL,(-3.4,2.38,0)),
    ('Trough',trough,(),SMALL,(-3.4,3.33,0)),
    ('Ladder',ladder,(),WOOD,(-3.55,4.87,0)),
    ('Wood',wood,(),(1200,150,30),(-.63,6.51,0)),
    ('Stall',stall,(),(900,200,72),(2.44,6.84,0)),
    ('Walk',crossing,(DECKS[0],),SMALL,(5.64,4.47,0)),
    ('Cart',crossing,(DECKS[1],),SMALL,(5.64,1.10,0)),
    ('SpareWheel',loose_wheel,(),(1600,370,40),(-.83,-2.14,0)),
    ('Rim',rim,(),SMALL,(1.02,-2.14,0))
]+TRADES


def generate(scene):
    stage=scene('00_Props')
    stage.unit_settings.system='METRIC'
    counts={}
    for name,fn,args,limit,at in MODELS:
        counts[name]=asset(name,at,lambda m:fn(m,*args),limit)
    bpy.context.view_layer.update()
    return stage
