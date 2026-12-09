import math,sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT=sys.argv[1];ONLY=sys.argv[2:] 
K=2;W,H=1080,1920;FPS=30;DUR=18.0
FB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/fuentes/SpaceMono-Bold.woff')
fL=ImageFont.truetype(FB,26*K);fM=ImageFont.truetype(FB,34*K);fT=ImageFont.truetype(FB,44*K);fS=ImageFont.truetype(FB,22*K)
AMB=(255,193,69);WH=(255,255,255)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def ph(t,a,b):return ease((t-a)/(b-a))
def bg():
    im=Image.new('RGB',(W*K,H*K));d=ImageDraw.Draw(im)
    for y in range(0,H*K,4):
        u=y/(H*K);c=tuple(int(a*(1-u)+b*u) for a,b in zip((108,142,180),(84,116,156)))
        d.rectangle([0,y,W*K,y+4],fill=c)
    return im
BG=bg()
PIV=(800,700)
def rot(p,a):
    dx,dy=p[0]-PIV[0],p[1]-PIV[1];c,s=math.cos(a),math.sin(a)
    return (PIV[0]+dx*c-dy*s,PIV[1]+dx*s+dy*c)
SC=1.17;OX=-20;OY=-60
def S(p):return ((p[0]*SC+OX)*K,(p[1]*SC+OY)*K)
def SR(p):return (p[0]*K,p[1]*K)
def line(d,pts,col,a,w=3):
    if a<=0:return
    d.line([S(p) for p in pts],fill=col+(int(255*a),),width=w*K,joint='curve')
def dline(d,p,q,col,a,w=2,on=10,off=9):
    if a<=0:return
    L=math.dist(p,q);n=int(L//(on+off))+1
    for i in range(n):
        u=i*(on+off)/L;v=min(1,(i*(on+off)+on)/L)
        d.line([S((p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)),S((p[0]+(q[0]-p[0])*v,p[1]+(q[1]-p[1])*v))],fill=col+(int(255*a),),width=w*K)
def dpoly(d,pts,col,a,w=2):
    for p,q in zip(pts,pts[1:]+pts[:1]):dline(d,p,q,col,a,w,7,7)
def text(d,xy,t,f,col,a,anchor='la',raw=False):
    if a>0:d.text((SR if raw else S)(xy),t,font=f,fill=col+(int(255*a),),anchor=anchor)
def bez(p0,p1,p2,n=20):return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0],(1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in [i/n for i in range(n+1)]]
def tooth(x0,x1,y0,y1,r=10):
    # rounded rect outline points (y0 root side, y1 crown edge)
    return [(x0,y0),(x0,y1-(r if y1>y0 else -r)),(x0+r,y1),(x1-r,y1),(x1,y1-(r if y1>y0 else -r)),(x1,y0)]
