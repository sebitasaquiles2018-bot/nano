"""Corinthian-style wearable costume helmet. All dimensions in mm.
Rebuild with Python 3.13 + CadQuery 2.8. Z up, front toward -Y.
Run python helmet.py --help for export options. The split at z=0 is the brow.
"""
from pathlib import Path
import argparse, math, time
import cadquery as cq
from math import sin, cos, pi, sqrt
V, WP = cq.Vector, cq.Workplane
ROOT = Path(__file__).resolve().parent
ROOT.joinpath('work','assembled').mkdir(exist_ok=True,parents=True)
START = time.time()

# The 540 mm design head oval is approximately 150 by 192 mm.
# Change these two CLEAR inside diameters after trying the fit gauge.
WIDTH, DEPTH = 168.0, 209.0
WALL = 3.2
RISE = 94.0
PIN_D, KEY_DEPTH, PIN_PLAY = 3.0, 4.6, 0.24
PEG_R, PEG_Y, PEG_PLAY = 4.50, 21.0, 0.28
SEAT_Z = 107.0
RX, RY = WIDTH/2, DEPTH/2
assert 164 <= WIDTH <= 172 and 205 <= DEPTH <= 212
assert 3 <= WALL <= 3.6 and 0.12 <= PEG_PLAY <= 0.50

def log(*args):
    print('%5.1fs'%(time.time()-START),*args,flush=True)

def check(shape, label):
    n=len(shape.Solids())
    assert n==1 and shape.isValid() and shape.Volume()>0, (label,n,shape.isValid(),shape.Volume())
    shape=shape.Solids()[0]
    b=shape.BoundingBox()
    log(label, '%.2f x %.2f x %.2f mm, %.1f cc'%(b.xlen,b.ylen,b.zlen,shape.Volume()/1000))
    return shape

def stl(shape,path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    ok=shape.exportStl(str(path),tolerance=0.045,angularTolerance=0.135,relative=False)
    if not ok: raise RuntimeError('STL export failed')
    # OCC sometimes emits a collapsed triangle at the pole of the inner ellipsoid.
    # Strip only zero-area facets, preserving all surface vertices and winding.
    import numpy as np, struct
    data=path.read_bytes()
    facets=np.frombuffer(data,dtype=[('n','<f4',3),('v','<f4',(3,3)),('attr','<u2')],offset=84)
    v=facets['v'].astype(float)
    valid=(np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)>0)
    if not valid.all():
        path.write_bytes(data[:80]+struct.pack('<I',valid.sum())+facets[valid].tobytes())

def oval(z,x,f,b):
    return cq.Wire.makeEllipse(x,(f+b)/2,(0,(b-f)/2,z),(0,0,1),(1,0,0))

def ring_loft(pairs):
    return cq.Solid.makeLoft([oval(z,RX+t,RY+t,RY+t) for z,t in pairs],True)

def cyl(r,z0,z1,x=0,y=0):
    return cq.Solid.makeCylinder(r,z1-z0,(x,y,z0))

def pin_sites():
    for sx in (-1,1):
        for sy in (-1,1):
            yield sx*(RX+3.85)/sqrt(2),sy*(RY+3.85)/sqrt(2)

def sockets(shape):
    return shape.cut(*[cyl(PIN_D/2+PIN_PLAY,-KEY_DEPTH,KEY_DEPTH,x,y) for x,y in pin_sites()])

def gauge():
    # Flat nose marker identifies the front of the sizer.
    body = ring_loft([(0,1.6),(8,1.6)])
    tab = WP('XY').center(0,-RY-2.5).rect(12,4.4).extrude(8).edges('|Z').fillet(1.8).val()
    return body.fuse(tab).cut(ring_loft([(-1,0),(9,0)])).clean()

def hemisphere(rx,ry,h):
    unit = cq.Solid.makeSphere(100)
    return unit.transformGeometry(cq.Matrix([[rx/100,0,0,0],[0,ry/100,0,0],[0,0,h/100,0]]))

def mount():
    # Rounded raised plinth with two blind holes. Closed to the scalp.
    base=WP('XY',origin=(0,0,78)).rect(26,68).extrude(SEAT_Z-78).edges('|Z').fillet(9).edges('>Z').fillet(1.8).val()
    return base.cut(*[cyl(PEG_R+PEG_PLAY,SEAT_Z-8.65,SEAT_Z+1,0,y) for y in (-PEG_Y,PEG_Y)])

