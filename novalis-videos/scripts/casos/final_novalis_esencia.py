"""Final de marca Novalis «Esencia» (5,6 s, 1080x1920, 30 fps, sin sonido).
Corchetes del logo juntos desde la cámara -> se abren con una rendija de luz cian -> ODONTOLOGÍA / EXCELENCIA /
CERCANÍA (Jost, tracking que se cierra) -> NOVALIS en 3D con brillo cian -> CLÍNICA DENTAL, pin, BARGAS · TOLEDO y
teléfono. Desenfoque de movimiento real (5 subfotogramas) y push-in de cámara del 3,5 %.
Uso: python3 final_novalis_esencia.py           -> videos/final/final-novalis-esencia.mp4
     python3 final_novalis_esencia.py --ver T..  -> fotogramas sueltos en videos/final/prev/
"""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from scipy import ndimage
import os, sys, subprocess
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')+'/'; O=R+'videos/final/'
W,H=1080,1920; FOC=1500.0; CY0=H*0.40
def cl(x): return min(max(x,0),1)
def eo(x,n=3): x=cl(x); return 1-(1-x)**n
def eio(x): x=cl(x); return x*x*x*(x*(6*x-15)+10)
BG=Image.new('RGB',(W,H)); d_=ImageDraw.Draw(BG)
for y in range(H):
    u=y/H; d_.line([(0,y),(W,y)],fill=tuple(int(a*(1-u)+b*u) for a,b in zip((108,142,180),(84,116,156))))
BG=BG.convert('RGBA')
def F(n,s,v=None):
    f=ImageFont.truetype(R+'assets/fuentes/'+n,s)
    if v: f.set_variation_by_name(v)
    return f
ESC=1.10; LX=(W-664*ESC)/2; LY=540
# ---------- texturas (a 2x)
K=2
L=np.array(Image.open(R+'assets/logo-blanco.png').convert('RGBA')); lab,_=ndimage.label(L[...,3]>40); labd=ndimage.grey_dilation(lab,size=5)
LETRAS=[]
for i in (4,2,5,6,7,8,3):
    sl=ndimage.find_objects(lab)[i-1]; y0,y1,x0,x1=sl[0].start-3,sl[0].stop+3,sl[1].start-3,sl[1].stop+3
    a=L[y0:y1,x0:x1].copy(); a[...,3]=np.where(labd[y0:y1,x0:x1]==i,a[...,3],0)
    im=Image.fromarray(a); im=im.resize((round(im.width*ESC*K),round(im.height*ESC*K)),Image.LANCZOS)
    LETRAS.append((im,LX+(x0+x1)/2*ESC,LY+(y0+y1)/2*ESC))
