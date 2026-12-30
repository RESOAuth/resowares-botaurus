"""Illustrative MLD-style edge jacks and representative SMA aerials.
Units in mm from H1. The two generic whips measure 108 and 70 mm extended.
They illustrate size and orientation, not tuned RF geometry.
"""
import math
from strip import HALF_PITCH, GAP, SOCKET
import cadquery as cq
from cadquery import Workplane as WP
gold='#e4b956'
dark='#272a30'
rubber='#303237'
trim='#464a51'
def cylinder(r,z,h):
    return WP('XY').circle(r).extrude(h).translate((0,0,z))
def ring(r,ri,z,h):
    return WP('XY').circle(r).circle(ri).extrude(h).translate((0,0,z))
def mould(points):
    return WP('XZ').polyline(points).close().revolve()
def end_shaft(shape):
    return shape.rotate((0,0,0),(0,1,0),-90)

def make_edge(ass):
    # Local Z points out of the board, local +X points upwards.
    for y in (-9.26,-39.74):
        def add(shape,colour=gold):
            ass.add(end_shaft(shape).translate((-3.50,y,.45)),color=cq.Color(colour))
        add(WP('XY').rect(6.5,6.5).extrude(1.5).edges('|Z').fillet(.17))
        for j in (-1,1):
            for bx in (0,-2.50):
                leg=WP('XY').box(.90,.90,4).edges('<Z').chamfer(.08)
                add(leg.translate((bx,j*2.55,-2)))
        add(cylinder(.45,-4,4))
        add(cylinder(2.655,1.5,2.1))
        add(cylinder(2.87,3.6,5.9).cut(cylinder(2.31,6.55,3.1)),'#d4a448')
        for j in range(8):
            z=3.65+j*25.4/36
            add(mould([(2.86,z),(3.17,z+.18),(3.17,z+.34),(2.86,z+.55)]))
        add(ring(2.305,.735,6.55,1.05),'#fcf7e6')
        add(ring(.72,.50,6.55,1.11))
        add(cylinder(.50,6.55,.09),dark)

def make_antennas(ass,mode):
    # Upper (GPIO end) is sub-GHz, lower is 2.4 GHz. Axes match the SMA jacks.
    for i,sign in enumerate((1,-1)):
        base={'edge':(-3.50-4.25, -24.5+sign*15.24, .45),
              'up':(-4.10-6.05, -24.5+sign*HALF_PITCH, SOCKET-1.27),
              'flat':(-3.50-GAP-SOCKET, -24.5+sign*HALF_PITCH, 4.45)}[mode]
        straight=mode=='flat'
        pivot=17.6
        length=(108,70)[i]
        def add(shape,col=dark,vertical=False):
            if vertical:
                shape=shape.translate((0,0,pivot) if straight else (-pivot,0,0))
            elif not straight:
                shape=end_shaft(shape)
            ass.add(shape.translate(base),color=cq.Color(col))
        # Recessed coupling nut fits over the thread.
        nut=WP('XY').polygon(6,9.238).extrude(7.1).edges('not |Z').chamfer(.24)
        add(nut.cut(cylinder(3.23,-.02,5.47)),gold)
        add(cylinder(3.76,7.1,1.2),'#bc914a')
        add(mould([(0,8.30),(4.54,8.30),(4.84,8.6),(4.84,13.65),
                   (4.50,14.0),(0,14.0)]))
        for n in range(3):
            add(ring(4.96,4.8,9.16+n*1.40,.51),rubber)
        # A clevis with cut-away sides permits a 90 degree swivel.
        for j in (-1,1):
            ear=WP('XY').box(7.8,1.6,8.15).edges('|Y and >Z').fillet(3.75)
            add(ear.translate((0,j*3.11,17.90)))
        add(WP('XZ').circle(3.74).extrude(2.28,both=True).translate((0,0,pivot)),rubber)
        add(WP('XZ').circle(1.46).extrude(3.98,both=True).translate((0,0,pivot)),trim)
        add(WP('XZ').circle(.83).extrude(4.00,both=True).translate((0,0,pivot)),'#171a1f')
        # The whip side of the hinge is vertical in all three assemblies.
        add(WP('XY').box(6.55,4.53,6.70).edges('|Z').fillet(.90).translate((0,0,3.35)),rubber,True)
        add(cylinder(4.49,6.25,2.15).edges('>Z').fillet(.30),dark,True)
        add(cylinder(4.00,8.4,.73),trim,True)
        h=length-pivot
        rad=3.20 if i==0 else 3.65
        add(mould([(0,9.13),(4.36,9.13),(4.60,9.55),(4.60,13.4),
                   (4.39,15.7),(rad+.30,19.6),(rad,h-1.0),
                   (rad-.13,h-.53),(rad-.70,h-.10),(rad-1.40,h),(0,h)]),rubber,True)
        for j in range(2):
            add(ring(4.72,4.55,10.36+1.49*j,.5),dark,True)
