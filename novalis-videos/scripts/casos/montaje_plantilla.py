import math,sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import os
B=os.environ.get('CASO_DIR','.')  # carpeta del caso (fotos en B/src)
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/fuentes/')
OUT=B+'/fr';ONLY=[float(x) for x in sys.argv[1:]] if (len(sys.argv)<2 or sys.argv[1]!='--rango') else []
W,H,FPS=1080,1920,30
WH=(255,255,255);AMB=(255,193,69)
def F(n,s):return ImageFont.truetype(FD+n,s)
fTag=F('SpaceMono-Bold.woff',30);fSub=F('SpaceMono-Bold.woff',26);fS20=F('SpaceMono-Bold.woff',20)
fCap=F('MPLUSRounded1c-Medium.woff',40);fStep=F('SpaceMono-Bold.woff',34);fNum=F('Anton-Regular.woff',120)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def ph(t,a,b):return ease((t-a)/(b-a))
BG=Image.new('RGB',(W,H));_d=ImageDraw.Draw(BG)
for y in range(H):
    u=y/H;_d.line([(0,y),(W,y)],fill=tuple(int(a*(1-u)+b*u) for a,b in zip((108,142,180),(84,116,156))))
def blend(a,b,u):return Image.blend(a,b,u) if 0<u<1 else (b if u>=1 else a)
# ---------- utilidades ----------
def dash(d,p,q,col,w=4,on=18,off=12):
    L=math.dist(p,q)
    if L<1:return
    n=int(L//(on+off))+1
    for i in range(n):
        a=i*(on+off)/L;b=min(1,(i*(on+off)+on)/L)
        if a>=1:break
        d.line([(p[0]+(q[0]-p[0])*a,p[1]+(q[1]-p[1])*a),(p[0]+(q[0]-p[0])*b,p[1]+(q[1]-p[1])*b)],fill=col,width=w)
def dpoly(d,pts,col,w=4,on=18,off=12):
    for a,b in zip(pts,pts[1:]):dash(d,a,b,col,w,on,off)
def dring(d,c,rx,ry,col,w=4,seg=44):
    for i in range(0,seg,2):
        a0=2*math.pi*i/seg;a1=2*math.pi*(i+1)/seg
        d.line([(c[0]+rx*math.cos(a0),c[1]+ry*math.sin(a0)),(c[0]+rx*math.cos(a1),c[1]+ry*math.sin(a1))],fill=col,width=w)
def badge(d,c,n,r,col=WH):
    d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],fill=(52,82,128,235),outline=col+(255,),width=max(2,r//8))
    d.text(c,str(n),font=F('SpaceMono-Bold.woff',int(r*1.15)),fill=col+(255,),anchor='mm')
def tag(d,txt,y,a,col=WH,font=None):
    if a>0:d.text((W//2,y),txt,font=font or fTag,fill=col+(int(255*a),),anchor='ma')
def caption(im,txt,a,y=1700):
    if a<=0 or not txt:return
    d=ImageDraw.Draw(im,'RGBA');words=txt.split();lines=[];cur=''
    for w_ in words:
        if len(cur)+len(w_)+1>30 and cur:lines.append(cur);cur=w_
        else:cur=(cur+' '+w_).strip()
    lines.append(cur)
    for i,l in enumerate(lines):
        yy=y+i*58;bb=d.textbbox((W//2,yy),l,font=fCap,anchor='ma')
        d.rounded_rectangle([bb[0]-16,bb[1]-8,bb[2]+16,bb[3]+12],radius=10,fill=(30,50,85,int(200*a)))
        d.text((W//2,yy),l,font=fCap,fill=WH+(int(255*a),),anchor='ma')
def captions_at(t,cues):
    for a,b,txt in cues:
        if a<=t<b:return txt,min(ph(t,a,a+0.25),1-ph(t,b-0.25,b))
    return None,0
LOGO=Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/logo-blanco.png')).convert('RGBA')
LOGO=LOGO.resize((300,int(300*LOGO.height/LOGO.width)),Image.LANCZOS)
# ---------- caras (antes / después) ----------
P=1300
def padded(path):
    R=Image.open(path).convert('RGBA')
    al=R.getchannel('A').filter(ImageFilter.GaussianBlur(22)).point(lambda v:int(v*0.30))
    sh=Image.new('RGBA',R.size,(20,35,60,0));sh.putalpha(al)
    Pp=Image.new('RGBA',(R.width+2*P,R.height+2*P),(0,0,0,0));Pp.alpha_composite(sh,(P+6,P+14));Pp.alpha_composite(R,(P,P));return Pp
FACEP=padded(B+'/paz_cara_rgba.png');FINP=padded(B+'/paz_final_rgba.png')
FACESZ=(2434,2434)
S0=0.54;S1=S0*1.05;AX,AY,SXA,SYA=1217,1400,540,1060
def render(Pp,x0,y0,w):
    img=Pp.resize((W,H),Image.LANCZOS,box=(x0+P,y0+P,x0+P+w,y0+P+w*H/W))
    im=BG.convert('RGBA');im.alpha_composite(img)
    return im.convert('RGB')
def face_box(s_):return (AX-SXA/s_,AY-SYA/s_,W/s_)
def face_layers():
    L=[Image.new('RGBA',FACESZ) for _ in range(2)]
    d=ImageDraw.Draw(L[0]);A=(255,255,255,170)
    dash(d,(1210,520),(1210,2050),A,3,12,10)
    for y in [760,1045,1370,1960]:dash(d,(700,y),(1730,y),A,3,10,10)
    d=ImageDraw.Draw(L[1])
    d.arc([985,1480,1410,1700],15,165,fill=AMB+(255,),width=6)
    dring(d,(990,1600),40,38,WH+(255,),5);dring(d,(1405,1594),40,38,WH+(255,),5)
    return L
FL=face_layers()
def lay_on(im,L,box,a):
    ox,oy,w=box
    Lp=Image.new('RGBA',(L.width+2*P,L.height+2*P));Lp.paste(L,(P,P))
    l=Lp.resize((W,H),Image.LANCZOS,box=(ox+P,oy+P,ox+P+w,oy+P+w*H/W));l.putalpha(l.getchannel('A').point(lambda v:int(v*a)))
    return Image.alpha_composite(im,l)
# ---------- tarjetas ----------
SM=Image.open(B+'/src/sonrisa_srgb.png').convert('RGB');SMBOX=(250,200,2350,1200)
SMF=Image.open(B+'/src/sonrisa_final_srgb.png').convert('RGB');SMFBOX=(276,384,2118,1261)
IO=Image.open(B+'/src/intraoral.jpg').convert('RGB');IOBOX=(250,150,2350,1450)
PI=Image.open(B+'/pan_ini.png').convert('RGB');PIBOX=(0,0,1920,1080)
PF=Image.open(B+'/pan_fin.png').convert('RGB');PFBOX=(0,0,1840,1040)
CW=1000
def sm_layers():
    L=[Image.new('RGBA',SM.size) for _ in range(4)]
    d=ImageDraw.Draw(L[0]);dring(d,(1220,730),520,250,AMB+(255,),7,60);badge(d,(1220,1050),1,48,AMB)
    d=ImageDraw.Draw(L[1]);dpoly(d,[(640,600),(800,585),(1000,600),(1170,660),(1330,610),(1500,575),(1720,535)],WH+(255,),7,16,10)
    badge(d,(1720,420),2,48)
    d=ImageDraw.Draw(L[2]);dash(d,(560,900),(2100,900),WH+(190,),3,14,12)
    d.line([(650,860),(900,910),(1200,955),(1450,925),(1660,880),(1790,720),(1960,575)],fill=AMB+(255,),width=8,joint='curve')
    badge(d,(2080,700),3,48,AMB)
    d=ImageDraw.Draw(L[3])
    for c,r in [((690,760),75),((1730,690),80),((1930,470),70)]:dring(d,c,r,r,WH+(255,),6,30)
    badge(d,(560,940),4,48)
    return L
SL=sm_layers()
SM_TH=[('ESTÉTICA DEFICIENTE','coronas opacas y sin naturalidad',AMB),('ENCÍA INFLAMADA','en los márgenes de las prótesis',WH),
       ('PLANO IRREGULAR','piezas a distinta altura',AMB),('TINCIONES','manchas en las piezas naturales',WH)]
def io_layers():
    L=[Image.new('RGBA',IO.size) for _ in range(3)]
    d=ImageDraw.Draw(L[0])
    for c,r in [((650,560),80),((790,1040),75),((1890,1090),80)]:dring(d,c,r,r,WH+(255,),7,30)
    badge(d,(650,390),1,52)
    d=ImageDraw.Draw(L[1]);dring(d,(1160,1130),330,150,AMB+(255,),7,56);dring(d,(1180,450),380,95,AMB+(255,),6,56)
    badge(d,(1160,1330),2,52,AMB)
    d=ImageDraw.Draw(L[2]);dash(d,(600,900),(2150,900),WH+(200,),3,14,12)
    d.line([(650,860),(900,900),(1100,920),(1300,930),(1500,905),(1700,850),(1900,785),(2080,720)],fill=AMB+(255,),width=8,joint='curve')
    badge(d,(2080,600),3,52,AMB)
    return L
IL=io_layers()
IO_TH=[('PRÓTESIS MAL AJUSTADAS','desajustes y metal expuesto',WH),('INFLAMACIÓN PERIODONTAL','encía enrojecida e inflamada',AMB),
       ('MORDIDA DESEQUILIBRADA','plano de mordida irregular',AMB)]
IMPL=[((453,192),(432,398)),((775,185),(754,398)),((864,199),(830,398)),((1022,199),(995,398)),
      ((260,760),(150,950)),((336,768),(302,995)),((995,878),(947,1022)),((1152,878),(1166,1008)),((1337,837),(1344,1022)),((1468,823),(1536,947))]
FAIL=[4,5]
def pan_layers():
    L=[Image.new('RGBA',PI.size) for _ in range(3)]
    d=ImageDraw.Draw(L[0])
    for i,(a,b) in enumerate(IMPL):
        if i in FAIL:continue
        c=((a[0]+b[0])/2,(a[1]+b[1])/2);dring(d,c,48,(math.dist(a,b))/2+30,WH+(255,),5,30)
    badge(d,(1250,120),1,44)
    d=ImageDraw.Draw(L[1])
    for i,(a,b) in enumerate(IMPL):
        if i<4:continue
        dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);ux,uy=dx/n,dy/n
        dash(d,(a[0]-ux*120,a[1]-uy*120),(b[0]+ux*60,b[1]+uy*60),AMB+(255,),6,14,10)
    badge(d,(1700,800),2,44,AMB)
    d=ImageDraw.Draw(L[2])
    for i in FAIL:
        a,b=IMPL[i];c=((a[0]+b[0])/2,(a[1]+b[1])/2)
        d.ellipse([c[0]-70,c[1]-math.dist(a,b)/2-45,c[0]+70,c[1]+math.dist(a,b)/2+45],outline=AMB+(255,),width=8)
    badge(d,(225,560),3,48,AMB)
    return L
PL=pan_layers()
PAN_TH=[('IMPLANTES SIN UN PLAN COMÚN','colocados por separado',WH),('EJES DIVERGENTES','inclinaciones dispares',AMB),
        ('IMPLANTES FRACASADOS','sector inferior derecho',AMB)]
def card(img,layers,box,w,z,alphas):
    x0,y0,x1,y1=box;cw=(x1-x0)/z;ch=(y1-y0)/z;cx=(x0+x1)/2;cy=(y0+y1)/2;bx=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
    h=int(w*(y1-y0)/(x1-x0))
    base=img.resize((w,h),Image.LANCZOS,box=bx).convert('RGBA')
    for L,a in zip(layers,alphas):
        if a<=0:continue
        l=L.resize((w,h),Image.LANCZOS,box=bx);l.putalpha(l.getchannel('A').point(lambda v:int(v*a)))
        base=Image.alpha_composite(base,l)
    m=Image.new('L',(w,h),0);ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],radius=28,fill=255)
    return base,m
def seg_card(t,t0,t1,img,layers,box,title,ycard,themes,times,fadein=True):
    im=BG.copy();d=ImageDraw.Draw(im,'RGBA')
    lt=t-t0;dur=t1-t0
    alph=[ph(t,ti,ti+0.5) for ti in times]
    z=1+0.04*ph(lt,0,dur)
    c,m=card(img,layers,box,CW,z,alph)
    a=ph(lt,0,0.5) if fadein else 1.0;m=m.point(lambda v:int(v*a))
    im.paste(c,((W-CW)//2,ycard+int((1-a)*30)),m)
    tag(d,title,150,a)
    y=ycard+c.height+60
    for i,(n,s,col) in enumerate(themes):
        aa=alph[i]
        if aa<=0:continue
        yy=y+i*92+int((1-aa)*15)
        badge(d,(110,yy+26),i+1,26,col)
        d.text((160,yy-4),n,font=F('SpaceMono-Bold.woff',30),fill=col+(int(255*aa),))
        d.text((160,yy+40),s,font=F('SpaceMono-Bold.woff',23),fill=(225,235,250,int(235*aa)))
    return im
# ---------- línea de tiempo ----------
T2=11.8;T3=24.0;T4=32.0;T5=41.0;T6=48.0;T7=63.0;TS=66.0;SD=[66.0,70.0,74.4,78.0,82.4,86.4];T8=86.4;T9=97.4;END=T9+7.5
CUES=[(0.3,3.2,'Soy el Dr. Martín Aguirre y hoy te enseñaré'),(3.2,5.6,'cómo diseñé el caso de Paz.'),
      (5.8,9.0,'Después de explicarte cómo planificamos el caso paso a paso,'),(9.0,11.6,'quédate hasta el final: te enseñaré su foto final.'),
      (12.0,15.6,'Paz había recibido muchos tratamientos con implantes,'),(15.6,17.6,'pero mal coordinados.'),
      (17.6,20.4,'Nunca se había corregido su oclusión,'),(20.4,23.6,'y eso arrastró un desequilibrio en su mordida.'),
      (24.2,26.0,'Veamos su sonrisa.'),(26.0,31.6,'El resultado era una estética bastante deficiente.'),
      (32.2,35.4,'En el análisis intraoral vemos prótesis mal ajustadas,'),(35.4,40.6,'que estaban causando inflamación en las encías.'),
      (41.2,44.2,'En la panorámica se confirma lo que vemos por fuera:'),(44.2,47.6,'varios implantes fracasados.'),
      (48.3,50.2,'¿Por qué ocurre esto?'),(50.2,53.4,'Cuando la mordida no está equilibrada,'),(53.4,56.4,'las fuerzas al masticar no se reparten bien.'),
      (56.4,59.6,'Los implantes y las prótesis reciben una sobrecarga,'),(59.6,62.8,'se desajustan, la encía se inflama y los implantes fracasan.'),
      (63.2,65.9,'Así planificamos el caso de Paz, paso a paso.'),
      (66.1,69.9,'Primero, retiramos los implantes en mal estado.'),(70.1,72.4,'Segundo, reordenamos toda la oclusión,'),
      (72.4,74.3,'para que la mordida vuelva a estar equilibrada.'),(74.5,77.9,'Tercero, hicimos el diseño de su nueva sonrisa.'),
      (78.1,80.0,'Cuarto, carga inmediata:'),(80.0,82.3,'Paz salió con dientes fijos desde el primer momento.'),
      (82.5,86.2,'Y por último, el diseño final en zirconio, arriba y abajo.'),
      (86.8,89.6,'Y este es el resultado final de Paz.')]
# ---------- 1-2: cara ----------
def seg_face(t):
    s_=S0+(S1-S0)*ph(t,0,T3-0.3);box=face_box(s_)
    im=render(FACEP,*box).convert('RGBA')
    out_=1-ph(t,T3-0.5,T3);a0=ph(t,T2+0.3,T2+1.0)*out_;a1=ph(t,12.6,13.2)*out_
    for L,a in ((FL[0],a0),(FL[1],a1)):
        if a>0:im=lay_on(im,L,box,a)
    im=im.convert('RGB');d=ImageDraw.Draw(im,'RGBA')
    tag(d,'MOTIVO DE CONSULTA',150,ph(t,T2+0.2,T2+0.8)*out_)
    ox,oy,w=box;sc=W/w;mp=lambda p:((p[0]-ox)*sc,(p[1]-oy)*sc)
    def lab(Pp,Q,txt,sub,col,aa):
        if aa<=0:return
        if Pp:d.line([Pp,(Q[0],Q[1]+40)],fill=col+(int(255*aa),),width=3)
        bb=d.textbbox(Q,txt,font=fSub,anchor='ma');bb2=d.textbbox((Q[0],Q[1]+38),sub,font=fS20,anchor='ma')
        d.rounded_rectangle([min(bb[0],bb2[0])-16,bb[1]-12,max(bb[2],bb2[2])+16,bb2[3]+12],radius=10,fill=(40,65,105,int(215*aa)))
        d.text(Q,txt,font=fSub,fill=col+(int(255*aa),),anchor='ma')
        d.text((Q[0],Q[1]+38),sub,font=fS20,fill=(225,235,250,int(255*aa)),anchor='ma')
    lab(mp((1080,1640)),(290,1330),'IMPLANTES','mal coordinados',WH,ph(t,13.0,13.6)*out_)
    lab(mp((1340,1640)),(800,1330),'OCLUSIÓN','nunca se corrigió',WH,ph(t,17.8,18.4)*out_)
    lab(None,(W//2,1500),'MORDIDA DESEQUILIBRADA','consecuencia',AMB,ph(t,20.6,21.2)*out_)
    # aviso inicial: quédate hasta el final
    aa=ph(t,6.0,6.6)*(1-ph(t,11.2,11.8))
    if aa>0:
        d.rounded_rectangle([250,190,830,262],radius=36,fill=(40,65,105,int(200*aa)),outline=AMB+(int(255*aa),),width=3)
        d.text((W//2,226),'FOTO FINAL AL TERMINAR',font=F('SpaceMono-Bold.woff',26),fill=AMB+(int(255*aa),),anchor='mm')
    return im
def face_zoom(u):
    x0a,y0a,wa=face_box(S1)
    s_=2.1;cxs,cys=540,540+238
    wb=W/s_;mx,my=1200,1615;x0b=mx-cxs/s_;y0b=my-cys/s_
    e=ease(u);w=wa*(wb/wa)**e
    fxa=(mx-x0a)/wa;fya=(my-y0a)/wa;fxb=(mx-x0b)/wb;fyb=(my-y0b)/wb
    fx=fxa+(fxb-fxa)*e;fy=fya+(fyb-fya)*e
    return render(FACEP,mx-fx*w,my-fy*w,w)
# ---------- 6: esquema ----------
K=2
def esquema(t):
    lt=t-T6;S=lambda x:int(x*K)
    im=Image.new('RGBA',(W*K,H*K),(0,0,0,0));d=ImageDraw.Draw(im)
    def A(a):return int(255*max(0,min(1,a)))
    a0=ph(lt,0,0.8)
    tag2=ImageDraw.Draw(im)
    # hueso con pérdida en V alrededor del implante
    loss=ph(lt,12.4,13.6)
    cx=540;top=760
    bone=[(170,top),(cx-160,top),(cx-60-0,top+loss*150),(cx,top+loss*175),(cx+60,top+loss*150),(cx+160,top),(910,top),(910,1180),(170,1180)]
    bone=[(S(x),S(y)) for x,y in bone]
    d.polygon(bone,fill=(255,255,255,int(28*a0)));d.line(bone+[bone[0]],fill=WH+(A(a0*0.9),),width=S(3))
    d.text((S(200),S(1130)),'HUESO',font=F('SpaceMono-Bold.woff',S(22)),fill=WH+(A(a0*0.8),))
    # encía
    infl=ph(lt,11.6,12.4)
    gcol=tuple(int(a*(1-infl)+b*infl) for a,b in zip((255,255,255),(255,120,90)))
    gum=[(170,top-36),(cx-170,top-36),(cx-95,top-60),(cx+95,top-60),(cx+170,top-36),(910,top-36)]
    d.line([(S(x),S(y)) for x,y in gum],fill=gcol+(A(a0),),width=S(4+3*infl),joint='curve')
    d.text((S(720),S(top-90)),'ENCÍA',font=F('SpaceMono-Bold.woff',S(22)),fill=WH+(A(a0*0.8),))
    if infl>0:
        for k in range(3):dring(d,(S(cx),S(top-50)),S(170+k*14),S(36+k*8),(255,120,90,A(infl*(0.7-k*0.2))),S(3),40)
    # implante (rosca)
    tilt=ph(lt,8.4,9.6)*4.0
    def R(p,ang=tilt,c=(cx,top-40)):
        a=math.radians(ang);x,y=p[0]-c[0],p[1]-c[1];return (c[0]+x*math.cos(a)-y*math.sin(a),c[1]+x*math.sin(a)+y*math.cos(a))
    imp=[(cx-42,top-40),(cx+42,top-40),(cx+36,top+300),(cx,top+330),(cx-36,top+300)]
    d.line([(S(x),S(y)) for x,y in imp+[imp[0]]],fill=WH+(A(a0),),width=S(4))
    for k in range(9):
        y=top-10+k*34;d.line([(S(cx-44),S(y)),(S(cx+44),S(y+14))],fill=WH+(A(a0*0.8),),width=S(3))
    failA=ph(lt,13.8,14.4)
    if failA>0:dring(d,(S(cx),S(top+140)),S(110),S(230),AMB+(A(failA),),S(6),48)
    # corona (se desajusta)
    cr=[(cx-110,top-40),(cx+110,top-40),(cx+120,top-170),(cx+70,top-215),(cx-70,top-215),(cx-120,top-170)]
    crR=[R(p) for p in cr]
    d.polygon([(S(x),S(y)) for x,y in crR],fill=(255,255,255,A(a0*0.10)));d.line([(S(x),S(y)) for x,y in crR+[crR[0]]],fill=WH+(A(a0),),width=S(4),joint='curve')
    gap=ph(lt,8.8,9.6)
    if gap>0:
        gp=R((cx+110,top-40));dring(d,(S(gp[0]),S(gp[1])),S(46),S(46),AMB+(A(gap),),S(5),28)
    # diente antagonista que baja descentrado
    dn=ph(lt,2.2,3.6);off=-15*(1-dn)
    ant=[(cx-60,top-470),(cx+160,top-470),(cx+170,top-330),(cx+120,top-262),(cx-10,top-262),(cx-60,top-330)]
    ant=[(x+40,y-140*(1-dn)) for x,y in ant]
    d.line([(S(x),S(y)) for x,y in ant+[ant[0]]],fill=WH+(A(ph(lt,1.6,2.4)),),width=S(4),joint='curve')
    # fuerzas oblicuas
    fa=ph(lt,5.4,6.2)
    if fa>0:
        for k,(sx,sy) in enumerate([(cx+250,top-430),(cx+300,top-360),(cx+330,top-290)]):
            ex,ey=sx-150,sy+130;d.line([(S(sx),S(sy)),(S(ex),S(ey))],fill=AMB+(A(fa),),width=S(6))
            ang=math.atan2(ey-sy,ex-sx);hs=26
            d.polygon([(S(ex),S(ey)),(S(ex-hs*math.cos(ang-0.45)),S(ey-hs*math.sin(ang-0.45))),(S(ex-hs*math.cos(ang+0.45)),S(ey-hs*math.sin(ang+0.45)))],fill=AMB+(A(fa),))
    im=im.resize((W,H),Image.LANCZOS)
    base=BG.convert('RGBA');base.alpha_composite(im)
    d=ImageDraw.Draw(base)
    tag(d,'¿POR QUÉ FRACASAN?',150,a0)
    # cadena de causas
    chain=[('MORDIDA DESEQUILIBRADA',2.2),('FUERZAS MAL REPARTIDAS',5.4),('SOBRECARGA Y DESAJUSTE',8.4),('ENCÍA INFLAMADA',11.6),('IMPLANTE FRACASADO',13.4)]
    y0=1240
    for i,(txt,ts) in enumerate(chain):
        aa=ph(lt,ts,ts+0.5)
        if aa<=0:continue
        yy=y0+i*74+int((1-aa)*12);col=AMB if i in (0,4) else WH
        badge(d,(150,yy+20),i+1,22,col)
        d.text((190,yy+2),txt,font=F('SpaceMono-Bold.woff',30),fill=col+(int(255*aa),))
        if i<4 and ph(lt,chain[i+1][1],chain[i+1][1]+0.5)>0:
            d.line([(150,yy+44),(150,yy+64)],fill=WH+(int(180*aa),),width=3)
    return base.convert('RGB')
# ---------- 7: plan paso a paso ----------
STEPS=['RETIRAR IMPLANTES EN MAL ESTADO','REORDENAR TODA LA OCLUSIÓN','DISEÑO DE SONRISA','CARGA INMEDIATA','DISEÑO FINAL EN ZIRCONIO']
SUBS=['implantes del sector inferior derecho','mordida equilibrada de nuevo','nueva sonrisa planificada','dientes fijos desde el primer momento','arriba y abajo']
def stepper(d,cur,a,y=270):
    xs=[180+i*180 for i in range(5)]
    for i in range(4):d.line([(xs[i]+30,y),(xs[i+1]-30,y)],fill=WH+(int(140*a),),width=3)
    for i,x in enumerate(xs):
        on=i<=cur;col=AMB if i==cur else WH
        r=30 if i==cur else 24
        d.ellipse([x-r,y-r,x+r,y+r],fill=(52,82,128,int(235*a)) if not on else (60,95,145,int(245*a)),outline=col+(int((255 if on else 120)*a),),width=4)
        d.text((x,y),str(i+1),font=F('SpaceMono-Bold.woff',26 if i==cur else 22),fill=col+(int((255 if on else 140)*a),),anchor='mm')
def plan_intro(t):
    im=BG.copy();d=ImageDraw.Draw(im,'RGBA');lt=t-T7
    tag(d,'PLAN DE TRATAMIENTO',150,ph(lt,0,0.6))
    stepper(d,-1,ph(lt,0.2,0.8))
    for i,s in enumerate(STEPS):
        aa=ph(lt,0.5+i*0.35,0.9+i*0.35);yy=520+i*150+int((1-aa)*16)
        if aa<=0:continue
        badge(d,(150,yy+30),i+1,40,AMB if i in (1,4) else WH)
        d.text((220,yy+6),s,font=F('SpaceMono-Bold.woff',30),fill=WH+(int(255*aa),))
        d.text((220,yy+50),SUBS[i],font=F('SpaceMono-Bold.woff',23),fill=(225,235,250,int(230*aa)))
    return im
def implant_icon(d,x,y,a,s=1.0,col=WH):
    pts=[(x-14*s,y),(x+14*s,y),(x+11*s,y+110*s),(x,y+122*s),(x-11*s,y+110*s)]
    d.line(pts+[pts[0]],fill=col+(int(255*a),),width=3)
    for k in range(5):d.line([(x-15*s,y+14*s+k*20*s),(x+15*s,y+22*s+k*20*s)],fill=col+(int(200*a),),width=2)
def plan_step(t):
    k=max(i for i in range(5) if t>=SD[i]);lt=t-SD[k];dur=SD[k+1]-SD[k]
    im=BG.copy();d=ImageDraw.Draw(im,'RGBA')
    a=ph(lt,0,0.4)
    tag(d,'PLAN DE TRATAMIENTO',150,1.0)
    stepper(d,k,1.0)
    d.text((W//2,360),'PASO %d'%(k+1),font=F('SpaceMono-Bold.woff',26),fill=AMB+(int(255*a),),anchor='ma')
    d.text((W//2,402),STEPS[k],font=F('SpaceMono-Bold.woff',34),fill=WH+(int(255*a),),anchor='ma')
    d.text((W//2,452),SUBS[k],font=F('SpaceMono-Bold.woff',23),fill=(225,235,250,int(230*a)),anchor='ma')
    yc=540;z=1+0.03*ph(lt,0,dur)
    if k==0:
        L=Image.new('RGBA',PI.size);dd=ImageDraw.Draw(L)
        u=ph(lt,0.6,1.6)
        for i in FAIL:
            a_,b_=IMPL[i];c=((a_[0]+b_[0])/2,(a_[1]+b_[1])/2);hh=math.dist(a_,b_)/2+45
            dd.ellipse([c[0]-70,c[1]-hh,c[0]+70,c[1]+hh],outline=AMB+(255,),width=8)
            dd.line([(c[0]-60,c[1]-90),(c[0]+60,c[1]+90)],fill=AMB+(255,),width=10);dd.line([(c[0]+60,c[1]-90),(c[0]-60,c[1]+90)],fill=AMB+(255,),width=10)
        c,m=card(PI,[L],PIBOX,CW,z,[u])
    elif k==1:
        L=Image.new('RGBA',IO.size);dd=ImageDraw.Draw(L)
        u=ph(lt,0.8,2.6)
        irr=[(650,860),(900,900),(1100,920),(1300,930),(1500,905),(1700,850),(1900,785),(2080,720)]
        flat=[(x,900-0.00004*(x-1365)**2*0+0) for x,_ in irr]
        pts=[(x,y*(1-u)+fy*u) for (x,y),(_,fy) in zip(irr,flat)]
        col=tuple(int(a_*(1-u)+b_*u) for a_,b_ in zip(AMB,WH))
        dd.line(pts,fill=col+(255,),width=9,joint='curve')
        if u>0.95:
            for x in (650,2080):dd.ellipse([x-12,888,x+12,912],fill=WH+(255,))
        c,m=card(IO,[L],IOBOX,CW,z,[ph(lt,0.3,0.8)])
    elif k==2:
        L=Image.new('RGBA',SM.size);dd=ImageDraw.Draw(L)
        u1=ph(lt,0.5,1.1);u2=ph(lt,1.1,1.9);u3=ph(lt,1.9,2.7)
        L1=Image.new('RGBA',SM.size);d1=ImageDraw.Draw(L1);dash(d1,(1280,250),(1280,1150),WH+(255,),5,16,10)
        L2=Image.new('RGBA',SM.size);d2=ImageDraw.Draw(L2);dash(d2,(420,600),(2150,520),WH+(220,),4,14,10)
        L3=Image.new('RGBA',SM.size);d3=ImageDraw.Draw(L3)
        arc=[(560,760),(760,860),(1000,940),(1280,975),(1560,940),(1800,860),(2000,760)]
        d3.line(arc,fill=AMB+(255,),width=9,joint='curve')
        c,m=card(SM,[L1,L2,L3],SMBOX,CW,z,[u1,u2,u3])
    elif k==3:
        c=Image.new('RGBA',(CW,560),(0,0,0,0));m=Image.new('L',(CW,560),0)
        dd=ImageDraw.Draw(c)
        # arcada con implantes y puente provisional que baja
        gy=330
        dd.arc([60,gy-120,940,gy+380],200,340,fill=WH+(220,),width=4)
        xs=[230,360,500,640,770]
        for x in xs:implant_icon(dd,x,gy-10,ph(lt,0.3,0.9),1.0)
        dn=ph(lt,1.0,2.2)
        by=gy-60-190*(1-dn)
        br=[(160,by),(840,by),(820,by-90),(180,by-90)]
        dd.rounded_rectangle([170,by-100,830,by],radius=30,outline=AMB+(int(255*ph(lt,0.8,1.2)),),width=6,fill=(255,193,69,int(40*ph(lt,0.8,1.2))))
        for x in range(240,800,80):dd.line([(x,by-96),(x,by-8)],fill=AMB+(int(200*ph(lt,0.8,1.2)),),width=3)
        ck=ph(lt,2.4,2.9)
        if ck>0:
            dd.ellipse([440,40,560,160],outline=WH+(int(255*ck),),width=5)
            dd.line([(500,100),(500,62)],fill=WH+(int(255*ck),),width=5);dd.line([(500,100),(532,112)],fill=WH+(int(255*ck),),width=5)
        m=c.getchannel('A').point(lambda v:255)
        m=Image.new('L',(CW,560),255)
        bgc=BG.crop(((W-CW)//2,yc,(W+CW)//2,yc+560)).convert('RGBA');bgc.alpha_composite(c);c=bgc
    else:
        L=Image.new('RGBA',PF.size);dd=ImageDraw.Draw(L)
        u=ph(lt,0.6,1.2);u2=ph(lt,1.2,1.8)
        L2=Image.new('RGBA',PF.size);d2=ImageDraw.Draw(L2)
        dd.rounded_rectangle([440,250,1260,630],radius=40,outline=WH+(255,),width=6)
        d2.rounded_rectangle([390,610,1430,960],radius=40,outline=AMB+(255,),width=6)
        dd.text((850,230),'SUPERIOR',font=F('SpaceMono-Bold.woff',52),fill=WH+(255,),anchor='mb')
        d2.text((910,1010),'INFERIOR',font=F('SpaceMono-Bold.woff',52),fill=AMB+(255,),anchor='mt')
        c,m=card(PF,[L,L2],PFBOX,CW,z,[u,u2])
    m=m.point(lambda v:int(v*a))
    im.paste(c.convert('RGB'),((W-CW)//2,yc+int((1-a)*24)),m)
    return im
# ---------- 8: resultado ----------
def slider(a,b,x,lab=True,ya=None,la=1.0):
    im=a.copy();im.paste(b.crop((int(x),0,W,H)),(int(x),0))
    im.paste(a.crop((0,0,W,320)),(0,0))
    d=ImageDraw.Draw(im,'RGBA')
    if la>0:
        A=int(255*la);x=max(x,32)
        d.line([(x,320),(x,H)],fill=WH+(A,),width=4)
        cy=ya or H//2
        d.ellipse([x-30,cy-30,x+30,cy+30],fill=(52,82,128,int(240*la)),outline=WH+(A,),width=4)
        d.polygon([(x-8,cy-10),(x-20,cy),(x-8,cy+10)],fill=WH+(A,));d.polygon([(x+8,cy-10),(x+20,cy),(x+8,cy+10)],fill=WH+(A,))
    return im,d
def seg_result(t):
    lt=t-T8
    box=face_box(S1)
    A_=render(FACEP,*box);B_=render(FINP,*box)
    if lt<6.2:
        # revelación: entra la foto final y luego deslizador
        x=W*(1-ph(lt,0.6,2.8))
        im,d=slider(A_,B_,x,ya=1250,la=1-ph(lt,2.6,3.0))
        ta=ph(lt,0.2,0.8);d.rounded_rectangle([60,250,260,300],radius=20,fill=(40,65,105,int(200*ta)));d.text((160,275),'ANTES',font=fSub,fill=WH+(int(255*ta),),anchor='mm')
        d.rounded_rectangle([800,250,1020,300],radius=20,fill=(40,65,105,int(200*ta)));d.text((910,275),'DESPUÉS',font=fSub,fill=AMB+(int(255*ta),),anchor='mm')
        tag(d,'RESULTADO FINAL',150,ph(lt,0.2,0.8))
        return im
    # sonrisa antes / después
    l2=lt-6.2
    a1,_=card(SM,[],SMBOX,CW,1.0,[]);b1,mk=card(SMF,[],SMFBOX,CW,1.0,[])
    b1=b1.resize(a1.size)
    ch=a1.height;yc=700
    base=BG.copy();d=ImageDraw.Draw(base,'RGBA')
    x=CW*(1-ph(l2,0.6,2.8))
    comp=a1.copy();comp.paste(b1.crop((int(x),0,CW,ch)),(int(x),0))
    mk=Image.new('L',(CW,ch),0);ImageDraw.Draw(mk).rounded_rectangle([0,0,CW-1,ch-1],radius=28,fill=255)
    fa=ph(l2,0,0.4)
    base.paste(comp.convert('RGB'),((W-CW)//2,yc),mk.point(lambda v:int(v*fa)))
    d=ImageDraw.Draw(base,'RGBA');X=(W-CW)//2+min(max(x,28),CW-28);la=fa*(1-ph(l2,2.6,3.0))
    if la>0:
        d.line([(X,yc),(X,yc+ch)],fill=WH+(int(255*la),),width=4)
        d.ellipse([X-26,yc+ch/2-26,X+26,yc+ch/2+26],fill=(52,82,128,int(240*la)),outline=WH+(int(255*la),),width=4)
    tag(d,'RESULTADO FINAL',150,1.0)
    d.text((W//2,560),'ANTES  ·  DESPUÉS',font=fTag,fill=WH+(int(255*fa),),anchor='ma')
    d.text((W//2,yc+ch+70),'Zirconio superior e inferior',font=F('SpaceMono-Bold.woff',26),fill=(225,235,250,int(230*fa)),anchor='ma')
    return base
def endcard(t):
    im=BG.copy();d=ImageDraw.Draw(im,'RGBA');lt=t-T9
    a=ph(lt,0.2,0.9)
    lg=LOGO.copy();lg.putalpha(lg.getchannel('A').point(lambda v:int(v*a)));im.paste(lg,((W-LOGO.width)//2,560),lg)
    a2=ph(lt,0.8,1.4);a3=ph(lt,1.3,1.9)
    d.text((W//2,830),'¿Te gustaría ver cómo',font=fCap,fill=WH+(int(255*a2),),anchor='ma')
    d.text((W//2,890),'podría cambiar tu sonrisa?',font=fCap,fill=WH+(int(255*a2),),anchor='ma')
    fN=F('Anton-Regular.woff',120);grs=['681','366','800'];gap=34
    bbs=[d.textbbox((0,0),g,font=fN) for g in grs];ws=[b_[2]-b_[0] for b_ in bbs];tot=sum(ws)+gap*2;x=(W-tot)/2
    for i,(g,wg) in enumerate(zip(grs,ws)):
        t0=1.3+0.45*i;ag=ph(lt,t0,t0+0.25)
        if ag<=0:x+=wg+gap;continue
        u=max(0,min(1,(lt-t0)/0.45))
        sc=1+0.22*math.sin(math.pi*u)  # pequeño zoom: crece y vuelve
        p2=max(0,min(1,(lt-(3.2+0.45*i))/0.45));sc+=0.10*math.sin(math.pi*p2)  # segundo pulso suave
        gi=Image.new('RGBA',(int(wg)+40,190),(0,0,0,0));ImageDraw.Draw(gi).text((20-bbs[i][0],10),g,font=fN,fill=AMB+(int(255*ag),))
        gi=gi.resize((int(gi.width*sc),int(gi.height*sc)),Image.LANCZOS)
        cx=x+wg/2;cy=990+70
        im.paste(gi,(int(cx-gi.width/2),int(cy-gi.height/2)),gi)
        x+=wg+gap
    d.text((W//2,1740),'Contenido informativo. No sustituye la valoración de tu odontólogo.',font=F('SpaceMono-Bold.woff',18),fill=(225,235,250,int(220*a)),anchor='ma')
    d.text((W//2,1772),'Cada caso es diferente y los resultados pueden variar.',font=F('SpaceMono-Bold.woff',18),fill=(225,235,250,int(220*a)),anchor='ma')
    return im
def frame(t):
    SMC=lambda t:seg_card(t,T3,T4,SM,SL,SMBOX,'LA SONRISA',540,SM_TH,[26.4,27.8,29.0,30.2],fadein=False)
    IOC=lambda t:seg_card(t,T4,T5,IO,IL,IOBOX,'ANÁLISIS INTRAORAL',500,IO_TH,[33.6,36.0,38.4],fadein=False)
    if t<T3: im=seg_face(t)
    elif t<T3+1.5:
        im=blend(face_zoom(ph(t,T3,T3+1.1)),SMC(t),ph(t,T3+0.85,T3+1.5))
    elif t<T4-0.5: im=SMC(t)
    elif t<T4+0.5: im=blend(SMC(t),IOC(t),ph(t,T4-0.5,T4+0.5))
    elif t<T5: im=IOC(t)
    elif t<T6: im=seg_card(t,T5,T6,PI,PL,PIBOX,'PANORÁMICA INICIAL',520,PAN_TH,[42.0,43.4,45.0])
    elif t<T7: im=esquema(t)
    elif t<TS: im=plan_intro(t)
    elif t<T8: im=plan_step(t)
    elif t<T9: im=seg_result(t)
    else: im=endcard(t)
    for tb in (T6,T7,TS,T8,T9):
        if tb-0.35<=t<tb:im=blend(im,BG,ph(t,tb-0.35,tb))
        if tb<=t<tb+0.3 and tb in (T6,T8):im=blend(BG,im,ph(t,tb,tb+0.3))
    if t<0.4:im=blend(BG,im,ph(t,0,0.4))
    txt,a=captions_at(t,CUES)
    if txt:im=im.convert('RGB');caption(im,txt,a)
    return im.convert('RGB')
N=int(END*FPS)
if len(sys.argv)>2 and sys.argv[1]=='--rango':idx=range(int(sys.argv[2]),min(N,int(sys.argv[3])))
else:idx=[int(x*FPS) for x in ONLY] if ONLY else range(N)
for i in idx:frame(i/FPS).save(f'{OUT}/f{i:05d}.png')
print('frames',N,'dur',END)
