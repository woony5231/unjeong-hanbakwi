# MakeHuman(CC0) 인체 데이터를 게임용으로 변환해 index.html의 humanData에 넣을 JSON을 만듭니다.
# 준비: pip install numpy scipy trimesh fast-simplification scikit-image
# 사용: python3 tools/build_humans.py <makehuman 저장소>/makehuman/data human.json
import json,sys,base64,numpy as np,trimesh,fast_simplification as fs
from scipy.spatial import cKDTree
from skimage import measure
D=sys.argv[1]; OUT=sys.argv[2]
V=[];F=[];G=[];g=''
for l in open(D+'/3dobjs/base.obj'):
    if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('g '):g=l.split()[1]
    elif l.startswith('f '):
        i=[int(t.split('/')[0])-1 for t in l.split()[1:]]
        for k in range(1,len(i)-1):F.append([i[0],i[k],i[k+1]]);G.append(g)
V=np.array(V);F=np.array(F);G=np.array(G)
def tgt(n):
    d=np.zeros_like(V)
    for l in open(D+'/targets/macrodetails/'+n+'.target'):
        if l[0]=='#' or not l.strip():continue
        a=l.split();d[int(a[0])]+=[float(x) for x in a[1:4]]
    return d
W=json.load(open(D+'/rigs/default_weights.mhw'))['weights'];SK=json.load(open(D+'/rigs/default.mhskel'))
B=['hips','chest','head','armL','foreL','armR','foreR','thighL','shinL','footL','thighR','shinR','footR']
def bmap(b):
    # 게임의 L = x<0 = MakeHuman .R
    s='L' if b.endswith('.R') else 'R'; n=b.split('.')[0]
    if n.startswith(('shoulder','upperarm')):return 'arm'+s
    if n.startswith(('lowerarm','wrist','finger','metacarpal')):return 'fore'+s
    if n.startswith('upperleg'):return 'thigh'+s
    if n.startswith('lowerleg'):return 'shin'+s
    if n.startswith(('foot','toe')):return 'foot'+s
    if n in('spine03','spine02','spine01','clavicle','breast'):return 'chest'
    if n in('spine04','spine05','root','pelvis'):return 'hips'
    return 'head'
w=np.zeros((len(V),13));hand=np.zeros(len(V))
for b,l in W.items():
    c=B.index(bmap(b));h=b.startswith(('wrist','finger','metacarpal'))
    for i,x in l:
        w[i,c]+=x
        if h:hand[i]+=x
