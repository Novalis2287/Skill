import cv2,numpy as np,sys
IN=sys.argv[1] if len(sys.argv)>1 else 'src/cara.jpg';NAME=sys.argv[2] if len(sys.argv)>2 else 'paz_cara';YC=int(sys.argv[3]) if len(sys.argv)>3 else 1990;SIDE=int(sys.argv[4]) if len(sys.argv)>4 else 1450
im=cv2.imread(IN,cv2.IMREAD_COLOR).astype(np.float32)
H,W=im.shape[:2]
PROT=[int(v) for v in sys.argv[5].split(',')] if len(sys.argv)>5 else None
mn=im.min(2);mx=im.max(2)
bgish=((mn>182)&(mx-mn<34)).astype(np.uint8)
n,lab,stt,cen=cv2.connectedComponentsWithStats(bgish)
border=set(np.unique(np.concatenate([lab[0],lab[:SIDE,0],lab[:SIDE,-1]])))-{0}
extra={i for i in range(1,n) if stt[i,4]>1500 and cen[i,1]<YC-90}
bg=np.isin(lab,list(border|extra)).astype(np.uint8)
pw=((mn>236)&(mx-mn<14)).astype(np.uint8)
n3,l3,s3,c3=cv2.connectedComponentsWithStats(pw)
keep=[i for i in range(1,n3) if s3[i,4]>300 and c3[i,1]<YC]
bg=np.maximum(bg,np.isin(l3,keep).astype(np.uint8))
bg=cv2.morphologyEx(bg,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
sat=mx-mn
neu=(((sat<24)&(mn>110))|(bg>0)).astype(np.uint8)
neu[YC:]=0;neu=np.maximum(neu,bg)
n4,l4=cv2.connectedComponents(neu)
ids=set(np.unique(l4[bg>0]))-{0}
bg=np.isin(l4,list(ids)).astype(np.uint8)
bg=cv2.morphologyEx(bg,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
if PROT:
    x0_,y0_,x1_,y1_=PROT;bg[y0_:y1_,x0_:x1_]=0
fg=1-bg
n2,l2,st,_=cv2.connectedComponentsWithStats(fg);fg=(l2==1+np.argmax(st[1:,4])).astype(np.uint8)
# núcleo seguro (erosionado) y zona segura de fondo
din=cv2.distanceTransform(fg,cv2.DIST_L2,5)
dout=cv2.distanceTransform(1-fg,cv2.DIST_L2,5)
core=(din>14).astype(np.float32)
bgsafe=(dout>70).astype(np.float32)
# color de fondo local (estimado solo con fondo seguro)
def nblur(x,w,s):
    num=cv2.GaussianBlur(x*w[...,None],(0,0),s);den=cv2.GaussianBlur(w,(0,0),s)[...,None];return num,den
Bc=None
for s in (30,80,200):
    num,den=nblur(im,bgsafe,s);est=num/np.maximum(den,1e-4)
    Bc=est if Bc is None else np.where(den<0.01,est,Bc)
# color de primer plano local (estimado del núcleo)
Fc=None
for s in (10,25,60):
    num,den=nblur(im,core,s);est=num/np.maximum(den,1e-4)
    Fc=est if Fc is None else np.where(den<0.02,est,Fc)
# matte por diferencia con el fondo
Fs=Fc.max(2)-Fc.min(2)
a=np.clip((sat-16)/np.maximum(Fs-16,12),0,1)
a=cv2.GaussianBlur(a.astype(np.float32),(0,0),1.0)
# suaviza ruido de fondo: por debajo de 0.08 = fondo
a=np.clip((a-0.06)/0.9,0,1)
band=((din<=14)&(fg>0))|((dout<=70)&(fg==0))
alpha=np.where(core>0,1.0,0.0)
alpha=np.where(band,a,alpha)
alpha=np.maximum(alpha,cv2.GaussianBlur(core,(0,0),3))  # sin huecos dentro
# zona inferior (camisa): recorte suave clásico
low=np.zeros((H,W),np.float32);low[YC-140:]=1;low=cv2.GaussianBlur(low,(0,0),40)
old=cv2.GaussianBlur(np.clip((din-3)/7,0,1)*(fg>0),(0,0),2)
alpha=alpha*(1-low)+old*low
alpha=alpha.astype(np.float32)
# quitar motas sueltas
m=(alpha>0.25).astype(np.uint8);nn,ll,ss,_=cv2.connectedComponentsWithStats(m)
small=np.isin(ll,[i for i in range(1,nn) if ss[i,4]<1500]);alpha[small]=0
# borde suave: desenfoque + curva, retraído ~2 px
alpha=cv2.GaussianBlur(alpha,(0,0),2.6)
alpha=np.clip((alpha-0.18)/0.64,0,1);alpha=alpha*alpha*(3-2*alpha)
alpha=np.maximum(alpha,core*0)
# descontaminar color: quitar el blanco del fondo de los mechones
A=np.maximum(alpha,0.02)[...,None]
F=(im-(1-A)*Bc)/A
w=np.clip((alpha-0.55)/0.4,0,1)[...,None]
F=F*w+Fc*(1-w)
F=np.clip(F,0,255)
src=np.where(core[...,None]>0,im,F)
# tonificar la franja exterior grisácea (restos del fondo antiguo) con el color del pelo cercano
dfg=cv2.distanceTransform((alpha>0.5).astype(np.uint8),cv2.DIST_L2,5)
deep=((dfg>30)&(sat>38)).astype(np.float32)
Fd=None
for s_ in (12,30,70):
    num,den=nblur(im,deep,s_);est=num/np.maximum(den,1e-4)
    Fd=est if Fd is None else np.where(den<0.02,est,Fd)
ss=src.max(2)-src.min(2)
lum0=src.mean(2);lumd0=Fd.mean(2)
nw=np.maximum(np.clip((55-ss)/30,0,1),np.clip((lum0-lumd0-15)/45,0,1))*np.clip((48-dfg)/34,0,1)
nw[YC-140:]=0
nw=cv2.GaussianBlur(nw.astype(np.float32),(0,0),2)[...,None]
# conserva la luminancia de la hebra, cambia solo el tono
lum=src.mean(2,keepdims=True);lumd=Fd.mean(2,keepdims=True)
tint=Fd*np.clip(lum/np.maximum(lumd,1),0.6,1.08)
src=src*(1-nw)+tint*nw
dk=((lum0<0.6*lumd0)&(dfg<28)&(ss<50)).astype(np.float32);dk[YC-140:]=0
dk=cv2.dilate(dk,np.ones((5,5),np.uint8))
alpha=alpha*(1-cv2.GaussianBlur(dk,(0,0),2.5).clip(0,1))
alpha=np.clip(alpha,0,1)
dA=cv2.distanceTransform((alpha>0.4).astype(np.uint8),cv2.DIST_L2,5)
L=src.mean(2)
S2=src.max(2)-src.min(2)
dark=((L<80)&(S2<28)&(dA<16)&(alpha>0.05)).astype(np.float32);dark[YC-140:]=0
dark=cv2.dilate(dark,np.ones((7,7),np.uint8))
alpha=alpha*(1-cv2.GaussianBlur(dark,(0,0),2.0).clip(0,1))
alpha=cv2.GaussianBlur(alpha.astype(np.float32),(0,0),1.6)
yy=np.arange(H)[:,None];alpha=alpha*np.clip((H-40-yy)/330,0,1)**1.5
rgba=np.dstack([src[...,2],src[...,1],src[...,0],alpha*255]).clip(0,255).astype(np.uint8)
cv2.imwrite(NAME+'_rgba.png',cv2.cvtColor(rgba,cv2.COLOR_RGBA2BGRA))
sh=cv2.GaussianBlur(alpha,(0,0),18)*0.28
top=np.array([104,140,178],np.float32);bot=np.array([86,120,160],np.float32)
t=np.linspace(0,1,H)[:,None,None];bgc=np.broadcast_to(top*(1-t)+bot*t,(H,W,3)).copy()*(1-sh[...,None])
rgb=src[...,::-1];out=rgb*alpha[...,None]+bgc*(1-alpha[...,None])
cv2.imwrite(NAME+'_azul.png',cv2.cvtColor(out.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2BGR))