def fretwork():
    # Raised Greek keys. Lay out stations by arc length, then embed each relief in the belt.
    a,b=RX+6.2,RY+6.2
    N=36
    lengths=[0.]
    for i in range(1,3601):
        t=(i-0.5)*pi/1800
        lengths.append(lengths[-1]+math.hypot(a*cos(t),b*sin(t))*pi/1800)
    import bisect
    for i in range(N):
        t=bisect.bisect_left(lengths,lengths[-1]*i/N)*pi/1800
        x,y=a*sin(t),-b*cos(t)
        tangent=V(a*cos(t),b*sin(t),0).normalized()
        out=V(tangent.y,-tangent.x,0)
        plane=cq.Plane(origin=V(x,y,9.4)+out*1.15,xDir=tangent,normal=out)
        # Each hook is one continuous solid.
        profile=[(-8,-4.7),(-8,4.7),(5.1,4.7),(5.1,-1.35),(-2.4,-1.35),
                 (-2.4,0.45),(3.25,0.45),(3.25,2.85),(-6.1,2.85),
                 (-6.1,-2.9),(7.8,-2.9),(7.8,-4.7)]
        yield WP(plane).polyline(profile).close().extrude(-2.15).val()

def crown(ornament=True):
    dome=hemisphere(RX+WALL,RY+WALL,RISE+WALL)
    belt=ring_loft([(0,7.55),(0.9,8.2),(2.25,8.2),(3.5,6.2),
                    (15.3,6.2),(16.4,7.55),(17.8,7.55),(19.0,6.2),(22.4,0.05)])
    # Perform the interior cut last so the saddle cannot project into the head cavity.
    body=dome.fuse(belt,mount()).cut(hemisphere(RX,RY,RISE)).clean()
    body=sockets(body)
    check(body,'crown before ornament')
    if ornament: body=body.fuse(*list(fretwork()))
    return body

# Lower face and nape. Each station gives height, side growth, front and rear growth.
# The front stands forward at the eye and nose. The lower rim flares at the nape.
STATIONS=[(-151,10,10,15),(-126,7,12,11),(-101,4,13,6),(-76,2.4,14,2.0),
          (-53,1.5,13,0.9),(-28,0.8,7.3,0.35),(-10,0.28,2.0,0.13),(0,0,0,0)]

def skirt(extra):
    return cq.Solid.makeLoft([oval(z,RX+a+extra,RY+f+extra,RY+b+extra)
                             for z,a,f,b in STATIONS],False)

def bez(w,*pts):
    return w.bezier(list(pts),includeCurrent=True)

def eye_cut():
    # One continuous T aperture. Cubic arcs ease every inside corner.
    w=WP('XZ',origin=(0,-28,0)).moveTo(0,-82)
    segments=[((3,-82),(12.6,-75),(12.5,-71)),
              ((12.4,-62),(8.3,-34),(9.5,-27)),
              ((10.2,-23.1),(12.8,-21.5),(17,-20.0)),
              ((37,-13.1),(61.5,-6.0),(70,-11.4)),
              ((79.4,-17.4),(69.3,-35.0),(55.6,-41.0)),
              ((47,-45.2),(37,-47),(30,-49.8)),
              ((26.4,-51.2),(25.4,-54.2),(25.4,-58.2)),
              ((25.2,-84),(21,-113),(19.2,-130)),
              ((18.7,-134.5),(22.2,-137.5),(27,-140)),
              ((31,-142),(35,-147),(37,-154))]
    here=(0,-82)
    reverse=[]
    for p,q,r in segments:
        w=bez(w,p,q,r)
        reverse.insert(0,((-q[0],q[1]),(-p[0],p[1]),(-here[0],here[1])))
        here=r
    w=w.lineTo(-37,-154)
    for seg in reverse: w=bez(w,*seg)
    return w.close().extrude(135).val()