w/=np.maximum(w.sum(1,keepdims=True),1e-9)
def rotv(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def normals(v,f):return trimesh.Trimesh(v,f,process=False).vertex_normals.copy()
def smooth(v,f,n,lam=.5):
    m=trimesh.Trimesh(v,f,process=False);e=m.edges_unique;v=v.copy()
    d=np.bincount(e.ravel(),minlength=len(v)).astype(float)
    for _ in range(n):
        s=np.zeros_like(v);np.add.at(s,e[:,0],v[e[:,1]]);np.add.at(s,e[:,1],v[e[:,0]])
        k=d>0;v[k]+=lam*(s[k]/d[k,None]-v[k])
    return v
def sub(v,f,extra):
    u,i=np.unique(f,return_inverse=True);return v[u],i.reshape(-1,3),[x[u] for x in extra]
def deci(v,f,n):
    if len(f)<=n:return v,f
    a,b=fs.simplify(v.astype(np.float32),f.astype(np.int32),target_count=int(n),agg=4);return a.astype(float),b
def make(sex,age,hts,height,skirt=False,lod=1.0,slim='averageweight'):
    v=V+tgt(f'asian-{sex}-{age}')+tgt(f'universal-{sex}-{age}-averagemuscle-{slim}')
    j=lambda n:v[SK['joints'][n]].mean(0)
    J={}
    def bone(n,b):J[n]=j(SK['bones'][b]['head'])
    bone('hips','spine05');bone('chest','spine03');bone('head','neck01')
    for s,m in(('L','R'),('R','L')):
        bone('arm'+s,'upperarm01.'+m);bone('fore'+s,'lowerarm01.'+m);bone('wrist'+s,'wrist.'+m)
        bone('thigh'+s,'upperleg01.'+m);bone('shin'+s,'lowerleg01.'+m);bone('foot'+s,'foot.'+m)
    # 팔을 내린 자세로
    x=v.copy();new=v*(w[:,[0,1,2]].sum(1))[:,None]
    for s,sg in(('L',-1),('R',1)):
        a,b,c=J['arm'+s],J['fore'+s],J['wrist'+s]
        R1=rotv(b-a,np.array([sg*.13,-1,-.02]));b2=a+R1@(b-a)
        R2=rotv(c-b,np.array([sg*.02,-1,.12]))
        new+=w[:,[B.index('arm'+s)]]*((x-a)@R1.T+a)+w[:,[B.index('fore'+s)]]*((x-b)@R2.T+b2)
        J['fore'+s]=b2;J['wrist'+s]=b2+R2@(c-b)
        a,b,c=J['thigh'+s],J['shin'+s],J['foot'+s]
        R1=rotv(b-a,np.array([sg*.015,-1,.02]));b2=a+R1@(b-a);R2=rotv(c-b,np.array([sg*.03,-1,-.03]));c2=b2+R2@(c-b)
        new+=w[:,[B.index('thigh'+s)]]*((x-a)@R1.T+a)+w[:,[B.index('shin'+s)]]*((x-b)@R2.T+b2)+w[:,[B.index('foot'+s)]]*(x-c+c2)
        J['shin'+s]=b2;J['foot'+s]=c2
    v=new;body=F[G=='body'];used=np.unique(body)
    y0=v[used,1].min();y1=v[used,1].max();S=height/(y1-y0)
    v=(v-[0,y0,0])*S;J={k:(p-[0,y0,0])*S for k,p in J.items()}
    cz=J['hips'][2];v[:,2]-=cz
    for k in J:J[k]=J[k]-[0,0,cz]
    H=height;dom=w.argmax(1);bn=normals(v,body)
    parts=[]  # (v,f,slot)
    def add(vv,ff,slot,n,src=None,ww=None):
        a,b=deci(vv,ff,n*lod)
        if ww is None:
            _,ix=src.query(a,trimesh.Trimesh(a,b,process=False).vertex_normals,k=3);ww=w[ix].mean(1)
        else:
            _,ix=cKDTree(vv).query(a);ww=ww[ix]
        parts.append((a,b,slot,ww,trimesh.Trimesh(a,b,process=False).vertex_normals))
    tree=cKDTree(v[used]);tw=w[used]
    class tr:  # 해당 부위의 정점에서만 뼈 가중치를 가져옴
        def __init__(self,m,pos=None):
            self.i=np.unique(body[m[body].all(1)]);self.t=cKDTree(np.hstack([(v if pos is None else pos)[self.i],bn[self.i]*.09*H]))
        def query(self,a,n,k=1):
            d,i=self.t.query(np.hstack([a,n*.09*H]),k=k);return d,self.i[i]
    neck=J['head'][1];hip=J['thighL'][1]
    # 얼굴·목
    m=(v[:,1]>neck-.055*H)&(dom<=2)&((np.hypot(v[:,0],v[:,2]-J['head'][2])<.055*H)|(v[:,1]>neck+.045*H)|((dom==2)&(v[:,2]>J['head'][2]+.02*H)));f=body[m[body].all(1)];a,b,_=sub(v,f,[]);add(a,b,0,1500,tr(m))
    # 손
    m=hand>.12;f=body[m[body].all(1)];a,b,_=sub(v,f,[]);add(a,b,0,420,tr(m))
    # 눈
    for e in('helper-l-eye','helper-r-eye'):
        a,b,_=sub(v,F[G==e],[]);
        ww=np.zeros((len(a),13));ww[:,2]=1;add(a,b,5,70,None,ww)
    sm=smooth(v,body,10)
    if sex=='male':
        bl=(np.clip((v[:,1]-J['chest'][1]+.03*H)/(.1*H),0,1)*np.clip((w[:,1]+w[:,0])*1.4,0,1)*np.clip(normals(sm,body)[:,2]*2.5+.2,0,1))[:,None];sm=sm+(smooth(v,body,90)-sm)*bl
    sn=normals(sm,body)
    # 상의
    hem=hip+(.015 if sex=='male' else .03)*H;top=neck+.004*H
    tors=dom<=2;arm=(dom>=3)&(dom<=6)
    m=(tors&(v[:,1]>hem-.02*H)&((v[:,1]<top+.012*H)|((np.hypot(v[:,0],v[:,2]-J['head'][2])>.047*H)&(v[:,1]<top+.05*H)&(dom==1)&(v[:,2]<J['head'][2]+.034*H))))|(arm&(hand<.5))
    m|=(dom>=7)&(v[:,1]>hem-.01*H)
    c=sm+sn*(.0125*H);lo=~arm
    yy=c[:,1].copy();yy[lo]=np.maximum(yy[lo],hem);nk=tors&(np.hypot(v[:,0],v[:,2]-J['head'][2])<.047*H);yy[nk]=np.minimum(yy[nk],top+.01*H);c[:,1]=yy
    k=np.clip((c[:,1]-hem)/(.12*H),0,1);c[lo]+=(sn*(.007*H)*(1-k)[:,None])[lo]
    # 옷 주름
    p=v/H;wr=np.sin(p[:,1]*150+np.sin(p[:,0]*40)*2+p[:,2]*38)*.0016*H*np.where(arm,.45,np.exp(-((p[:,1]-hem/H-.05)/.05)**2));c+=sn*wr[:,None]
    f=body[m[body].all(1)];a,b,_=sub(c,f,[]);add(a,b,1,1300,tr(m,c))
    foot_y=J['footL'][1]
    if not skirt:
        waist=hem+.05*H;m=(((dom>=7)&(w[:,[9,12]].max(1)<.85))|((dom<=1)))&(v[:,1]<waist)&(v[:,1]>foot_y-.022*H)
        c=sm+sn*(.0095*H);low=np.clip(1-(v[:,1]-foot_y)/(.3*H),0,1);c+=sn*(low*.006*H)[:,None]
        wr=np.sin(p[:,1]*210+p[:,2]*60)*.0018*H*(np.exp(-((p[:,1]-foot_y/H-.03)/.03)**2)+np.exp(-((p[:,1]-J['shinL'][1]/H)/.03)**2));c+=sn*wr[:,None]
        f=body[m[body].all(1)];a,b,_=sub(c,f,[]);add(a,b,2,950,tr(m,c))
    else:
        m=((dom==8)|(dom==11)|(dom==7)|(dom==10))&(v[:,1]<J['shinL'][1]+.09*H)
        f=body[m[body].all(1)];a,b,_=sub(v,f,[]);add(a,b,0,420,tr(m))
        rs=9;sg=28;vv=[];ww=[];kn=J['shinL'][1]+.025*H;wt=hem+.012*H
        for i in range(rs):
            t=i/(rs-1);yv=wt+(kn-wt)*t;rx=(.088+.052*t**.8)*H;rz=(.068+.052*t**.8)*H
            for q in range(sg):
                an=q/sg*2*np.pi;fl=1+.035*t*np.sin(an*9)
                vv.append([np.cos(an)*rx*fl,yv,np.sin(an)*rz*fl+.004*H])
                l=np.clip(t*2.2,0,1);sx=np.clip(.5+np.cos(an)*.9,0,1);z=np.zeros(13);z[0]=1-l;z[7]=l*(1-sx);z[10]=l*sx;ww.append(z)
        ff=[]
        for i in range(rs-1):
            for q in range(sg):
                a0=i*sg+q;a1=i*sg+(q+1)%sg;ff+= [[a0,a1,a0+sg],[a1,a1+sg,a0+sg]]
        add(np.array(vv),np.array(ff),2,9999,None,np.array(ww))
    # 신발
    for s in'LR':
        fi=B.index('foot'+s);m=(w[:,fi]>.35)&(v[:,1]<foot_y+.02*H);mm=np.zeros(len(v),bool);mm[used]=True
        pts=v[m&mm];h=trimesh.convex.convex_hull(pts).subdivide_to_size(.02*H)
        a=smooth(h.vertices,h.faces,3);n=normals(a,h.faces);a=a+n*.007*H;a[:,1]=np.maximum(a[:,1],0)
        ww=np.zeros((len(a),13));ww[:,fi]=1
        A,Bf=deci(a,h.faces,200*lod);z=np.zeros((len(A),13));z[:,fi]=1
        parts.append((A,Bf,3,z,trimesh.Trimesh(A,Bf,process=False).vertex_normals))
    P=[];N=[];I=[];SI=[];SW=[];SL=[];o=0
    for a,b,slot,ww,n in parts:
        P.append(a);N.append(n);I.append(b+o);o+=len(a)
        ix=np.argsort(-ww,1)[:,:4];wv=np.take_along_axis(ww,ix,1);wv/=wv.sum(1,keepdims=True)
        q=np.round(wv*255).astype(int);q[:,0]+=255-q.sum(1);SI.append(ix);SW.append(q)
        sh=np.clip(.86+.14*n[:,1]+.0,.62,1);sl=np.full(len(a),slot)
        SL.append(np.stack([sl,np.round(sh*255).astype(int)],1))
    P=np.concatenate(P);N=np.concatenate(N);I=np.concatenate(I);SI=np.concatenate(SI);SW=np.concatenate(SW);SL=np.concatenate(SL)
    bad=~(np.linalg.norm(N,axis=1)>.01);N[bad]=[0,1,0]  # 방향이 0이면 게임에서 깨진 픽셀이 됨
    n=len(P);buf=np.zeros((n,24),np.uint8)
    buf[:,0:6]=np.round(P/4*32767).astype('<i2').view(np.uint8).reshape(n,6)
    buf[:,8:11]=np.round(N*127).astype(np.int8).view(np.uint8).reshape(n,3)
    buf[:,12:16]=SI;buf[:,16:20]=SW;buf[:,20:22]=SL
    hd=v[used][(dom[used]==2)&(v[used][:,1]>J['head'][1]+.05*H)]
    chin=hd[hd[:,2]>hd[:,2].max()-.03*H][:,1].min()
    ey=v[np.unique(F[G=='helper-l-eye'])]
    # 입술이 만나는 높이: 위아래 입술 사이에서 얼굴 앞선이 가장 들어간 곳
    bt=lambda o:v[SK['joints'][SK['bones'][o]['tail']]].mean(0)[1]
    md=v[used];md=md[(np.abs(md[:,0])<.0015*H)&(md[:,1]<bt('oris05'))&(md[:,1]>bt('oris01'))&(md[:,2]>J['head'][2]+.02*H)]
    fz=md[:,2].max()-.006*H;md=md[md[:,2]>fz];mouth=float(md[md[:,2].argmin(),1])
    info=dict(n=n,t=len(I),mouth=round(mouth,4),
      j={k:[round(float(q),4) for q in p] for k,p in J.items()},
      eye=[round(float(q),4) for q in [abs(ey[:,0].mean()),ey[:,1].mean(),ey[:,2].max(),np.ptp(ey[:,1])/2]],
      head=[round(float(q),4) for q in [np.abs(hd[:,0]).max(),hd[:,1].max(),hd[:,2].min(),hd[:,2].max(),chin]],
      b=base64.b64encode(buf.tobytes()+I.astype('<u2').tobytes()).decode())
    return info,(v,used,body,dom,J,H,hd)
SP=dict(man=('male','young',0,2.92),woman=('female','young',0,2.76),skirt=('female','young',0,2.76,True),
  grandpa=('male','old',0,2.8),grandma=('female','old',0,2.62),kid=('male','child',0,2.8))
R={};ref=None
for k,a in SP.items():
    hi,r=make(*a);lo,_=make(*a,lod=.17) if len(a)==5 else make(*a,False,.17)
    R[k]=dict(hi=hi,lo={q:lo[q] for q in('n','t','b')});print(k,hi['n'],hi['t'],lo['n'],lo['t'],hi['head'],hi['eye'],hi['mouth'])
    if k=='man':ref=r;R['player']={'hi':make(*a,False,2.2)[0]}
# 머리카락: 머리 표면에서의 거리로 부피를 만든 뒤 표면 추출
v,used,body,dom,J,H,hd=ref
hw,ht,hb,hf,ch=np.abs(hd[:,0]).max(),hd[:,1].max(),hd[:,2].min(),hd[:,2].max(),R['man']['hi']['head'][4]
C=np.array([0,(ht+ch)/2,(hb+hf)/2]);SC=np.array([hw,(ht-ch)/2,(hf-hb)/2])
n=normals(v,body);hs=np.array([i for i in used if v[i,1]>J['head'][1]-.02*H and dom[i]<=2]);vs=smooth(v,body,60);vs=v+(vs-v)*np.clip(1.6*(np.abs(v[:,[0]])/hw-.55),0,1);n=normals(vs,body);tr=cKDTree(vs[hs]);nn=n[hs]
def hair(kind,tris):
    r=1.45;ax=np.linspace(-r,r,62);ay=np.linspace(-2.6 if kind=='long' else -1.5,1.5,86 if kind=='long' else 62)
    X,Y,Z=np.meshgrid(ax,ay,ax,indexing='ij');q=np.stack([X,Y,Z],-1).reshape(-1,3);p=C+q*SC
    d,i=tr.query(p,k=4);s=(((p[:,None]-vs[hs][i])*nn[i]).sum(-1)).mean(1)
    x,y,z=q.T;an=np.arctan2(x*1.0,z)
    line=np.interp(z,[-1,-.45,-.15,.1,.4,.62,.95],{'short':[-1.0,-.95,-.5,-.02,.34,.48,.55],'long':[-3,-3,-3,-.9,.1,.36,.46],'bob':[-1.0,-1.0,-.95,-.75,.15,.35,.42],'bun':[-.95,-.85,-.4,.05,.38,.55,.66]}[kind])
    th={'short':.17,'long':.15,'bob':.19,'bun':.09}[kind]*SC[0]*(1+.35*np.clip(y,0,1))
    str_=np.sin(an*23+np.sin(y*3)*1.5)*.03*SC[0]
    f=np.maximum(s-th-str_,(line-y)*SC[1]*.8)
    if kind in('long','bob'):
        bot=-2.35 if kind=='long' else -.98
        e=np.sqrt((x/(.98-.12*np.clip(-y,0,2)))**2+((z+.28)/(.80-.1*np.clip(-y,0,2)))**2)
        ins=np.sqrt((x/.74)**2+((z-.05)/.72)**2)
        cur=np.maximum.reduce([(e-1)*SC[0]-str_,(z-.18+.25*np.clip(-y,0,1))*SC[2],(bot-y)*SC[1],(y-.45)*SC[1],(1-ins)*SC[0]])
        k=.08*SC[0];h=np.clip(.5+.5*(cur-f)/k,0,1);f=cur*(1-h)+f*h-k*h*(1-h)
    if kind=='bun':
        f=np.minimum(f,np.linalg.norm((q-[0,.72,-.95])*SC,axis=1)-.36*SC[0]+str_)
    a,b,_,_=measure.marching_cubes(f.reshape(X.shape),0)
    a=np.stack([np.interp(a[:,0],range(len(ax)),ax),np.interp(a[:,1],range(len(ay)),ay),np.interp(a[:,2],range(len(ax)),ax)],1)
    a=smooth(a,b,2);a,b=deci(a,b,tris);m=trimesh.Trimesh(a*SC,b,process=False)
    if m.volume<0:b=b[:,::-1]
    m=trimesh.Trimesh(a,b,process=False);nn_=m.vertex_normals
    buf=np.zeros((len(a),12),np.uint8);buf[:,0:6]=np.round(a/3*32767).astype('<i2').view(np.uint8).reshape(-1,6);buf[:,8:11]=np.round(nn_*127).astype(np.int8).view(np.uint8).reshape(-1,3)
    return dict(n=len(a),t=len(b),b=base64.b64encode(buf.tobytes()+np.asarray(b).astype('<u2').tobytes()).decode())
R['hair']={k:hair(k,t) for k,t in dict(short=520,long=760,bob=620,bun=640).items()}
s=json.dumps({'B':B,'M':R},separators=(',',':'));open(OUT,'w').write(s);print('KB',len(s)//1024)
