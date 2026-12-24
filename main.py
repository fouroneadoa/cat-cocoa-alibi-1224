#!/usr/bin/env python3
"""Christmas Eve Cocoa Alibi - stdlib-only painterly rasterizer, 2x supersample."""
import os, math, random, struct, zlib

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)
rng = random.Random(1224)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def px(x, y, c, a=1.0):
    x = int(x); y = int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i+1], buf[i+2] = c[0], c[1], c[2]
        else:
            buf[i] = clamp(buf[i]*(1-a)+c[0]*a)
            buf[i+1] = clamp(buf[i+1]*(1-a)+c[1]*a)
            buf[i+2] = clamp(buf[i+2]*(1-a)+c[2]*a)

def rect(x0, y0, x1, y1, c, a=1.0):
    x0, y0, x1, y1 = int(x0*S), int(y0*S), int(x1*S), int(y1*S)
    if a>=1.0:
        row=bytes(c)*max(0,min(W,x1)-max(0,x0))
        for y in range(max(0,y0), min(H,y1)):
            base=y*W*3; buf[base+max(0,x0)*3:base+min(W,x1)*3]=row
        return
    for y in range(max(0,y0), min(H,y1)):
        base = y*W*3
        for x in range(max(0,x0), min(W,x1)):
            i = base + x*3
            if a >= 1.0: buf[i],buf[i+1],buf[i+2]=c
            else:
                buf[i]=clamp(buf[i]*(1-a)+c[0]*a); buf[i+1]=clamp(buf[i+1]*(1-a)+c[1]*a); buf[i+2]=clamp(buf[i+2]*(1-a)+c[2]*a)

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    cx,cy,rx,ry = cx*S,cy*S,rx*S,ry*S
    if rot==0.0:
        for y in range(max(0,int(cy-ry)), min(H,int(cy+ry)+1)):
            dy=(y-cy)/ry; span=rx*math.sqrt(max(0.0,1-dy*dy))
            x0=max(0,int(cx-span)); x1=min(W,int(cx+span)+1)
            base=y*W*3
            if a>=1.0:
                buf[base+x0*3:base+x1*3]=bytes(c)*(x1-x0)
            else:
                for x in range(x0,x1):
                    i=base+x*3
                    buf[i]=clamp(buf[i]*(1-a)+c[0]*a);buf[i+1]=clamp(buf[i+1]*(1-a)+c[1]*a);buf[i+2]=clamp(buf[i+2]*(1-a)+c[2]*a)
        return
    R = max(rx,ry)
    cosr,sinr = math.cos(rot),math.sin(rot)
    for y in range(int(cy-R), int(cy+R)+1):
        if y<0 or y>=H: continue
        dy=y-cy
        for x in range(int(cx-R), int(cx+R)+1):
            if x<0 or x>=W: continue
            dx=x-cx
            u=(dx*cosr+dy*sinr)/rx; v=(-dx*sinr+dy*cosr)/ry
            if u*u+v*v<=1.0:
                i=(y*W+x)*3
                if a>=1.0: buf[i],buf[i+1],buf[i+2]=c
                else:
                    buf[i]=clamp(buf[i]*(1-a)+c[0]*a);buf[i+1]=clamp(buf[i+1]*(1-a)+c[1]*a);buf[i+2]=clamp(buf[i+2]*(1-a)+c[2]*a)

def poly(pts, c, a=1.0):
    pts=[(x*S,y*S) for x,y in pts]
    ys=[p[1] for p in pts]
    for y in range(max(0,int(min(ys))), min(H,int(max(ys))+1)):
        nodes=[]
        n=len(pts)
        for i in range(n):
            x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
            if (y1<=y<y2) or (y2<=y<y1):
                nodes.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        nodes.sort()
        for k in range(0,len(nodes)-1,2):
            xa=max(0,int(nodes[k])); xb=min(W,int(nodes[k+1])+1)
            if a>=1.0:
                buf[y*W*3+xa*3:y*W*3+xb*3]=bytes(c)*(xb-xa); continue
            for x in range(xa,xb):
                i=(y*W+x)*3
                if False: pass
                else:
                    buf[i]=clamp(buf[i]*(1-a)+c[0]*a);buf[i+1]=clamp(buf[i+1]*(1-a)+c[1]*a);buf[i+2]=clamp(buf[i+2]*(1-a)+c[2]*a)