def hem_path(offset=0):
    # Upswept cheek, open ear arch, and long rear skirt, viewed from the side.
    w=WP('YZ',origin=(-130,0,offset)).moveTo(-165,-126)
    w=bez(w,(-140,-130),(-120,-140),(-107,-134))
    w=bez(w,(-85,-123),(-53,-99),(-33,-79))
    w=bez(w,(-19,-65),(-17,-42),(-6,-39))
    # Offset in Y as the tangent turns vertical, so the piping stays full
    # width down the back of the arch and flows smoothly into the nape.
    w=bez(w,(4+.65*offset,-36),(10+offset,-43),(10+offset,-57))
    w=bez(w,(10+offset,-78),(8+offset,-95),(17+.35*offset,-98))
    w=bez(w,(51,-105),(95,-96),(136,-83))
    return w.lineTo(136,-190).lineTo(-165,-190).close().extrude(260).val()

def faceplate(ornament=True):
    inside=skirt(0)
    outside=skirt(WALL)
    belt=ring_loft([(-12.5,1.3),(-7.0,7.2),(-5.35,7.55),(-3.5,7.55),(-2.35,8.2),(-0.9,8.2),(0,7.55)])
    body=outside.fuse(belt).cut(inside).clean()
    log('formed lower shell')
    aperture=eye_cut()
    hem=hem_path()
    body=body.cut(hem).cut(aperture)
    body=sockets(body)
    check(body,'basic face')
    if ornament:
        body=decorate(body,inside,outside,aperture,hem)
    return body

def decorate(body,inside,outside,aperture,hem):
    # The skived lip follows the real side silhouette. The other two strips
    # trace the lower eye sockets and taper into the edges of the cheeks.
    trim_shell=skirt(WALL+1.45).cut(skirt(WALL-0.95))
    rim=trim_shell.intersect(hem_path(5.1)).cut(hem)
    w=WP('XZ',origin=(0,-25,0)).moveTo(14,-140).lineTo(14,-52)
    w=bez(w,(15,-45),(43,-41),(57,-35))
    w=bez(w,(67,-31),(72,-22),(75,-18))
    w=bez(w,(77,-39),(56,-46),(37,-53))
    w=bez(w,(31,-55.5),(30.2,-59),(30,-63))
    w=bez(w,(29,-93),(25,-117),(23,-140))
    clip=w.close().extrude(130).val()
    edges=trim_shell.intersect(clip.fuse(clip.mirror('YZ')))
    trim=rim.fuse(edges).cut(hem).cut(aperture)
    log('turned edge trim')
    # Raised arris on the nasal. Each section of the ridge is tucked inside the skin.
    sections=[]
    for z,wide,fore,peak in [(-81,1.6,120.2,122.15),(-72,10.7,119.5,125.5),
            (-51,8.0,119.0,126.6),(-29,7.2,113.4,120.8),(-20,10,110.8,117.7),
            (-13,17,108.2,114.3),(-8,22,106.0,111.6),(-5,23,105.6,111.3)]:
        fore+=RY-104.5
        peak+=RY-104.5
        points=[(-wide,-fore,z),(-0.75,-peak,z),(0.75,-peak,z),(wide,-fore,z)]
        sections.append(cq.Wire.makePolygon([V(*p) for p in points],close=True))
    arris=cq.Solid.makeLoft(sections,True).cut(inside).cut(aperture)
    body=body.fuse(trim,arris).clean()
    check(body,'edging and nasal')
    # Stepped roundels at the temples, centered just above the open ear arches.
    # Local X follows the head, local Y goes up and the normal points out.
    u=V(0.984,-0.178,0).normalized()
    plane=cq.Plane(origin=(RX+1.65,-23,-27.0),xDir=(-u.y,u.x,0),normal=u)
    def disk(r,depth,fillet):
        return WP(plane).circle(r).extrude(depth).edges().fillet(fillet).val()
    boss=disk(15.4,3.05,0.7).fuse(disk(12.75,3.9,0.55))
    sunk=WP(plane).workplane(offset=3.0).circle(11.25).extrude(3).val()
    boss=boss.cut(sunk)
    rays=[]
    for i in range(12):
        a=i*pi/6
        poly=[(r*cos(a+t),r*sin(a+t)) for r,t in [(2.8,0),(5.8,0.235),(10.4,0),(5.8,-0.235)]]
        rays.append(WP(plane).workplane(offset=2.55).polyline(poly).close().extrude(1.48).val())
    boss=boss.fuse(*rays,disk(3.95,5.2,1.2)).clean()
    return body.fuse(boss,boss.mirror('YZ')).cut(inside).clean()