TEETH=[(255,300,'i'),(308,350,'c'),(358,405,'p'),(413,460,'p'),(470,548,'m'),(556,634,'m')]
def frame(t):
    im=BG.copy();ov=Image.new('RGBA',im.size);d=ImageDraw.Draw(ov)
    A0=ph(t,0.2,1.2)                       # aparición
    Amol=1-ph(t,3.6,4.6)                    # molares desaparecen
    wear=ph(t,5.6,7.2)                      # desgaste
    ang=math.radians(4.4)*ph(t,8.2,10.2)    # cierre mandibular
    # título
    text(d,(70,150),'DIMENSIÓN VERTICAL',fT,WH,A0,raw=True)
    sub='CON MOLARES Y DIENTES SANOS' if t<3.6 else ('SIN MOLARES' if t<5.6 else ('+ DESGASTE' if t<8.2 else 'PÉRDIDA DE DIMENSIÓN VERTICAL'))
    text(d,(72,215),sub,fL,AMB if t>=3.6 else WH,A0,raw=True)
    # --- parte fija: perfil superior + maxilar ---
    up=bez((120,520),(95,600),(140,690))+bez((140,690),(175,760),(212,775))[1:]+bez((212,775),(200,830),(195,860))[1:]+bez((195,860),(205,885),(232,890))[1:]
    line(d,up,WH,A0,3)
    line(d,[(250,812),(640,812),(700,790),(760,730)],WH,A0*0.9,3)
    text(d,(470,770),'MAXILAR',fS,WH,A0*0.8,'ma')
    # dientes superiores
    for x0,x1,k in TEETH:
        y1=900-(20 if k!='m' else 0)*wear
        a=A0*(Amol if k=='m' else 1)
        pts=tooth(x0,x1,812,y1)
        if k=='m':
            line(d,pts,AMB if t<3.6 and t>1.8 else WH,a,3);
            if t>3.6:dpoly(d,pts[1:-1]+[(x1,812),(x0,812)],WH,A0*0.35*(1-Amol))
        else:line(d,pts,WH,a,3)
        if k!='m' and wear>0:line(d,[(x0+4,y1),(x1-4,y1)],AMB,A0*wear,4)
    # ATM pivote
    c=S(PIV);r=16*K;d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],outline=WH+(int(255*A0),),width=3*K)
    text(d,(840,690),'ATM',fS,WH,A0*0.85)
    # --- parte móvil: mandíbula, dientes inferiores, perfil inferior ---
    R=lambda p:rot(p,ang)
    man=[(255,985),(640,985),(690,900),(735,840),(760,800),(780,760),(800,716)]
    man2=[(815,712),(830,800),(828,1000),(800,1080),(700,1120),(300,1135),(250,1105),(245,1040),(255,985)]
    line(d,[R(p) for p in man],WH,A0*0.9,3);line(d,[R(p) for p in man2],WH,A0*0.9,3)
    text(d,R((520,1080)),'MANDÍBULA',fS,WH,A0*0.8,'ma')
    for x0,x1,k in TEETH:
        y1=900+(20 if k!='m' else 0)*wear
        a=A0*(Amol if k=='m' else 1)
        pts=[R(p) for p in tooth(x0,x1,985,y1)]
        if k=='m':
            line(d,pts,AMB if t<3.6 and t>1.8 else WH,a,3)
            if t>3.6:dpoly(d,[R(p) for p in tooth(x0,x1,985,900)[1:-1]+[(x1,985),(x0,985)]],WH,A0*0.35*(1-Amol))
        else:line(d,pts,WH,a,3)
        if k!='m' and wear>0:line(d,[R((x0+4,y1)),R((x1-4,y1))],AMB,A0*wear,4)
    low=bez((232,905),(200,915),(195,950))+bez((195,950),(200,985),(232,1005))[1:]+bez((232,1005),(170,1050),(178,1110))[1:]+bez((178,1110),(190,1170),(260,1175))[1:]+bez((260,1175),(400,1180),(470,1260))[1:]
    line(d,[R(p) for p in low],WH,A0,3)
    # pilares: rótulo
    a_p=ph(t,1.8,2.4)*(1-ph(t,3.4,3.8))
    text(d,(595,640),'MOLARES = PILARES',fL,AMB,a_p,'ma')
    for x in (509,595):line(d,[(x,660),(x,800)],AMB,a_p*0.8,2)
    # desgaste rótulo
    a_w=ph(t,5.8,6.3)*(1-ph(t,10.6,11.0))
    text(d,(278,1240),'DESGASTE',fL,AMB,a_w,'ma');line(d,[(278,1225),(278,935)],AMB,a_w*0.7,2)
    # medición DV (subnasal -> mentón)
    sn=(212,775);me=R((260,1175));me0=(260,1175)
    aD=ph(t,2.4,3.0)
    X=70
    line(d,[(X,sn[1]),(X,me[1])],WH,aD,3)
    for y in (sn[1],me[1]):line(d,[(X-14,y),(X+14,y)],WH,aD,3)
    dline(d,(X+20,sn[1]),(sn[0]-8,sn[1]),WH,aD*0.7);dline(d,(X+20,me[1]),(me[0]-8,me[1]),WH,aD*0.7)
    text(d,(X-30,(sn[1]+me0[1])/2),'D.V.',fS,WH,aD,'mm') if False else None
    lab=ImageFont.truetype(FB,20*K)
    # gap / pérdida
    aL=ph(t,8.4,9.0)
    if ang>0:
        dline(d,(X-30,me0[1]),(330,me0[1]),AMB,aL,2)
        d.rectangle([S((X-10,me[1])),S((X+10,me0[1]))],fill=AMB+(int(200*aL),))
        text(d,(X+30,me0[1]+12),'PÉRDIDA DE ALTURA',lab,AMB,aL)
    # perfil original fantasma y flecha de adelantamiento
    a_g=ph(t,10.2,10.8)
    if a_g>0:
        P=[p for p in low]
        for i in range(0,len(P)-1,2):dline(d,P[i],P[i+1],WH,a_g*0.45,2,6,6)
    a_f=ph(t,14.6,15.2)
    if a_f>0:
        ch=R((178,1110));ch0=(178,1110)
        y=ch[1]+8
        line(d,[(ch[0]-18,y),(ch[0]-110,y)],AMB,a_f,4)
        line(d,[(ch[0]-94,y-14),(ch[0]-112,y),(ch[0]-94,y+14)],AMB,a_f,4)
        text(d,(ch[0]-112,y-50),'ADELANTAMIENTO',lab,AMB,a_f,'la')
    # consecuencias masticatorias y visuales
    groups=[('CONSECUENCIAS MASTICATORIAS',10.6,1450,['Menos piezas para masticar','Más carga y más desgaste'],[11.0,12.0]),
            ('CONSECUENCIAS VISUALES',13.2,1640,['Tercio inferior más corto','Mandíbula adelantada'],[13.6,14.6])]
    for gt,t0,y0,items,ts in groups:
        text(d,(70,y0),gt,fL,AMB,ph(t,t0,t0+0.5),raw=True)
        for i,(c,ti) in enumerate(zip(items,ts)):
            a=ph(t,ti,ti+0.5);dy=(1-a)*20;yy=y0+50+i*62
            d.ellipse([SR((76,yy+14+dy)),SR((92,yy+30+dy))],fill=WH+(int(255*a),))
            text(d,(116,yy+dy),c,fM,WH,a,raw=True)
    text(d,(70,1855),'Esquema ilustrativo · cada caso requiere valoración clínica',fS,(225,235,250),A0*0.8,raw=True)
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB').resize((W,H),Image.LANCZOS)
    return im
N=int(DUR*FPS)
idx=[int(float(x)*FPS) for x in ONLY] if ONLY else range(N)
for i in idx:frame(i/FPS).save(f'{OUT}/f{i:04d}.png')