def line(x1,y1,x2,y2,w,c,a=1.0):
    d=math.hypot(x2-x1,y2-y1); steps=max(2,int(d/max(1.6,w*0.32)))
    for i in range(steps+1):
        t=i/steps
        ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, w/2, c, a)

def curve(pts,w,c,a=1.0):
    # quadratic-ish through points via catmull sampling
    p=[pts[0]]+pts+[pts[-1]]
    for i in range(len(p)-3):
        for j in range(14):
            t=j/14; t2=t*t; t3=t2*t
            x=0.5*((2*p[i+1][0])+(-p[i][0]+p[i+2][0])*t+(2*p[i][0]-5*p[i+1][0]+4*p[i+2][0]-p[i+3][0])*t2+(-p[i][0]+3*p[i+1][0]-3*p[i+2][0]+p[i+3][0])*t3)
            y=0.5*((2*p[i+1][1])+(-p[i][1]+p[i+2][1])*t+(2*p[i][1]-5*p[i+1][1]+4*p[i+2][1]-p[i+3][1])*t2+(-p[i][1]+3*p[i+1][1]-3*p[i+2][1]+p[i+3][1])*t3)
            ellipse(x,y,w/2,w/2,c,a)

# stroke font: polylines in 0..1 box (y down)
FONT={
 'M':[[(0,1),(0,0),(.5,.55),(1,0),(1,1)]],'I':[[(.5,0),(.5,1)],[(.15,0),(.85,0)],[(.15,1),(.85,1)]],
 'S':[[(.85,.15),(.5,0),(.15,.18),(.2,.45),(.8,.6),(.85,.85),(.5,1),(.12,.85)]],
 'O':[[(.5,0),(.9,.15),(1,.5),(.9,.85),(.5,1),(.1,.85),(0,.5),(.1,.15),(.5,0)]],
 'C':[[(.9,.2),(.55,0),(.15,.2),(0,.5),(.15,.85),(.55,1),(.9,.8)]],
 'A':[[(0,1),(.5,0),(1,1)],[(.25,.65),(.75,.65)]],
 'D':[[(0,0),(0,1)],[(0,0),(.6,.05),(1,.35),(1,.65),(.6,.95),(0,1)]],
 'E':[[(.9,0),(0,0),(0,1),(.9,1)],[(0,.5),(.7,.5)]],
 '2':[[(.15,.2),(.5,0),(.85,.2),(.8,.5),(0,1),(1,1)]],
 '4':[[(.65,1),(.65,0),(0,.65),(1,.65)]],
 ' ':[],
}
def text(s,x,y,h,c,w=4,a=1.0):
    cw=h*0.72
    for ch in s:
        for stroke in FONT.get(ch,[]):
            pts=[(x+px_*cw, y+py_*h) for px_,py_ in stroke]
            for i in range(len(pts)-1):
                line(pts[i][0],pts[i][1],pts[i+1][0],pts[i+1][1],w,c,a)
        x+=cw+h*0.28
    return x

def lerp(c1,c2,t): return tuple(clamp(c1[i]+(c2[i]-c1[i])*t) for i in range(3))