def quick(part,shape):
    shape=check(shape,part)
    stl(shape,ROOT/'work'/'assembled'/(part+'.stl'))
    log('exported',part)

def pin():
    return WP('XY',origin=(0,0,-4)).circle(PIN_D/2).extrude(8).edges('%CIRCLE').chamfer(.28).val()

def bed(shape):
    b=shape.BoundingBox()
    return shape.translate((-(b.xmax+b.xmin)/2,-(b.ymax+b.ymin)/2,-b.zmin))

def lay_flat(half,sign):
    return bed(half.rotate((0,0,0),(0,1,0),-90*sign))

def twist(shape):
    return bed(shape.rotate((0,0,0),(0,0,1),45))

def test_mount(right):
    # Slice a real half peg and its flange. This duplicates the seam and layer
    # direction of the two crest halves, including the bevel on the peg tip.
    clip=WP('XY').box(30,15,14).translate((0,PEG_Y,104)).val()
    piece=right.intersect(clip)
    block=WP('XY').rect(18,18).extrude(11).edges('|Z').fillet(3).val()
    block=block.cut(cyl(PEG_R+PEG_PLAY,11-8.65,12))
    samples=[block]+[lay_flat(piece,1).translate((sign*23,0,0)) for sign in (1,-1)]
    return cq.Compound.makeCompound(samples)

def step_bundle(label,items,dest):
    assy=cq.Assembly(name=label)
    for name,shape in items.items():
        assy.add(shape,name=name,color=cq.Color(0.63,0.39,0.21))
    assy.export(str(dest))
    # Reopen exchange geometry to catch transfer issues before delivery.
    readback=cq.importers.importStep(str(dest)).val()
    assert len(readback.Solids())==len(items) and readback.isValid(),dest
    log('STEP checked',dest.name,len(items),'solid(s)')

def verify_no_clash(a,b,label):
    common=a.intersect(b)
    volume=sum(s.Volume() for s in common.Solids())
    assert abs(volume)<0.001,(label,volume)
    log('no solid overlap',label)

def build():
    from crest import make_crest
    P=ROOT/'print'
    C=ROOT/'crest'
    for d in (P,C): d.mkdir(parents=True,exist_ok=True)
    stl(check(gauge(),'fit oval'), P/'00-fit-ring.stl')
    right=make_crest(peg_radius=PEG_R,peg_offset=PEG_Y)
    left=right.mirror('YZ')
    quick('crest-right',right)
    quick('crest-left',left)
    stl(test_mount(right),P/'01-crest-fit-test.stl')
    stl(lay_flat(right,1),C/'04-right.stl')
    stl(lay_flat(left,-1),C/'05-left.stl')
    crest=check(right.fuse(left),'standalone crest')
    stl(bed(crest),C/'crest-whole.stl')
    step_bundle('Crest',{'Swept_crest':crest},C/'crest.step')
    cap=check(crown(),'crown')
    quick('crown',cap)
    stl(twist(cap),P/'02-crown.stl')
    face=check(faceplate(),'face')
    quick('face',face)
    stl(twist(face.rotate((0,0,0),(1,0,0),180)),P/'03-face.stl')
    pins={'Key_'+str(i):pin().translate((x,y,0)) for i,(x,y) in enumerate(pin_sites(),1)}
    stl(cq.Compound.makeCompound([pin().translate((x,y,4)) for x in (-6,6) for y in (-6,6)]),
        P/'06-four-keys.stl')
    verify_no_clash(crest,cap,'crest / crown')
    verify_no_clash(face,cap,'face / crown')
    keys=cq.Compound.makeCompound(list(pins.values()))
    verify_no_clash(keys,cap,'alignment keys / crown')
    verify_no_clash(keys,face,'alignment keys / face')
    step_bundle('Spartan_54',{'Bowl':cap,'Mask':face,'Crest_R':right,'Crest_L':left,**pins},
                ROOT/'Spartan-54.step')
    log('done')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gauge-only',action='store_true',help='Only rebuild the printable head gauge')
    args=parser.parse_args()
    if args.gauge_only: stl(check(gauge(),'gauge'),ROOT/'print'/'00-fit-ring.stl')
    else: build()