def corchete_tex(sup,k):
    # corchete: tres barras con esquinas y extremos ligeramente redondeados (radio 0,45 del trazo)
    w,h,t=236*k,78*k,23*k; S=4; r=int(t*0.45*S)
    img=Image.new('L',(int(w*S)+4,int(h*S)+4),0); d=ImageDraw.Draw(img); W_,H_,T_=int(w*S),int(h*S),int(t*S)
    yb=0 if sup else H_-T_
    d.rounded_rectangle([0,yb,W_,yb+T_],radius=r,fill=255)
    d.rounded_rectangle([0,0,T_,H_],radius=r,fill=255); d.rounded_rectangle([W_-T_,0,W_,H_],radius=r,fill=255)
    img=img.resize((img.width//S,img.height//S),Image.LANCZOS); o=Image.new('RGBA',img.size,(255,255,255,0)); o.putalpha(img); return o
CORCH=[corchete_tex(True,ESC*K*1.6),corchete_tex(False,ESC*K*1.6)]
CXL=(391+627)/2; CYS=[(10+88)/2,(259+345)/2]; CYL=(10+345)/2
def pin_tex(s):
    S=4; w,h=int(s*0.78*S),int(s*S); im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); r=w/2
    d.ellipse([0,0,w,w],fill=255); d.polygon([(w*0.08,r*1.25),(w*0.92,r*1.25),(w/2,h)],fill=255)
    d.ellipse([w/2-r*0.40,r-r*0.40,w/2+r*0.40,r+r*0.40],fill=0)
    im=im.resize((w//S,h//S),Image.LANCZOS); o=Image.new('RGBA',im.size,(255,255,255,0)); o.putalpha(im); return o
PIN=pin_tex(112*K)
def _cifras(txt='681 366 800',size=118,yc=1640,tr=4):
    f=F('OpenSans.ttf',size*K,'Bold'); d=ImageDraw.Draw(Image.new('L',(1,1)))
    ws=[d.textlength(ch,font=f)/K for ch in txt]; x=W/2-(sum(ws)+tr*(len(txt)-1))/2; out=[]
    for ch,w in zip(txt,ws):
        if ch!=' ':
            bb=f.getbbox(ch,anchor='ls'); tex=Image.new('RGBA',(bb[2]-bb[0]+8*K,bb[3]-bb[1]+8*K),(255,255,255,0))
            ImageDraw.Draw(tex).text((4*K-bb[0],4*K-bb[1]),ch,font=f,fill=(255,255,255,255),anchor='ls')
            out.append((tex,x+(bb[0]/K+bb[2]/K)/2,yc+(bb[1]/K+bb[3]/K)/2))
        x+=w+tr
    return out
CIFRAS=_cifras()
# ---------- 3D: plano texturizado extruido (capas) con perspectiva
def rot(p,ax,ay,az):
    x,y,z=p
    y,z=y*math.cos(ax)-z*math.sin(ax),y*math.sin(ax)+z*math.cos(ax)
    x,z=x*math.cos(ay)+z*math.sin(ay),-x*math.sin(ay)+z*math.cos(ay)
    x,y=x*math.cos(az)-y*math.sin(az),x*math.sin(az)+y*math.cos(az)
    return (x,y,z)
def proj(p): x,y,z=p; k=FOC/(FOC+z); return (W/2+(x-W/2)*k, CY0+(y-CY0)*k)
def warp_into(dst_im,tex,quad):
    xs=[q[0] for q in quad]; ys=[q[1] for q in quad]
    bx0,by0=max(0,int(min(xs))-2),max(0,int(min(ys))-2); bx1,by1=min(W,int(max(xs))+3),min(H,int(max(ys))+3)
    if bx1<=bx0 or by1<=by0: return
    w,h=tex.size; src=[(0,0),(w,0),(w,h),(0,h)]; A=[];B=[]
    for (X,Y),(x,y) in zip(quad,src):
        X-=bx0; Y-=by0; A.append([X,Y,1,0,0,0,-x*X,-x*Y]); B.append(x); A.append([0,0,0,X,Y,1,-y*X,-y*Y]); B.append(y)
    k=np.linalg.solve(np.array(A,float),np.array(B,float))
    dst_im.alpha_composite(tex.transform((bx1-bx0,by1-by0),Image.PERSPECTIVE,tuple(k),Image.BICUBIC),(bx0,by0))
def objeto3d(dst,tex,c,size,ang,dep,lado=(196,214,232),cara=None):
    # tex: textura; c=(x,y,z) centro; size=(w,h) en px de pantalla con z=0; dep: profundidad en px
    w,h=size
    def Q(dz): return [proj(tuple(a+b for a,b in zip(rot((u*w/2,v*h/2,dz),*ang),c))) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    n=int(dep/1.0)   # una capa por píxel de profundidad: canto continuo
    if n>0:
        al=tex.getchannel('A')
        for i in range(n,0,-1):
            f=0.80+0.20*(1-i/n); col=tuple(int(x*f) for x in lado)
            t2=Image.new('RGBA',tex.size,col+(255,)); t2.putalpha(al); warp_into(dst,t2,Q(dep*i/n))
    warp_into(dst,cara or tex,Q(0))
def capa_objeto(fn,blur,sombra):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); fn(lay)
    sh=None
    if sombra>0:
        a=lay.getchannel('A'); sh=Image.new('RGBA',(W,H),(20,40,70,255))
        sh.putalpha(ImageChops.offset(a,int(10+30*(1-sombra)),int(18+50*(1-sombra))).filter(ImageFilter.GaussianBlur(12+18*(1-sombra))).point(lambda v:int(v*0.45)))
    if blur>0.5: lay=lay.filter(ImageFilter.GaussianBlur(blur))
    return lay,sh
def frame(t):
    im=BG.copy(); capas=[]
    # --- corchetes: llegan juntos desde la cámara (cerrados), se abren en vertical para las palabras
    #     y al final viajan a su sitio a la derecha de NOVALIS
    sA=ESC*1.6; ap=eio((t-1.15)/0.4)                    # apertura
    cie=eio((t-3.05)/0.6)                                # viaje al logo
    s=sA+(ESC-sA)*cie
    cx=W/2+(LX+CXL*ESC-W/2)*cie; cy=CY0+(LY+CYL*ESC-CY0)*cie
    junto=[-(78/2)*sA+10, (86/2)*sA-10]                        # brazos tocándose: marco cerrado
    abierto=[-(78/2)*sA-135, (86/2)*sA+135]              # hueco para las palabras
    logo=[(CYS[0]-CYL)*ESC,(CYS[1]-CYL)*ESC]
    for g in (0,1):
        p=eo((t-0.05*g)/1.1,3); ov=1-p
        oy=junto[g]+(abierto[g]-junto[g])*ap; oy=oy+(logo[g]-oy)*cie
        pos=(cx,cy+oy,-1250*ov)
        ang=(0.30*ov*(1 if g==0 else -1),0.22*ov*(-1 if g==0 else 1),0.06*ov)
        dep=55*s*(1-eio((t-0.85)/0.35))
        tex=CORCH[g]; sz=(236*s*tex.width/(236*ESC*K*1.6), 78*s*tex.height/(78*ESC*K*1.6))
        capas.append(capa_objeto(lambda L_,tex=tex,pos=pos,sz=sz,ang=ang,dep=dep: objeto3d(L_,tex,pos,sz,ang,dep),18*ov**1.5,p))
    # --- palabras entre los corchetes abiertos: aparecen con zoom y desenfoque, se van hacia arriba
    for k,(pal,t0) in enumerate((('Odontología',1.35),('Excelencia',1.9),('Cercanía',2.45))):
        e_in=eo((t-t0)/0.3,3); e_out=eio((t-(t0+0.45))/0.15) if k<2 else eio((t-2.95)/0.15)
        if e_in<=0 or e_out>=1: continue
        f=F('OpenSans.ttf',118,'Bold'); c=Image.new('RGBA',(W,260),(0,0,0,0))
        ImageDraw.Draw(c).text((W/2,130),pal,font=f,fill=(255,255,255,255),anchor='mm')
        z=1.12-0.12*e_in+0.06*e_out; c=c.resize((round(W*z),round(260*z)),Image.LANCZOS)
        bl=6*(1-e_in)+4*e_out
        if bl>0.3: c=c.filter(ImageFilter.GaussianBlur(bl))
        c.putalpha(c.getchannel('A').point(lambda v:int(v*e_in*(1-e_out))))
        capas.append((c.crop(((c.width-W)//2,0,(c.width-W)//2+W,c.height)) if c.width>=W else c, None, ('pos',round(cy-c.height/2-(14*e_out)))))
    # --- NOVALIS: cada letra llega desde la cámara con volumen, se escalona y se asienta
    for j,(tex,lx,ly) in enumerate(LETRAS):
        q=(t-(3.25+0.06*j))/0.75
        if q<=0: continue
        p=eo(q,3); ov=1-p
        pos=(lx+(lx-W/2)*0.15*ov,ly-40*ov,-900*ov); ang=(0.30*ov,-0.45*ov,0)
        dep=30*ESC*(1-eio((t-(3.7+0.06*j))/0.45))
        sz=(tex.width/K,tex.height/K)
        capas.append(capa_objeto(lambda L_,tex=tex,pos=pos,sz=sz,ang=ang,dep=dep: objeto3d(L_,tex,pos,sz,ang,dep),12*ov**1.5,p))
    for c_ in capas:
        if c_[1] is not None: im.alpha_composite(c_[1])
    for c_ in capas:
        if len(c_)==3: im.alpha_composite(c_[0],(0,c_[2][1]))
        else: im.alpha_composite(c_[0])
    d=ImageDraw.Draw(im)
    # --- CLÍNICA DENTAL debajo de NOVALIS (sube desde una ranura)
    yb=round(LY+355*ESC+150)        # más separado del logo
    q=eo((t-3.95)/0.55,2)
    if q>0:
        f=F('OpenSans.ttf',62,'Bold'); txt='CLÍNICA DENTAL'; tr=14
        c=Image.new('RGBA',(W,140),(0,0,0,0)); dc=ImageDraw.Draw(c)
        ws=[dc.textlength(ch,font=f) for ch in txt]; tot=sum(ws)+tr*(len(txt)-1); x=W/2-tot/2; xi=x
        for ch,w in zip(txt,ws): dc.text((x,100),ch,font=f,fill=(255,255,255,255),anchor='ls'); x+=w+tr
        su=90; e=xi-su+(tot+2*su)*q; xx=np.arange(W)[None,:]
        m=Image.fromarray((np.repeat(np.clip((e-xx)/su,0,1),140,0)*255).astype(np.uint8))   # máscara con borde suave
        c.putalpha(ImageChops.multiply(c.getchannel('A'),m)); im.alpha_composite(c,(0,yb-100))
    # línea fina como máscara
    l=eo((t-4.25)/0.35,3)
    if l>0: d.rectangle([W/2-120,yb+48,W/2-120+240*l,yb+52],fill=(255,255,255,220))
    # --- pin 3D + "Bargas – Toledo" que sale deslizándose desde detrás del pin
    f2=F('OpenSans.ttf',66,'SemiBold'); txt2='Bargas – Toledo'; tw=d.textlength(txt2,font=f2)
    pw,ph=PIN.width/K,PIN.height/K; gap=26; tot=pw+gap+tw; x0=W/2-tot/2; yc=yb+185
    qp=(t-4.3)/0.55
    if qp>0:
        p=eo(qp,3); ov=1-p
        pos=(x0+pw/2,yc-60*ov,-500*ov); ang=(0.25*ov,-0.38-0.9*ov,0)   # se queda ligeramente girado: se ve su volumen
        cara=PIN.copy(); a=np.array(cara.getchannel('A'),float)
        yy,xx=np.mgrid[0:cara.height,0:cara.width]; g=np.clip(1-0.22*np.hypot(xx-cara.width*0.35,yy-cara.height*0.25)/cara.width,0.72,1)
        rgb=np.stack([g*255,g*255,g*255],-1).astype(np.uint8); cara=Image.fromarray(rgb).convert('RGBA'); cara.putalpha(Image.fromarray(a.astype(np.uint8)))
        lay,sh=capa_objeto(lambda L_: objeto3d(L_,PIN,pos,(pw,ph),ang,24,cara=cara),6*ov,p)
        im.alpha_composite(sh); im.alpha_composite(lay)
    qt=eo((t-4.55)/0.55,3)
    if qt>0:
        c=Image.new('RGBA',(W,140),(0,0,0,0)); dc=ImageDraw.Draw(c)
        tx=x0+pw+gap-(tw+gap)*(1-qt)
        dc.text((tx,70),txt2,font=f2,fill=(255,255,255,255),anchor='lm')
        m=Image.new('L',(W,140),0); ImageDraw.Draw(m).rectangle([x0+pw+gap*0.5,0,W,140],fill=255)   # máscara: nace detrás del pin
        c.putalpha(ImageChops.multiply(c.getchannel('A'),m)); im.alpha_composite(c,(0,round(yc-70)))
    # teléfono abajo: cifras en 3D (cada una llega desde la cámara, escalonada, y conserva su volumen)
    for j,(tex,dx_,dy_) in enumerate(CIFRAS):
        q=(t-(4.7+0.03*j))/0.55
        if q<=0: continue
        p=eo(q,3); ov=1-p
        pos=(dx_+(dx_-W/2)*0.2*ov,dy_+30*ov,-700*ov); ang=(0.25*ov,-0.35*ov,0)
        dep=16+26*ov
        sz=(tex.width/K,tex.height/K)
        lay,sh=capa_objeto(lambda L_,tex=tex,pos=pos,sz=sz,ang=ang,dep=dep: objeto3d(L_,tex,pos,sz,ang,dep,lado=(150,190,226)),10*ov**1.5,p)
        im.alpha_composite(sh); im.alpha_composite(lay)
    return im.convert('RGB')
CIAN=(69,172,224); CIAN_CL=(168,230,255)        # azules de la paleta Novalis (#45ACE0, #A8E6FF)
def J(s,v='Light'):
    f=ImageFont.truetype(R+'assets/fuentes/Jost.ttf',s); f.set_variation_by_name(v); return f
def texto_tracking(txt,f,tr,col=(255,255,255,255),alto=None):
    d=ImageDraw.Draw(Image.new('L',(1,1))); ws=[d.textlength(c,font=f) for c in txt]; tot=sum(ws)+tr*(len(txt)-1)
    asc,desc=f.getmetrics(); h=alto or asc+desc+20
    im=Image.new('RGBA',(int(tot)+40,h),(0,0,0,0)); dr=ImageDraw.Draw(im); x=20
    for c,w in zip(txt,ws): dr.text((x,10+asc),c,font=f,fill=col,anchor='ls'); x+=w+tr
    return im
def ventana(h,y0,y1,su=18):
    # máscara vertical con bordes suaves: visible entre y0 e y1
    y=np.arange(h)[:,None].astype(float); a=np.clip((y-y0)/su,0,1)*np.clip((y1-y)/su,0,1)
    return a
SLOT_W=420
def frame_d(t):
    im=BG.copy(); capas=[]
    sA=ESC*1.6; ap=eio((t-1.15)/0.45); cie=eio((t-3.05)/0.65)
    s=sA+(ESC-sA)*cie
    cx=W/2+(LX+CXL*ESC-W/2)*cie; cy=CY0+(LY+CYL*ESC-CY0)*cie
    junto=[-(78/2)*sA+10,(86/2)*sA-10]; abierto=[-(78/2)*sA-150,(86/2)*sA+150]; logo=[(CYS[0]-CYL)*ESC,(CYS[1]-CYL)*ESC]
    for g in (0,1):
        p=eo((t-0.05*g)/1.1,3); ov=1-p
        oy=junto[g]+(abierto[g]-junto[g])*ap; oy=oy+(logo[g]-oy)*cie
        pos=(cx,cy+oy,-1250*ov); ang=(0.30*ov*(1 if g==0 else -1),0.22*ov*(-1 if g==0 else 1),0.06*ov)
        dep=55*s*(1-eio((t-0.85)/0.35))
        tex=CORCH[g]; sz=(236*s*tex.width/(236*ESC*K*1.6),78*s*tex.height/(78*ESC*K*1.6))
        capas.append(capa_objeto(lambda L_,tex=tex,pos=pos,sz=sz,ang=ang,dep=dep: objeto3d(L_,tex,pos,sz,ang,dep),18*ov**1.5,p))
    for j,(tex,lx,ly) in enumerate(LETRAS):
        q=(t-(3.25+0.06*j))/0.75
        if q<=0: continue
        p=eo(q,3); ov=1-p
        pos=(lx+(lx-W/2)*0.15*ov,ly-40*ov,-900*ov); ang=(0.30*ov,-0.45*ov,0); dep=30*ESC*(1-eio((t-(3.7+0.06*j))/0.45))
        capas.append(capa_objeto(lambda L_,tex=tex,pos=pos,sz=(tex.width/K,tex.height/K),ang=ang,dep=dep: objeto3d(L_,tex,pos,sz,ang,dep),12*ov**1.5,p))
    for c_ in capas:
        if c_[1] is not None: im.alpha_composite(c_[1])
    for c_ in capas: im.alpha_composite(c_[0])
    # --- rendija de luz: línea finísima cian que se dibuja desde el centro al abrirse los corchetes
    hl=eo((t-1.2)/0.45,3)*(1-eio((t-1.45)/0.3))   # la rendija se apaga cuando sube la primera palabra
    if hl>0:
        L_=Image.new('RGBA',(W,40),(0,0,0,0)); a=np.zeros((40,W)); x=np.arange(W)
        half=SLOT_W*eo((t-1.2)/0.5,3)
        a[19:21,:]=np.clip((half-np.abs(x-W/2))/60,0,1)[None,:]*0.9
        rgb=np.zeros((40,W,3)); fx=np.clip(np.abs(x-W/2)/max(half,1),0,1)[None,:,None]
        rgb[:]=np.array(CIAN_CL)*(1-fx)+np.array(CIAN)*fx
        glow=Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
        A=np.maximum(a,np.array(glow)/255*0.6)*hl
        L_=Image.fromarray(np.dstack([rgb[0].repeat(40,0).reshape(40,W,3) if False else np.broadcast_to(rgb,(40,W,3)),A*255]).astype(np.uint8),'RGBA')
        im.alpha_composite(L_,(0,round(cy+(junto[0]+junto[1])/2+0-20+ 0)))
    # --- palabras: suben por la rendija con el tracking cerrándose; salen hacia arriba
    yc=round(cy+(junto[0]+junto[1])/2)
    for k,(pal,t0) in enumerate((('ODONTOLOGÍA',1.4),('EXCELENCIA',1.95),('CERCANÍA',2.5))):
        ti=eo((t-t0)/0.4,4); to=eio((t-(t0+0.42))/0.22) if k<2 else eio((t-2.95)/0.25)
        if ti<=0 or to>=1: continue
        tr=18+34*(1-ti)
        w=texto_tracking(pal,J(80,'Light'),tr); y=yc-w.height/2+70*(1-ti)-70*to
        a=np.array(w.getchannel('A'),float)*ventana(w.height,yc-y-62-0,yc-y+62)  # solo dentro de la rendija
        w.putalpha(Image.fromarray((a*(1-0.4*to)).astype(np.uint8)))
        im.alpha_composite(w,(round(W/2-w.width/2),round(y)))
    # --- brillo cian que recorre NOVALIS una vez
    g=(t-4.05)/0.7
    if 0<g<1:
        lay=Image.new('RGBA',(W,H),(0,0,0,0))
        for tex,lx,ly in LETRAS: tx=tex.resize((tex.width//K,tex.height//K),Image.LANCZOS); lay.alpha_composite(tx,(round(lx-tx.width/2),round(ly-tx.height/2)))
        x=np.arange(W)[None,:]; y=np.arange(H)[:,None]; c0=-300+(W+600)*eio(g)
        band=np.exp(-(((x+0.45*(y-LY))-c0)/55.0)**2)
        a=np.array(lay.getchannel('A'),float)/255*band*0.85
        sh=np.dstack([np.full((H,W),CIAN_CL[0]),np.full((H,W),CIAN_CL[1]),np.full((H,W),CIAN_CL[2]),a*255]).astype(np.uint8)
        im.alpha_composite(Image.fromarray(sh,'RGBA'))
    # --- bloque inferior: CLÍNICA DENTAL · línea cian · pin de trazo · BARGAS · TOLEDO · teléfono fino
    yb=round(LY+355*ESC+150)
    def sube(img,x,y,t0,dur=0.55,dist=46):
        q=eo((t-t0)/dur,4)
        if q<=0: return
        yy=y+dist*(1-q); a=np.array(img.getchannel('A'),float)*ventana(img.height,y-yy-6,y-yy+img.height-4,8)
        img=img.copy(); img.putalpha(Image.fromarray((a*q).astype(np.uint8))); im.alpha_composite(img,(round(x),round(yy)))
    cd=texto_tracking('CLÍNICA DENTAL',J(50,'Regular'),22); sube(cd,W/2-cd.width/2,yb-cd.height/2,3.95)
    l=eo((t-4.2)/0.5,3)
    if l>0:
        d=ImageDraw.Draw(im); half=60*l
        d.rectangle([W/2-half,yb+58,W/2+half,yb+60],fill=CIAN_CL+(255,))
    # pin de trazo fino en cian
    pin=Image.new('RGBA',(60*4,80*4),(0,0,0,0)); dp=ImageDraw.Draw(pin)
    dp.ellipse([20,10,220,210],outline=CIAN_CL+(255,),width=16); dp.polygon([(48,170),(192,170),(120,300)],fill=(0,0,0,0))
    dp.line([(52,175),(120,300),(188,175)],fill=CIAN_CL+(255,),width=16,joint='curve'); dp.ellipse([92,82,148,138],fill=CIAN_CL+(255,))
    pin=pin.resize((44,58),Image.LANCZOS)
    bt=texto_tracking('BARGAS · TOLEDO',J(46,'Light'),14)
    tot=pin.width+22+bt.width-40; x0=W/2-tot/2; yl=yb+150
    sube(pin,x0,yl-pin.height/2,4.35); sube(bt,x0+pin.width+22-20,yl-bt.height/2,4.45)
    tel=texto_tracking('681 366 800',J(118,'Light'),10)
    # cifras: cada una sube por su propia rendija, escalonadas
    asc,_=J(118,'Light').getmetrics(); f=J(118,'Light'); d2=ImageDraw.Draw(Image.new('L',(1,1)))
    ws=[d2.textlength(c,font=f) for c in '681 366 800']; xx=W/2-(sum(ws)+10*10)/2; yt=1400
    for k,(c,w) in enumerate(zip('681 366 800',ws)):
        if c!=' ':
            g_=Image.new('RGBA',(int(w)+10,190),(0,0,0,0)); ImageDraw.Draw(g_).text((5,160),c,font=f,fill=(255,255,255,255),anchor='ls')
            sube(g_,xx-5,yt,4.6+0.035*k,0.5,90)
        xx+=w+10
    # push-in de cámara lento en todo el final
    z=1+0.035*eio(t/5.6)
    if z>1.0005:
        big=im.resize((round(W*z),round(H*z)),Image.BICUBIC); x0=(big.width-W)//2; y0=(big.height-H)//2; im=big.crop((x0,y0,x0+W,y0+H))
    return im
def frame_mb(t,n=5,dt=1/30):
    # desenfoque de movimiento real: media de subfotogramas dentro del obturador (180°)
    acc=None
    for i in range(n):
        a=np.array(frame_d(t+dt*0.5*(i/(n-1)-0.5)).convert('RGB'),float); acc=a if acc is None else acc+a
    return Image.fromarray((acc/n).round().astype(np.uint8))

FPS, DUR = 30, 5.6
N = round(FPS * DUR)
def _r(i): frame_mb(i / FPS).save(O + 'fr/f%03d.png' % i)
if __name__ == '__main__':
    if '--ver' in sys.argv:
        os.makedirs(O + 'prev', exist_ok=True)
        for t in map(float, sys.argv[sys.argv.index('--ver') + 1:]): frame_mb(t).save(O + 'prev/e_%.2f.png' % t)
        sys.exit()
    from multiprocessing import Pool
    os.makedirs(O + 'fr', exist_ok=True)
    with Pool(os.cpu_count()) as p: p.map(_r, range(N), chunksize=4)
    tmp = O + 'tmp.mp4'; out = O + 'final-novalis-esencia.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', O + 'fr/f%03d.png', '-frames:v', str(N), '-vf',
        'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-profile:v', 'high', '-color_primaries', 'bt709',
        '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', tmp], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-c', 'copy', '-color_primaries', 'unknown', '-color_trc', 'unknown',
        '-colorspace', 'unknown', '-movflags', '+faststart', out], check=True)   # sin átomo colr
    os.remove(tmp); print('listo', out)
