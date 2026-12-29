"""Tileable 3D noise for the dust, 128^3 as a 16x8 sheet: R billows (cell noise), G finer billows, B soft clouds, A fine grain. Plain Python, not Unreal -> Saved/import/T_noise3d.png"""
import numpy as np; from PIL import Image; from scipy.spatial import cKDTree
N=128; R=np.random.default_rng(7); g=np.stack(np.meshgrid(*[np.arange(N)/N]*3,indexing="ij"),-1).reshape(-1,3).astype(np.float32)
def worley(c):
    p=(np.stack(np.meshgrid(*[np.arange(c)]*3,indexing="ij"),-1).reshape(-1,3)+R.random((c**3,3)))/c; d,_=cKDTree(p,boxsize=1.0).query(g,workers=8); return 1-np.clip(d*c/1.05,0,1).reshape(N,N,N)
def soft(b):
    f=np.fft.fftn(R.standard_normal((N,)*3)); k=np.fft.fftfreq(N)*N; r=np.sqrt(sum(q**2 for q in np.meshgrid(k,k,k,indexing="ij"))); r[0,0,0]=1; x=np.real(np.fft.ifftn(f*r**-b*(r>=2)*(r<48))); return x
def norm(x): a,b=np.percentile(x,(.5,99.5)); return np.clip((x-a)/(b-a),0,1)
ch=[norm(worley(4)*.62+worley(8)*.26+worley(16)*.12),norm(worley(10)*.6+worley(20)*.28+worley(40)*.12),norm(soft(2.6)),norm(soft(1.6))]
S=np.zeros((8*N,16*N,4),np.uint8)
for z in range(N): S[z//16*N:(z//16+1)*N,z%16*N:(z%16+1)*N]=np.stack([c[:,:,z] for c in ch],-1)*255
Image.fromarray(S,"RGBA").save("D:/AI/Blender-Shorts/unreal/Saved/import/T_noise3d.png"); print("ok")
