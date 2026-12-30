"""Метрические векторные листы. Никаких внешних растров и шрифтов в файле."""
from html import escape
from pathlib import Path
from layout import SOURCE

PAPER, INK, SOFT, RULE = '#f9f6ec', '#20353c', '#546265', '#cdc6b4'
BLUE, WATER, RUST, GREEN = '#34567a', '#166977', '#a0472c', '#46664f'


class Sheet:
    def __init__(self, number, title, caption, height=1120):
        self.h = height
        self.xml = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="{height}" viewBox="0 0 1800 {height}">',
            '<title>'+escape(title)+'</title>',
            '<desc>'+escape(SOURCE)+'</desc>',
            '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L6,3 L0,6 L1.5,3 Z" fill="#20353c"/></marker></defs>']
        self.rect(0,0,1800,height,PAPER)
        self.text(52,42,'MERGENTHEIM    /    19 VII 1513     •     OCHSENGASSE     +     MARKT',18,RUST,bold=True)
        self.text(1748,42,(number+'    /    04' if number else 'ЗАМЕРЫ'),19,SOFT,'end',True)
        self.text(50,96,title,43,INK,bold=True,serif=True)
        self.text(52,133,caption,20,SOFT)
        self.line([(52,156),(1748,156)],RULE,1.6)

    def rect(self,x,y,w,h,fill,stroke='none',sw=1):
        self.xml.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self,pts,col=INK,width=1.5,dash='',arrow=False,fill='none',closed=False):
        data = ' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
        style = (f' stroke-dasharray="{dash}"' if dash else '') + (' marker-end="url(#arrow)"' if arrow else '')
        self.xml.append(f'<path d="M{data}{"Z" if closed else ""}" fill="{fill}" stroke="{col}" stroke-width="{width}" stroke-linejoin="round"{style}/>')

    def poly(self,pts,fill,col=INK,sw=1):
        self.line(pts,col,sw,fill=fill,closed=True)

    def dot(self,x,y,r,fill,col='none',sw=1):
        self.xml.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{col}" stroke-width="{sw}"/>')

    def text(self,x,y,value,size=18,col=INK,anchor='start',bold=False,serif=False):
        font = 'DejaVu Serif,serif' if serif else 'DejaVu Sans,sans-serif'
        self.xml.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{font}" font-size="{size}" fill="{col}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    def note(self,x,y,title,*rows):
        self.text(x,y,title,21,INK,bold=True)
        for i,row in enumerate(rows):
            self.text(x,y+30+i*25,row,18,SOFT)

    def dim(self,x1,x2,y,value):
        self.line([(x1,y),(x2,y)],SOFT,1.2)
        for x in (x1,x2):
            self.line([(x-5,y+7),(x+5,y-7)],SOFT,1.5)
        self.text((x1+x2)/2,y-11,value,17,INK,'middle',True)

    def clip(self,key,x,y,w,h):
        self.xml.append(f'<clipPath id="{key}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#{key})">')

    def close(self):
        self.xml.append('</g>')

    def save(self,name,foot):
        self.line([(52,self.h-65),(1748,self.h-65)],RULE)
        self.text(52,self.h-27,foot,17,SOFT)
        self.text(1748,self.h-27,'УЛИЦЫ     /     ВТОРАЯ ВЕРСИЯ',16,INK,'end',True)
        path=Path(__file__).parent/'views'/f'{name}.svg'
        path.write_text('\n'.join(self.xml+['</svg>'])+'\n', encoding='utf-8')