def background():
    # wall gradient: deep plum-teal top to warm brown, fire glow left
    for yy in range(1024):
        t=yy/1024
        c=lerp((38,42,52),(74,44,34),t) if yy<700 else lerp((74,44,34),(52,30,22),(yy-700)/324)
        rect(0,yy,1024,yy+1,c)
    # wallpaper damask dots faint
    for gy in range(40,660,72):
        for gx in range(30,1024,72):
            ellipse(gx+(36 if (gy//72)%2 else 0),gy,5,8,(210,170,110),0.10)
    # window snow top-right behind tree
    rect(812,36,1000,300,(24,38,62)); rect(812,36,1000,300,(160,190,220),0.08)
    for _ in range(90):
        ellipse(rng.uniform(820,992),rng.uniform(44,292),rng.uniform(1.5,4),rng.uniform(1.5,4),(235,242,250),rng.uniform(.4,.95))
    rect(812,36,1000,48,(92,58,38)); rect(812,288,1000,300,(92,58,38)); rect(812,36,824,300,(92,58,38)); rect(988,36,1000,300,(92,58,38)); rect(900,36,910,300,(92,58,38))
    # calendar DEC 24
    rect(56,40,152,138,(246,238,218)); rect(56,40,152,70,(178,44,44))
    text("DEC",72,46,20,(255,240,220),3)
    text("24",72,76,44,(60,40,34),5)
    # Christmas tree right, layered branches + bokeh lights
    for i,(ty,tw) in enumerate([(150,90),(230,130),(320,170),(420,205),(520,235)]):
        poly([(880,ty-90),(880-tw,ty+90),(880+tw,ty+90)],lerp((24,74,52),(16,52,40),i/5))
        for _ in range(46):
            bx=880+rng.uniform(-tw,tw)*(0.4+0.6*rng.random()); by=ty+rng.uniform(-50,82)
            line(bx,by,bx+rng.uniform(-22,22),by+rng.uniform(8,20),3,(38,110,72),0.5)
    for _ in range(70):
        bx=rng.uniform(690,1010); by=rng.uniform(90,620)
        col=rng.choice([(255,205,110),(255,120,110),(150,220,255),(255,240,190)])
        ellipse(bx,by,rng.uniform(5,15),rng.uniform(5,15),col,0.16)
        ellipse(bx,by,rng.uniform(2,4.5),rng.uniform(2,4.5),col,0.95)
    # star
    for ang in range(0,360,72):
        line(880,58,880+26*math.cos(math.radians(ang-90)),58+26*math.sin(math.radians(ang-90)),6,(255,214,110))
    ellipse(880,58,9,9,(255,232,160))
    # fireplace left: brick, mantel, firebox
    rect(0,210,348,742,(96,52,42))
    for ry in range(222,742,44):
        rect(0,ry,348,ry+4,(62,34,28),0.65)
        for rx in range((ry//44%2)*44,348,88): rect(rx,ry,rx+4,ry+44,(62,34,28),0.55)
    for _ in range(260):
        ellipse(rng.uniform(0,348),rng.uniform(215,738),rng.uniform(2,7),rng.uniform(1,3),rng.choice([(130,72,54),(76,40,32),(150,92,64)]),0.35)
    rect(-10,176,382,222,(104,66,40))
    for i in range(26): line(0,184+i*1.4,378,182+i*1.4+rng.uniform(-2,2),1.6,(70,42,26),0.45)
    rect(-10,176,382,188,(150,102,62))
    # garland on mantel
    for gx in range(8,372,16):
        ellipse(gx,228+10*math.sin(gx/46),13,9,(30,92,58),0.95)
        if gx%48==8: ellipse(gx,236+10*math.sin(gx/46),5,5,(220,60,56))
    # firebox arch
    poly([(52,742),(52,430),(90,356),(174,330),(258,356),(296,430),(296,742)],(26,16,14))
    # fire glow layers
    for r,a in [(190,.10),(145,.14),(105,.20),(70,.28)]:
        ellipse(174,610,r,r*0.82,(255,140,50),a)
    # logs
    line(92,700,252,664,34,(62,36,24)); line(96,668,256,706,30,(78,46,28)); line(120,716,238,716,26,(50,30,20))
    for _ in range(30): line(rng.uniform(100,250),rng.uniform(660,715),rng.uniform(100,250),rng.uniform(660,715),2,(30,18,12),0.6)
    # flames: layered teardrops
    for (fx,fh,fw,col,a) in [(174,300,96,(255,110,32),.92),(132,230,66,(255,150,44),.92),(218,240,70,(255,132,38),.92),(174,215,62,(255,196,80),.96),(150,150,40,(255,222,130),.97),(200,160,42,(255,210,105),.97),(174,110,32,(255,244,196),.98)]:
        poly([(fx-fw/2,700),(fx-fw*0.28,700-fh*0.55),(fx+8,700-fh),(fx+fw*0.34,700-fh*0.5),(fx+fw/2,700)],col,a)
    for _ in range(60):
        ellipse(rng.uniform(80,272),rng.uniform(380,690),rng.uniform(1.5,4),rng.uniform(1.5,4),(255,205,120),rng.uniform(.5,1))
    # stocking MISO on mantel right end
    poly([(300,222),(356,222),(356,330),(398,372),(398,418),(356,438),(300,420)],(186,42,48))
    rect(296,214,360,248,(246,236,216))
    for _ in range(120): ellipse(rng.uniform(304,392),rng.uniform(252,430),2,2,(140,28,36),0.4)
    [text(ch,312,262+i*30,22,(255,240,214),3.6) for i,ch in enumerate("MISO")]
    ellipse(382,402,10,10,(246,236,216),0.9)
    # floor wood planks perspective
    poly([(0,742),(1024,700),(1024,1024),(0,1024)],(92,58,36))
    for i in range(9):
        y=742+i*34
        line(0,y,1024,y-42+i*4,3,(58,36,22),0.8)
    for i in range(40):
        x=rng.uniform(0,1024); y=rng.uniform(730,1010)
        line(x,y,x+rng.uniform(60,180),y+rng.uniform(-6,2),2,(122,80,48),0.5)
    # rug: oval layered pattern
    ellipse(540,900,500,150,(128,38,42))
    ellipse(540,900,462,132,(176,62,56))
    ellipse(540,900,410,112,(238,220,192))
    ellipse(540,900,356,94,(150,48,50))
    for ang in range(0,360,15):
        ellipse(540+432*math.cos(math.radians(ang)),900+122*math.sin(math.radians(ang)),10,6,(238,220,192),0.9)
    for _ in range(450):
        ang=rng.uniform(0,6.283); rr=math.sqrt(rng.random())
        ellipse(540+470*rr*math.cos(ang),900+138*rr*math.sin(ang),3,1.6,rng.choice([(210,150,120),(110,34,38),(240,225,200)]),0.28)

GREY=(118,122,134); DARK=(70,74,88); LIGHT=(196,198,208); CREAM=(244,234,218); COCOA=(92,48,28); COCOA2=(62,32,18)

def fur(cx,cy,rx,ry,n,cols,ang0=0,ang1=6.283,length=26):
    for _ in range(n):
        ang=rng.uniform(ang0,ang1); rr=math.sqrt(rng.random())*0.98
        x=cx+rx*rr*math.cos(ang); y=cy+ry*rr*math.sin(ang)
        dx=math.cos(ang)*rng.uniform(4,12)+rng.uniform(-4,4); dy=abs(math.sin(ang))*length*rng.uniform(.5,1)+8
        line(x,y,x+dx,y+dy,rng.uniform(2.5,5),rng.choice(cols),rng.uniform(.16,.38))

def cat():
    # long shadow to right (fire at left)
    ellipse(700,902,330,62,(30,18,14),0.42)
    ellipse(760,918,260,44,(30,18,14),0.30)
    # tail curling right with stripes + cocoa tip
    curve([(760,860),(900,880),(962,820),(930,748)],64,GREY)
    curve([(760,860),(900,880),(962,820),(930,748)],44,(140,144,158))
    for t in [0.25,0.45,0.65,0.85]:
        x=760+180*t; y=872-70*t*t
        line(x,y-26,x+14,y+24,10,DARK,0.55)
    ellipse(930,748,30,30,COCOA,0.85)
    # body sitting, huge
    ellipse(610,690,238,252,GREY)
    ellipse(610,690,238,252,(0,0,0),0.0)
    # haunches
    ellipse(438,800,118,128,(104,108,122)); ellipse(782,800,118,128,(104,108,122))
    # chest cream bib
    ellipse(610,700,128,190,CREAM)
    ellipse(610,640,104,150,(250,242,226))
    fur(610,700,225,240,380,[DARK,LIGHT,(150,148,160),(96,98,112)],length=30)
    fur(610,700,118,180,180,[(226,214,196),(255,250,238),(210,196,176)],length=24)
    # tabby stripes on body sides
    for i in range(7):
        y=560+i*46
        curve([(420,y),(470,y+16),(500,y+4)],11,DARK,0.5)
        curve([(800,y),(752,y+16),(722,y+4)],11,DARK,0.5)
    # front leg down (left, clean-ish) + paw
    curve([(528,760),(516,862),(522,918)],74,(128,132,146))
    ellipse(524,930,58,34,LIGHT)
    for dx in (-30,-10,12,32): line(524+dx,912,524+dx,940,4,DARK,0.6)
    # ears
    poly([(438,310),(462,96),(596,210)],GREY); poly([(782,310),(758,96),(624,210)],GREY)
    poly([(472,272),(488,150),(558,218)],(232,150,150)); poly([(748,272),(732,150),(662,218)],(232,150,150))
    for _ in range(10):
        line(rng.uniform(478,540),rng.uniform(150,240),rng.uniform(462,520),rng.uniform(96,180),2.6,(210,180,180),0.30)
        line(rng.uniform(680,742),rng.uniform(150,240),rng.uniform(700,758),rng.uniform(96,180),2.6,(210,180,180),0.30)
    # head huge
    ellipse(610,372,212,192,GREY)
    ellipse(610,420,196,150,(132,136,150))
    fur(610,372,205,185,450,[DARK,LIGHT,(150,148,160),(96,98,112)],length=24)
    # forehead tabby M stripes
    for dx in (-72,-36,0,36,72):
        curve([(610+dx,196),(610+dx*0.9,252),(610+dx*0.8,292)],12,DARK,0.65)
    # cheek fluff spikes
    for side in (-1,1):
        for i in range(9):
            y=380+i*22
            line(610+side*194,y,610+side*(216+rng.uniform(0,10)),y+14,5,(150,152,166),0.55)
    # muzzle cream
    ellipse(610,478,118,82,CREAM)
    ellipse(556,462,62,52,(250,242,226)); ellipse(664,462,62,52,(250,242,226))
    fur(610,478,110,76,120,[(226,214,196),(255,250,238)],length=16)
    # eyes: huge amber, looking LEFT-UP away from mug/paw (innocent avoidance)
    for ex in (522,698):
        ellipse(ex,368,58,66,(255,252,244))
        ellipse(ex-24,348,38,46,(232,150,40))
        ellipse(ex-24,348,38,46,(255,190,70),0.35)
        ellipse(ex-27,348,14,36,(24,18,16))
        ellipse(ex-38,326,11,14,(255,255,255))
        ellipse(ex-2,376,6,8,(255,255,255),0.9)
        curve([(ex-58,356),(ex-30,302),(ex+34,300),(ex+58,348)],9,DARK,0.9)
    # raised innocent brows
    curve([(468,286),(522,264),(578,282)],10,DARK,0.85)
    curve([(642,282),(698,264),(752,286)],10,DARK,0.85)
    # nose + small o mouth
    poly([(588,448),(632,448),(610,472)],(214,104,112))
    ellipse(610,452,22,10,(232,140,148))
    ellipse(610,502,17,21,(90,44,44))
    ellipse(610,508,10,11,(190,96,96))
    curve([(610,472),(610,486)],5,DARK,0.7)
    # cocoa on chin / whiskers / cheek - the tell
    ellipse(648,532,30,20,COCOA,0.92); ellipse(622,546,18,14,COCOA2,0.9)
    line(648,540,652,584,10,COCOA); ellipse(653,592,8,11,COCOA)
    ellipse(706,452,13,9,COCOA,0.85); ellipse(520,520,10,8,COCOA,0.8)
    for side in (-1,1):
        for i,dy in enumerate((-14,2,18)):
            curve([(610+side*66,462+dy),(610+side*150,452+dy*1.6),(610+side*226,446+dy*2.2)],3.4,(252,248,240),0.92)
    # raised oath arm (right): thick, paw high beside head
    curve([(742,672),(850,556),(884,414)],84,GREY)
    curve([(742,672),(850,556),(884,414)],58,(142,146,160))
    fur(800,520,60,110,220,[DARK,LIGHT],length=22)
    # raised paw: big, pads facing viewer, DRENCHED in cocoa
    ellipse(892,372,78,88,LIGHT)
    ellipse(892,372,78,88,(255,190,130),0.12)
    fur(892,372,72,82,180,[GREY,DARK,(220,222,232)],length=18)
    # cocoa coating lower half + drips
    ellipse(892,408,66,52,COCOA,0.92)
    ellipse(868,386,44,40,COCOA2,0.85)
    for (dx,ln) in [(-48,66),(-22,92),(4,74),(30,98),(52,58)]:
        line(892+dx,438,892+dx+rng.uniform(-4,4),438+ln,13,COCOA,0.95)
        ellipse(892+dx,442+ln,9,13,COCOA)
    # toe beans cocoa-brown
    for (dx,dy,r) in [(-46,-48,17),(-16,-62,18),(16,-62,18),(46,-46,17)]:
        ellipse(892+dx,372+dy,r,r*1.15,COCOA2)
        ellipse(892+dx-4,372+dy-5,5,5,(255,220,190),0.55)
    ellipse(892,382,30,24,COCOA2)
    ellipse(882,374,8,6,(255,220,190),0.5)
    # warm rim light from fireplace (left edge)
    for i in range(46):
        ang=math.radians(120+i*2.6)
        x=610+208*math.cos(ang); y=372+188*math.sin(ang)
        line(x,y,x-8,y+20,5,(255,176,96),0.55)
    for i in range(40):
        ang=math.radians(110+i*3.2)
        x=610+234*math.cos(ang); y=690+248*math.sin(ang)
        line(x,y,x-8,y+24,6,(255,170,92),0.45)

def pawprint(x,y,s,rot,col=COCOA,a=0.92):
    ellipse(x,y,20*s,16*s,col,a,rot)
    for dx,dy in [(-24,-20),(-8,-28),(9,-28),(24,-19)]:
        rx=dx*math.cos(rot)-dy*math.sin(rot); ry=dx*math.sin(rot)+dy*math.cos(rot)
        ellipse(x+rx*s,y+ry*s,8*s,10*s,col,a,rot)

def foreground():
    # glossy cocoa spill from mug toward cat
    ellipse(392,892,238,66,COCOA2)
    ellipse(430,884,210,54,COCOA)
    ellipse(520,872,130,36,(120,66,36))
    ellipse(300,906,120,34,COCOA)
    for (x,y,rx,ry) in [(210,880,70,26),(300,928,90,24),(500,918,110,26),(620,892,64,22),(400,850,80,20)]:
        ellipse(x,y,rx,ry,COCOA)
    for (x,y,rx) in [(330,872,52),(470,862,64),(580,884,40)]:
        ellipse(x,y,rx,10,(255,214,170),0.35)
    # pawprint trail mug -> cat (fading)
    pawprint(452,962,1.0,0.5); pawprint(548,978,0.92,0.35); pawprint(640,958,0.82,0.55,a=0.85); pawprint(724,978,0.7,0.3,a=0.7)
    # tipped red mug, large, lying on side, mouth toward cat/spill
    ellipse(252,930,168,34,(26,16,12),0.45)
    # handle behind
    curve([(128,806),(62,828),(66,892),(132,902)],26,(150,32,36))
    curve([(128,806),(62,828),(66,892),(132,902)],12,(196,52,52))
    # body: horizontal cylinder
    poly([(128,772),(352,772),(352,916),(128,916)],(186,40,44))
    ellipse(128,844,34,72,(150,30,36))
    ellipse(352,844,42,72,(120,24,30))          # open mouth rim dark
    ellipse(352,844,30,58,COCOA2)               # cocoa inside
    ellipse(346,820,16,26,(150,92,52),0.8)
    # shading bands + highlight
    rect(128,772,352,800,(232,96,88),0.85); rect(128,884,352,916,(120,24,30),0.8)
    for _ in range(160): ellipse(rng.uniform(140,340),rng.uniform(780,908),3,2,(140,28,34),0.35)
    # cream stripe + COCOA + snowflake
    rect(150,812,330,876,(246,236,216))
    text("COCOA",162,828,34,(150,34,38),5.4)
    # cocoa drips over mug edge
    for dx in (330,348):
        line(dx,880,dx+6,934,12,COCOA); ellipse(dx+7,942,8,11,COCOA)
    ellipse(352,916,44,18,COCOA)
    # marshmallows spilled
    for (x,y) in [(420,826),(462,848),(398,858)]:
        ellipse(x,y,24,18,(252,246,236)); ellipse(x-6,y-6,10,6,(255,255,255))
        ellipse(x+8,y+8,12,8,COCOA,0.55)
    # ginger cookie plate foreground right
    ellipse(852,962,138,42,(240,232,214)); ellipse(852,954,118,34,(214,200,176))
    for (x,y,r) in [(792,942,34),(856,928,38),(918,946,32)]:
        ellipse(x,y,r,r*0.78,(176,104,52))
        for _ in range(26): ellipse(x+rng.uniform(-r*.7,r*.7),y+rng.uniform(-r*.5,r*.5),2.5,2,(120,66,30),0.7)
        ellipse(x-8,y-8,4,4,(252,244,228)); ellipse(x+10,y-4,4,4,(252,244,228)); ellipse(x,y+10,4,4,(252,244,228))
    # one cookie with paw bite / cocoa paw on it
    pawprint(856,930,0.55,0.4,a=0.75)

def finish():
    pass  # light/grain/vignette applied in write_png downsample (fast)

def write_png(path):
    out=bytearray(1024*1024*3)
    for y in range(1024):
        dyv=(y/1024-0.5)*2
        for x in range(1024):
            o=(y*1024+x)*3; t=x/1024
            warm=max(0.0,1-t*1.7)*0.20
            dxv=(t-0.5)*2
            v=1-0.20*max(0.0,dxv*dxv+dyv*dyv-0.55)
            if t>0.72: v*=1-(t-0.72)*0.30
            g=rng.randint(-5,5)
            for ch in range(3):
                ssum=0
                for dy in (0,1):
                    row=((2*y+dy)*W+2*x)*3+ch
                    ssum+=buf[row]+buf[row+3]
                val=ssum//4
                if ch==0: val=val*(1+warm)+38*warm
                elif ch==1: val=val*(1+warm*0.45)+14*warm
                else: val=val*(1-warm*0.5)
                out[o+ch]=clamp((val+g)*v)&0xF8
    # Sub filter rows for compression
    raw=bytearray()
    for y in range(1024):
        row=out[y*3072:(y+1)*3072]; raw.append(1)
        prev=bytearray(3)
        enc=bytearray(3072)
        for i in range(3072):
            left=row[i-3] if i>=3 else 0
            enc[i]=(row[i]-left)&0xFF
        raw+=enc
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1024,1024,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(bytes(raw),9))+chunk(b'IEND',b'')
    with open(path,'wb') as f: f.write(png)
    return len(png)

def main():
    background(); cat(); foreground(); finish()
    outdir=os.environ.get('MAKEFUN_OUTPUT_DIR') or os.environ.get('OUT_DIR') or '/output'
    os.makedirs(outdir,exist_ok=True)
    n=write_png(os.path.join(outdir,'entry.png'))
    print(f'entry.png {n} bytes 1024x1024')

if __name__=='__main__':
    main()
