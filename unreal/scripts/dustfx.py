"""Rolling dust wall, dust fog and storm cloud, computed for every pixel of the finished picture (one post-process material, before the lens blur).
make() once (ue.sh -r dustfx.py). Values live in /Game/Street/MPC_Dust and can be animated: track(q, [(frame, {name: value})])."""
import sys; sys.path.insert(0, r"D:/AI/Blender-Shorts/unreal/scripts")
import unreal, mh
A = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary; D = "/Game/Street"; MAT, MPC = D + "/M_DustPP", D + "/MPC_Dust"
# Front: x of the wall's foot (dust lies on the +x side, rolls to -x); Rad: how curved it is; Height; Dens: 1/cm; Edge: softness; Depth: how far light gets in; Warm: orange light outside; Lum: brightness; Wild: size of the big billows
S = dict(T=0, Front=1e6, Rad=4e5, CenY=0, Height=42000, Dens=.0022, Depth=2600, Warm=0, Lum=1, Wild=1, SkyDist=60000, Haze=0, Storm=0, Down=0, Flash=0, Gloom=1, Far=1, StormX=800000, HandX=0, HandK=0)
CODE = r"""
struct F{
 Texture3D N; SamplerState S; float T,Front,Rad,CenY,Height,Wild,Storm,Down,StormX;
 float4 n(float3 p){return N.SampleLevel(S,p,0);}
 float inside(float3 p){float2 c=float2(Front+Rad,CenY);return Rad-length(p.xy-c);}
 float wall(float3 p,float d,bool fine){            // 0..1
  if(d<-16000*Wild||p.z>Height*1.35)return 0;
  float3 q=float3(p.x-Front,p.y,p.z); float w=Wild; float zz=saturate(p.z/Height);
  float a=n(float3(q.x-T*500,q.y,q.z-T*900)/(26000*w)).r, b=n(float3(q.x-T*420,q.y+7000,q.z-T*620)/(7600*w)).g;
  float s=d-zz*zz*9000*w+(a-.62)*15000*w*saturate(.25+zz*2.2)+(b-.5)*4200*w*saturate(.35+zz*3);
  float top=(Height*(.80+.32*n(float3(q.x*.3,p.y,0)/90000).b)-p.z)*.55+(a-.5)*9000*w; s=min(s,top);
  if(fine){s+=(n(float3(q.x-T*260,q.y,q.z-T*330)/(1900*w)).g-.5)*1500*w; s+=(n(float3(q.x-T*120,q.y,q.z-T*140)/460).g-.5)*330;}
  return smoothstep(0,900*w,s);}
 float gust(float3 p,float d){                      // thin dust that runs ahead over the ground
  float k=smoothstep(-5200,200,d)*exp(-max(p.z,0)/170); if(k<.004)return 0; float a=n(float3(p.x+T*1500,p.y,p.z*2.2)/2300).b; return k*smoothstep(.42,.85,a);}
 float cloud(float3 p,bool fine){                   // thunderstorm: flat base, tower, anvil
  float3 q=p-float3(StormX,0,0); float z=q.z; if(z<95000||z>590000)return 0; float an=smoothstep(370000,470000,z); q.y-=an*110000; float r=length(q.xy*float2(1,lerp(.92,.62,an)));
  float R=lerp(265000,190000,smoothstep(130000,300000,z)); R=lerp(R,300000,an*smoothstep(590000,500000,z));
  float a=n(float3(q.xy,z-T*2600)/260000).r,b=n(float3(q.xy,z-T*2000)/74000).g; float s=R-r+(a-.55)*150000+(b-.5)*46000; if(fine)s+=(n(float3(q.xy,z-T*1200)/19000).g-.5)*17000;
  s=min(s,(z-128000)*1.0+(b-.5)*34000+(a-.5)*30000); return smoothstep(0,11000,s);}
 float cold(float3 p){                              // the cold air that falls out of it
  float3 q=p-float3(StormX,0,0); float tip=lerp(150000,0,saturate(Down)); if(p.z>165000||p.z<tip-2500)return 0; float r=length(q.xy); float R=62000+34000*exp(-p.z/9000)*saturate(Down*2-1);
  float a=n(float3(q.xy/52000,(p.z+T*62000)/330000)).g,b=n(float3(q.xy/21000,(p.z+T*90000)/210000)).g; float e=(a-.5)*52000; return smoothstep(0,34000,R-r+e)*smoothstep(tip-2500,tip+26000,p.z+e*.5)*smoothstep(.25,.75,b*.6+a*.4);}
};
F f; f.N=Tex; f.S=TexSampler; f.T=T; f.Front=Front; f.Rad=Rad; f.CenY=CenY; f.Height=Height; f.Wild=Wild; f.Storm=Storm; f.Down=Down; f.StormX=StormX;
float3 ro=Cam, rd=-normalize(CamV); float len=distance(WP,Cam); if(len>SkyDist)len=9e6*Far;
float z0=Depth0.r; if(z0<900){float zm=z0; float2 uv0=GetDefaultSceneTextureUV(Parameters,1); [loop] for(int n0=0;n0<8;n0++){float a0=n0*.7854; zm=max(zm,SceneTextureLookup(uv0+float2(cos(a0),sin(a0))*2.2*View.BufferSizeAndInvSize.zw*View.ViewSizeAndInvSize.x/1080,1,false).r);} if(zm>z0*1.6)len*=zm/z0;}   // hair edges take the dust behind them: no bright outline
float j=InterleavedGradientNoise(Parameters.SvPosition.xy,View.StateFrameIndexMod8); float3 L=normalize(float3(-.90,.19,.39));
float3 scene=Scene.rgb;
float3 tan1=float3(.375,.195,.080),sunC=float3(1,.86,.66),amb=float3(.30,.33,.38);
// light that still reaches a surface inside the dust, and the orange light in front of it
float dS=f.inside(ro+rd*min(len,60000)); float inl=len<8e6?smoothstep(-400,300,dS)*Gloom:0; float reach=exp(-max(dS,0)/Depth);
float3 inC=lerp(float3(.20,.095,.040),float3(1.0,.60,.28),reach); scene*=lerp(float3(1,1,1),inC,inl); scene*=lerp(float3(1,1,1),float3(1.0,.60,.27),Warm);
float3 col=0; float tr=1;
if(Storm>.5){                                       // far first: cloud and falling air, then the wall in front of it
 float t0=max(0,StormX-ro.x-380000), t1=min(len,StormX-ro.x+300000); float ds=(t1-t0)/90; float t=t0+ds*j;
 t=t0; [loop] for(int i=0;i<90&&tr>.01&&t<t1;i++,t+=ds){float3 p=ro+rd*(t+ds*j); if(p.z<0)break;
  float c=f.cloud(p,true),k=f.cold(p);
  if(c>.003){float o=0,s=9000*(.6+.8*j); [loop] for(int m=0;m<5;m++){o+=f.cloud(p+L*s,m<2)*s; s*=1.9;} float lit=exp(-o*.000028)*.86+exp(-o*.000006)*.14; float h=saturate((p.z-130000)/330000); lit*=lerp(.05,1,smoothstep(150000,420000,p.z));
   float3 e=float3(1.0,.72,.48)*.62*lit*lerp(.55,1.1,smoothstep(.2,.75,f.n(float3((p.xy-float2(StormX,0)),p.z-T*2000)/61000).g))+lerp(float3(.020,.026,.038),float3(.09,.12,.18),h); float3 fl=p-float3(StormX-190000,-50000,210000); e+=Flash*float3(.8,.85,1.2)*2.6*exp(-dot(fl,fl)/(6e9)); float a=1-exp(-c*ds*.00016); col+=tr*a*e*Lum; tr*=1-a;}
  if(k>.003){float a=(1-exp(-k*ds*.000022))*.80; col+=tr*a*float3(.09,.34,.80)*.50*Lum; tr*=1-a;}}
}
if(Storm>.5&&len>1e6)scene*=float3(.42,.46,.55); float3 far=scene*tr+col; col=0; tr=1;
{                                                    // the wall
 float2 c=float2(Front+Rad,CenY); float2 oc=ro.xy-c; float RR=Rad+16500*Wild; float A_=max(dot(rd.xy,rd.xy),1e-6),B_=dot(oc,rd.xy),C_=dot(oc,oc)-RR*RR; float dis=B_*B_-A_*C_;
 float t0=0; bool hit=true; if(C_>0){hit=dis>0&&B_<0; t0=hit?(-B_-sqrt(max(dis,0)))/A_:0;}
 float tg=max(0,(-5200-f.inside(ro))/max(1e-4,rd.x)); 
 if(hit&&t0<len){ float ds=max(14,t0*.010); float t=t0; float grow=1.05; float cap=max(260*Wild,t0*.010); float st0=ds; if(HandK>0)cap=9;
  [loop] for(int i=0;i<170&&tr>.012&&t<len;i++){ float tt=t+ds*j; if(tt>len)break; float3 p=ro+rd*tt; if(p.z>Height*1.35&&rd.z>0)break; if(p.z<-3000)break; float st=min(ds,len-t);
   float d=f.inside(p); float w=f.wall(p,d,ds<2600); float g=f.gust(p,d)*.28*(1-w); float dn=(w+g);
   if(dn>.002){ float big=saturate(d/600); float dd=dn*Dens; float grain=.72+.56*f.n(p/310+float3(T*.32,0,-T*.1)).b; dd*=lerp(1,grain,saturate(1-tt/5000)); dd*=1+HandK*smoothstep(0,26,HandX-p.x);
    float o=0,s=700*Wild*(.7+.6*j); [loop] for(int m=0;m<4;m++){float3 q=p+L*s;o+=f.wall(q,f.inside(q),false)*s;s*=2.3;} o*=.0022/Wild;
    float lit=exp(-o)*.86+exp(-o*.22)*.14; float deep=exp(-max(d-300,0)/Depth);
    float cv=f.n(float3(p.x-Front-T*420,p.y+7000,p.z-T*620)/(7600*Wild)).g, cb=f.n(float3(p.x-Front-T*500,p.y,p.z-T*900)/(26000*Wild)).r; float ao=lerp(.16,1.2,smoothstep(.12,.8,cv))*lerp(.42,1.15,smoothstep(.2,.85,cb)); float3 out1=tan1*(sunC*.88*lit*ao+amb*ao*(.22+.45*saturate(p.z/Height+.2))); float3 in1=lerp(float3(.070,.032,.013),float3(.46,.215,.078),deep);
    float cl=saturate(1-t0/2500)*saturate(d/300); float3 e=lerp(out1,in1,cl)*Lum;
    float a=1-exp(-dd*st); col+=tr*a*e; tr*=1-a; }
   t+=ds; bool empty=dn<=.002; st0=min(st0*grow,cap); ds=empty?min(st0*3.2,cap*3.2):st0; }
 }
 // gusts between the camera and the wall
 if(tr>.02&&len>50&&Haze>0){ float te=min(len,hit?max(t0,1):6000); float ds2=min(te,9000)/22; float t=ds2*j; [loop] for(int i=0;i<22;i++,t+=ds2){float3 p=ro+rd*t; if(p.z<-50)break; float g=f.gust(p,f.inside(p)); if(g>.003){float a=(1-exp(-g*Dens*.5*Haze*ds2)); col+=0; far=lerp(far,tan1*(sunC*1.5+amb*.6)*Lum,a);}}}
}
return far*tr+col;
"""
def make():
    T = unreal.AssetToolsHelpers.get_asset_tools(); C = unreal.TextureCompressionSettings
    for p in (MAT, MPC): A.does_asset_exist(p) and A.delete_asset(p)
    if not A.does_asset_exist(D + "/tex/VT_noise"):
        t = unreal.AssetImportTask(); t.filename = "D:/AI/Blender-Shorts/unreal/Saved/import/T_noise3d.png"; t.destination_path = D + "/tex"; t.automated = True; t.save = True; t.replace_existing = True; T.import_asset_tasks([t]); x = unreal.load_asset(D + "/tex/T_noise3d")
        for a, b in dict(srgb=False, compression_settings=C.TC_VECTOR_DISPLACEMENTMAP, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS).items(): x.set_editor_property(a, b)
        A.save_loaded_asset(x); f = unreal.VolumeTextureFactory(); v = T.create_asset("VT_noise", D + "/tex", unreal.VolumeTexture, f)
        for a, b in dict(source2d_texture=x, source2d_tile_size_x=128, source2d_tile_size_y=128, srgb=False, compression_settings=C.TC_VECTOR_DISPLACEMENTMAP).items(): v.set_editor_property(a, b)
        A.save_loaded_asset(v)
    pc = T.create_asset("MPC_Dust", D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); L = []
    for n, v in S.items(): q = unreal.CollectionScalarParameter(); q.set_editor_property("parameter_name", n); q.set_editor_property("default_value", float(v)); L.append(q)
    pc.set_editor_property("scalar_parameters", L); A.save_loaded_asset(pc)
    m = T.create_asset("M_DustPP", D, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS); m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    def ex(cls, **k): e = ML.create_material_expression(m, cls); [e.set_editor_property(a, b) for a, b in k.items()]; return e
    def cut(e): t = ex(unreal.MaterialExpressionTruncateLWC); ML.connect_material_expressions(e, "", t, ""); return t
    I = dict(Depth0=ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH), Scene=ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), WP=cut(ex(unreal.MaterialExpressionWorldPosition)), Cam=cut(ex(unreal.MaterialExpressionCameraPositionWS)), CamV=ex(unreal.MaterialExpressionCameraVectorWS), Tex=ex(unreal.MaterialExpressionTextureObject, texture=unreal.load_asset(D + "/tex/VT_noise"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR))
    for n in S: I[n] = ex(unreal.MaterialExpressionCollectionParameter, collection=pc, parameter_name=n)
    cu = ex(unreal.MaterialExpressionCustom, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code=CODE); ins = []
    for n in I: i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    cu.set_editor_property("inputs", ins); bad = [n for n, e in I.items() if not ML.connect_material_expressions(e, "Color" if n in ("Scene", "Depth0") else "", cu, n)]
    ML.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); ML.recompile_material(m); A.save_loaded_asset(m); mh.log("dust material", "not wired:", bad, ML.get_statistics(m).num_pixel_shader_instructions)
def put(k):
    """on a cine camera component"""
    pp = k.post_process_settings; w = unreal.WeightedBlendables(); w.array = [unreal.WeightedBlendable(1.0, unreal.load_asset(MAT))]; pp.set_editor_property("weighted_blendables", w); k.post_process_settings = pp
def track(q, ks, n):
    """ks = [(frame, {name: value})]; T runs with the film unless given"""
    t = q.add_track(unreal.MovieSceneMaterialParameterCollectionTrack); t.set_editor_property("mpc", unreal.load_asset(MPC)); s = t.add_section(); s.set_range(-60, n + 24); r = q.get_tick_resolution(); k = r.numerator / r.denominator / 24
    for f, d in ks: [s.add_scalar_parameter_key(a, unreal.FrameNumber(int(f * k)), float(v)) for a, v in d.items()]
if __name__ == "__main__" and "dustfx" in sys.argv[0].lower() + unreal.SystemLibrary.get_command_line().lower().split("-execcmds")[-1][:120]:
    try: make()
    except Exception:
        import traceback; unreal.log_error(traceback.format_exc())
    finally: unreal.SystemLibrary.quit_editor()
