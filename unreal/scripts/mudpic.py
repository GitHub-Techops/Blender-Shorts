import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as g
N=512; y,x=np.mgrid[:N,:N]/N-.5; r=np.hypot(x,y); a=np.arctan2(y,x); R=np.random.default_rng(3); e=sum(R.uniform(.3,1)/k**.55*np.sin(k*a+R.uniform(0,6.3)) for k in range(2,26)); h=np.clip((.24+.040*e-r)*16,0,1)
for _ in range(34):
    t=R.uniform(0,6.3); d=R.uniform(.27,.46); s=R.uniform(.006,.024); h=np.maximum(h,np.clip((s-np.hypot(x-d*np.cos(t),y-d*np.sin(t)))*70,0,1))
al=g(h,1.6); H=g(h,9)*.8+g(R.random((N,N)),5)*1.6+al*.4; gy,gx=np.gradient(H); c=lambda q:np.clip(.5-q*14,0,1); im=np.stack([np.clip((H-H.min())/(H.max()-H.min()),0,1),c(gx),c(gy),np.clip(al*1.15,0,1)],-1); Image.fromarray((im*255).astype(np.uint8),"RGBA").save("D:/AI/Blender-Shorts/unreal/Saved/import/T_mud.png")
