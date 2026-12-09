import cv2,numpy as np,sys
f=sys.argv[1]
im=cv2.imread(f+'_rec.png').astype(np.float32);b,g,r=cv2.split(im)
d=r-b;base=np.median(d)
G=cv2.GaussianBlur(np.clip(d-base-4,0,None),(0,0),3)
o=np.clip(b-0.4*G,0,255)
M=(G>6).astype(np.uint8);M=cv2.dilate(M,np.ones((25,25),np.uint8))
Ms=cv2.GaussianBlur(M.astype(np.float32),(0,0),12)
# no tocar el metal (muy brillante, detalles reales)
L=cv2.GaussianBlur(o,(0,0),30)
w=(1-M).astype(np.float32)
Lout=cv2.GaussianBlur(o*w,(0,0),60)/np.maximum(cv2.GaussianBlur(w,(0,0),60),1e-3)
corr=(L-Lout)*Ms
o2=np.clip(o-np.clip(corr,-10,60),0,255)
# tono azulado tipo radiografía (como en pantalla)
n=o2/255.0
rgb=np.dstack([n*235+8, n*240+12, n*245+20]).clip(0,255)
cv2.imwrite(f+'_limpia.png',cv2.cvtColor(rgb.astype(np.uint8),cv2.COLOR_RGB2BGR))
cv2.imwrite('chk_'+f+'_limpia.png',cv2.resize(rgb[...,::-1].astype(np.uint8),(o.shape[1]//2,o.shape[0]//2)))
