"""Checks the Android side without an Android device.

1. Type check: follows every path through classes.dex, including exception paths, and
   confirms each register holds the type the instruction needs.
2. Run: executes the same bytecode against small stand-ins for the Android classes.

This does not replace a real install. It cannot confirm that a panel's own firmware
behaves, or that an Android method signature exists. It reads EagleEyeGPS.apk.
"""
from struct import unpack_from
from zipfile import ZipFile
from base64 import b64decode,b64encode
from pathlib import Path
import re

OBJ='Ljava/lang/Object;'
APP='Lpk/eagle/gps/'

class Dex:
    def __init__(self,b):
        self.b=b
        u=lambda p:unpack_from('<I',b,p)[0]
        h=lambda p:unpack_from('<H',b,p)[0]
        tab=lambda k:unpack_from('<II',b,48+8*k)
        def leb(p):
            r=s=0
            while 1:
                c=b[p];p+=1;r|=(c&127)<<s;s+=7
                if c<128:return r,p
        def text(p):
            n,p=leb(p);return b[p:p+n].decode('ascii')
        n,o=tab(1);self.S=[text(u(o+4*i)) for i in range(n)]
        n,o=tab(2);self.T=[self.S[u(o+4*i)] for i in range(n)]
        types=lambda p:[self.T[h(p+4+2*i)] for i in range(u(p))] if p else []
        n,o=tab(3);self.P=[(self.T[u(o+12*i+4)],types(u(o+12*i+8))) for i in range(n)]
        n,o=tab(4);self.F=[(self.T[h(o+8*i)],self.S[u(o+8*i+4)],self.T[h(o+8*i+2)]) for i in range(n)]
        n,o=tab(5);self.M=[(self.T[h(o+8*i)],self.S[u(o+8*i+4)],*self.P[h(o+8*i+2)]) for i in range(n)]
        self.classes={};self.code={}
        n,o=tab(6)
        for i in range(n):
            c,_,sup,intf,_,_,data,_=unpack_from('<8I',b,o+32*i)
            self.classes[self.T[c]]=(self.T[sup],types(intf))
            counts=[]
            p=data
            for _ in range(4):v,p=leb(p);counts.append(v)
            for _ in range(counts[0]+counts[1]):_,p=leb(p);_,p=leb(p)
            for k in counts[2:]:
                j=0
                for _ in range(k):
                    d,p=leb(p);j+=d;_,p=leb(p);off,p=leb(p)
                    self.code[j]=self.body(off,h,u,leb)
    def body(self,off,h,u,leb):
        ins,tries,size=h(off+2),h(off+6),u(off+12)
        w=list(unpack_from('<%dH'%size,self.b,off+16))
        p=off+16+2*size
        catch=[]
        if tries:
            p=(p+3)&~3
            for i in range(tries):
                a,n,o=unpack_from('<IHH',self.b,p+8*i)
                _,q=leb(p+8*tries+o);t,_=leb(q)
                catch.append((a,a+n,t))
        return w,ins,catch

def s16(v):return v-65536 if v>32767 else v
def s8(v):return v-256 if v>127 else v
def width(op):return 1 if op in (1,7,10,11,12,13,14,15,0x11,0x21) else 3 if 0x6e<=op<=0x74 else 2
def args(w,pc):
    if w[pc]&255==0x74:return list(range(w[pc+2],w[pc+2]+(w[pc]>>8)))
    n=w[pc]>>12
    return [(w[pc+2]>>4*i)&15 for i in range(min(n,4))]+([w[pc]>>8&15] if n==5 else [])

# ---- 1. type check
PARENT={'Landroid/webkit/WebView;':'Landroid/view/View;','Landroid/app/Activity;':'Landroid/content/Context;',
    'Ljava/lang/String;':'Ljava/lang/CharSequence;','Ljava/io/ByteArrayOutputStream;':'Ljava/io/OutputStream;',
    'Landroid/content/pm/ActivityInfo;':'Landroid/content/pm/ComponentInfo;','Landroid/content/pm/ServiceInfo;':'Landroid/content/pm/ComponentInfo;'}
def fits(d,a,b):
    if a==b or b==OBJ:return True
    if a in d.classes:
        sup,intf=d.classes[a]
        return fits(d,sup,b) or any(fits(d,i,b) for i in intf)
    if a.startswith('[') and b=='['+OBJ and a[1] in 'L[':return True
    return a in PARENT and fits(d,PARENT[a],b)
def isref(t):return t[0] in 'L['
def merge(d,a,b):
    if a==b:return a
    for x,y in ((a,b),(b,a)):
        if x=='0' and (y in ('C','I','F') or isref(y)):return y
        if x=='C' and y in ('I','F'):return y
    if isref(a) and isref(b):return a if fits(d,b,a) else b if fits(d,a,b) else OBJ
    return '?'
def check(d,mi):
    w,ins,catch=d.code[mi]
    cls,name,ret,params=d.M[mi]
    regs=['?']*16;r=16-ins
    regs[r]='new:this' if name=='<init>' else cls;r+=1
    for t in params:
        regs[r]='I' if t in 'ZBCSI' else t;r+=1
        if t in 'JD':regs[r]=t+'2';r+=1
    seen={0:regs};todo=[0];pend={}
    where=lambda pc,m:'%s.%s @%d: %s'%(cls,name,pc,m)
    while todo:
        pc=todo.pop();R=list(seen[pc]);x=w[pc];op=x&255;a=x>>8;A=a&15;B=a>>4
        def need(r,t):
            v=R[r]
            ok=(v in ('0','C','I') if t in ('Z','B','C','S','I') else v in ('0','C','F') if t=='F'
                else v==t and R[r+1]==t+'2' if t in ('J','D') else v=='0' or isref(v) and fits(d,v,t))
            assert ok,where(pc,'v%d is %s, needs %s'%(r,v,t))
        def put(r,t):
            # Writing over half of a long invalidates its other half.
            if R[r] in ('J2','D2'):R[r-1]='?'
            if R[r] in ('J','D') and t!=R[r]:R[r+1]='?'
            R[r]='I' if t in ('Z','B','C','S') and op not in (0x13,0x15) else t
            if t in ('J','D'):R[r+1]=t+'2'
        nxt=[pc+width(op)]
        result=pend.get(pc)
        if op==1:need(B,'I');put(A,'I')
        elif op==7:
            assert R[B]=='0' or isref(R[B]),where(pc,'moves %s as an object'%R[B]);put(A,R[B])
        elif op in (10,11,12):
            assert result,where(pc,'no result to move')
            assert (op==11)==(result in ('J','D')) and (op==12)==isref(result),where(pc,'wrong move-result')
            put(a,result)
        elif op==13:put(a,'Ljava/lang/Throwable;')
        elif op==14:assert ret=='V';nxt=[]
        elif op==15:need(a,ret);nxt=[]
        elif op==0x11:need(a,ret);nxt=[]
        elif op==0x13:put(a,'0' if w[pc+1]==0 else 'C')
        elif op==0x15:put(a,'C')
        elif op==0x16:put(a,'J')
        elif op==0x1a:put(a,'Ljava/lang/String;')
        elif op==0x1f:assert R[a]=='0' or isref(R[a]);put(a,d.T[w[pc+1]])
        elif op==0x20:assert R[B]=='0' or isref(R[B]);put(A,'I')
        elif op==0x21:assert R[B][0]=='[';put(A,'I')
        elif op==0x22:put(a,'new:'+d.T[w[pc+1]])
        elif op==0x23:need(B,'I');put(A,d.T[w[pc+1]])
        elif op==0x29:nxt=[pc+s16(w[pc+1])]
        elif op in (0x32,0x33):
            same=isref(R[A]) and isref(R[B]) or all(R[i] in ('0','C','I') for i in (A,B))
            assert same,where(pc,'compares %s with %s'%(R[A],R[B]));nxt.append(pc+s16(w[pc+1]))
        elif op in (0x34,0x35):need(A,'I');need(B,'I');nxt.append(pc+s16(w[pc+1]))
        elif op in (0x38,0x39):
            assert R[a] in ('0','C','I') or isref(R[a]),where(pc,'tests '+R[a]);nxt.append(pc+s16(w[pc+1]))
        elif op in (0x3a,0x3c):need(a,'I');nxt.append(pc+s16(w[pc+1]))
        elif op in (0x46,0x4d):
            arr,i=w[pc+1]&255,w[pc+1]>>8
            assert R[arr][0]=='[',where(pc,'v%d is %s, not an array'%(arr,R[arr]));need(i,'I')
            if op==0x46:put(a,R[arr][1:])
            else:need(a,R[arr][1:])
        elif op==0x51:
            assert R[w[pc+1]&255]=='[S',where(pc,'not short[]');need(w[pc+1]>>8,'I');need(a,'S')
        elif op in (0x52,0x54,0x59,0x5b):
            c,_,t=d.F[w[pc+1]];need(B,c);assert (t=='I')==(op in (0x52,0x59)),where(pc,'field kind')
            put(A,t) if op in (0x52,0x54) else need(A,t)
        elif op in (0x60,0x62):put(a,d.F[w[pc+1]][2])
        elif op in (0x9c,0x9e):need(w[pc+1]&255,'J');need(w[pc+1]>>8,'J');put(a,'J')
        elif op==0xd8:need(w[pc+1]&255,'I');put(a,'I')
        else:
            assert 0x6e<=op<=0x74,where(pc,'opcode %x'%op)
            c,n,rt,ps=d.M[w[pc+1]];rs=args(w,pc)
            if op&15!=1:
                me=rs.pop(0)
                if n=='<init>':
                    assert R[me].startswith('new:'),where(pc,'constructs '+R[me])
                    t=cls if R[me]=='new:this' else c
                    assert t==cls or R[me]=='new:'+c
                    for i in range(16):
                        if R[i]==R[me] and i!=me:R[i]=t
                    R[me]=t
                else:need(me,c)
            i=0
            for t in ps:need(rs[i],t);i+=2 if t in ('J','D') else 1
            assert i==len(rs),where(pc,'argument count')
            if w[nxt[0]]&255 in (10,11,12):pend[nxt[0]]=rt
        flows=[(q,R) for q in nxt]
        flows+=[(t,seen[pc]) for s,e,t in catch if s<=pc<e] # state before the instruction
        for q,state in flows:
            old=seen.get(q)
            new=state if old is None else [merge(d,m,n) for m,n in zip(old,state)]
            if new!=old:seen[q]=list(new);todo.append(q)

# ---- 2. run it
class Throw(Exception):pass
class Obj:
    def __init__(self,cls,**f):self.cls=cls;self.f=f
class Machine:
    def __init__(self,d,api):
        self.d=d;self.api=api;self.sdk=30
        self.app={(c,n,tuple(p)):i for i,(c,n,_,p) in enumerate(d.M) if i in d.code}
    def call(self,cls,name,a,params=None):
        for i,(c,n,_,p) in enumerate(self.d.M):
            if i in self.d.code and (c,n)==(cls,name) and (params is None or p==params):return self.run(i,a)
        raise KeyError((cls,name))
    def invoke(self,kind,mi,a):
        c,n,rt,ps=self.d.M[mi]
        t=a[0].cls if kind==0x6e and isinstance(a[0],Obj) else c
        if kind!=0x71 and a[0] is None:raise Throw('NullPointerException '+n)
        if kind!=0x6f and (t,n,tuple(ps)) in self.app:return self.run(self.app[t,n,tuple(ps)],a)
        return self.api(c,n,ps,a)
    def run(self,mi,a):
        w,ins,catch=self.d.code[mi];R=[None]*16;r=16-ins
        ps=['L']+list(self.d.M[mi][3])
        for v,t in zip(a,ps):R[r]=v;r+=2 if t in ('J','D') else 1
        pc=0;res=None;steps=0
        while 1:
            steps+=1;assert steps<200000
            x=w[pc];op=x&255;h=x>>8;A=h&15;B=h>>4;n=pc+width(op)
            jump=lambda:pc+s16(w[pc+1])
            try:
                if op==7:R[A]=R[B]
                elif op in (10,11,12):R[h]=res
                elif op==13:R[h]=res
                elif op==14:return
                elif op in (15,0x11):return R[h]
                elif op in (0x13,0x16):R[h]=s16(w[pc+1])
                elif op==0x15:R[h]=w[pc+1]<<16
                elif op==0x1a:R[h]=self.d.S[w[pc+1]]
                elif op==0x1f:pass
                elif op==0x20:R[A]=int(isinstance(R[B],Obj) and R[B].cls==self.d.T[w[pc+1]])
                elif op==0x21:R[A]=len(R[B])
                elif op==0x22:R[h]=Obj(self.d.T[w[pc+1]])
                elif op==0x23:R[A]=[None]*R[B]
                elif op==0x29:n=jump()
                elif op==0x32:n=jump() if R[A] is R[B] or R[A]==R[B] else n
                elif op==0x33:n=n if R[A] is R[B] or R[A]==R[B] else jump()
                elif op==0x34:n=jump() if R[A]<R[B] else n
                elif op==0x35:n=jump() if R[A]>=R[B] else n
                elif op==0x38:n=n if R[h] not in (None,0,False) or R[h]=='' else jump()
                elif op==0x39:n=jump() if R[h] not in (None,0,False) or R[h]=='' else n
                elif op==0x3a:n=jump() if R[h]<0 else n
                elif op==0x3c:n=jump() if R[h]>0 else n
                elif op in (0x46,0x4d,0x51):
                    arr,i=R[w[pc+1]&255],R[w[pc+1]>>8]
                    if not 0<=i<len(arr):raise Throw('ArrayIndexOutOfBounds')
                    if op==0x46:R[h]=arr[i]
                    else:arr[i]=R[h]
                elif op in (0x52,0x54,0x59,0x5b):
                    f=self.d.F[w[pc+1]][1]
                    if R[B] is None:raise Throw('NullPointerException .'+f)
                    if op in (0x52,0x54):R[A]=R[B].f.get(f)
                    else:R[B].f[f]=R[A]
                elif op==0x60:R[h]=self.sdk
                elif op==0x62:R[h]={'MODEL':'Panel','RELEASE':'12'}[self.d.F[w[pc+1]][1]]
                elif op==0x9c:R[h]=R[w[pc+1]&255]-R[w[pc+1]>>8]
                elif op==0x9e:R[h]=int(R[w[pc+1]&255]/R[w[pc+1]>>8])
                elif op==0xd8:R[h]=R[w[pc+1]&255]+s8(w[pc+1]>>8)
                else:
                    ps=self.d.M[w[pc+1]][3];rs=args(w,pc);v=[]
                    if op&15!=1:v.append(R[rs.pop(0)])
                    i=0
                    for t in ps:v.append(R[rs[i]]);i+=2 if t in ('J','D') else 1
                    res=self.invoke(op,w[pc+1],v)
            except Throw as e:
                t=[t for s,q,t in catch if s<=pc<q]
                if not t:raise
                n=t[0];res=e
            pc=n

class Phone:
    """Stand-in for the parts of Android that the app calls."""
    def __init__(self,d,**o):
        self.js=[];self.started=[];self.keys=[];self.volume=[];self.prefs={};self.asked=[];self.threads=[];self.closed=0;self.written=[]
        self.o=dict(granted=True,gps=True,bt=True,maps=True,missing=(),reply=None,feed=b'',bonded=[('OBDII','00:11:22:33:44:55'),(None,'AA:BB:CC:DD:EE:FF')])
        self.o.update(o)
        self.labels=[('Radio','com.vendor.radio','com.vendor.radio.Main'),("Bob's \"Music\"\nPlayer",'org.music','org.music.Go'),('نقشہ','pk.maps','pk.maps.M')]
        self.m=Machine(d,self.api);self.home=Obj(APP+'Home;');self.client=None
        self.said=[];self.tts=0;self.sat=None;self.cmds=[];self.played=[];self.focus=0;self.knob=[];self.link=None;self.links=0;self.receiver=None;self.actions=[];self.sent=[];self.props={}
        self.call('onCreate',None)
    def call(self,name,*a):return self.m.call(APP+'Home;',name,[self.home,*a])
    def url(self,u):
        self.js.clear()
        assert self.m.call(APP+'Links;','shouldOverrideUrlLoading',[self.client,None,u])==1
        # Background messages only arrive after the current UI call has finished.
        while self.threads:
            t=self.threads.pop();self.m.call(t.cls,'run',[t])
        return self.js[-1] if self.js else None
    def feed(self):
        for c in self.o['feed']:yield c
        while self.o['reply'] and self.written:
            for c in self.o['reply'](self.written[-1]):yield c
            if len(self.written)>14:break
        yield -1
    def api(self,c,n,ps,a):
        s=a[0] if a else None;c=c.split('/')[-1][:-1];o=self.o
        if c=='TWUtil':
            if not o.get('topway'):raise Throw('NoClassDefFoundError')
            if n=='open':assert a[1]==[0x203];return o['topway']-1
            if n=='write':self.knob.append(tuple(a[1:]));return 0
            return
        if c=='MediaPlayer':
            if n=='setDataSource':assert a[1:]==['fd',40,99];s.f['p']=self.asset
            if n=='start':self.played.append(s.f['p'])
            if n=='release':s.f['gone']=1
            return
        if c=='MediaBrowser':
            if n=='<init>':assert a[2].f['n']=='com.android.bluetooth/svc.Player';self.link=a[3];self.links+=1
            return Obj('Token') if n=='getSessionToken' else None
        if c=='MediaController$TransportControls':self.cmds.append((s.f['of'].f['pkg'],n));return
        if n=='getAction':return o['news']
        if n=='getIntExtra':assert a[1]=='android.bluetooth.profile.extra.STATE';return o['level']
        if n=='addAction':self.actions.append(a[1]);return
        if n=='putExtra':s.f['extra']=tuple(a[1:]);return s
        if n=='sendBroadcast':self.sent.append((a[1].f['action'],a[1].f['extra']));return
        if n=='resolveActivity':
            assert a[1].f['cat']==['android.intent.category.HOME'] and a[2]==0x10000
            return Obj('Landroid/content/pm/ResolveInfo;',activityInfo=Obj('AI',packageName=o['homeapp'])) if o.get('homeapp') else None
        if n=='canDrawOverlays':return int(o.get('overlay',0))
        if n=='setProperty':self.props[a[0]]=a[1];return
        if n=='getProperty':return self.props.get(a[0])
        if c=='Bundle':return list(o['extras']) if n=='keySet' else o['extras'][a[1]]
        if n=='<init>' and c=='MediaController':s.f.update(pkg='bt',state=None,song=());s.f.update(o['btsession']);return
        if n=='<init>':
            if c=='TextToSpeech':self.tts+=1;assert a[1] is self.home and a[2] is self.home;return
            if c=='IntentFilter':return
            if c=='Intent':s.f.update(action=a[1]+(' '+a[2] if len(a)>2 else '') if len(a)>1 else None,cat=[],flags=0)
            if c=='StringBuilder':s.f['t']=''
            if c=='ComponentName':s.f['n']=a[1]+'/'+a[2] if isinstance(a[1],str) else a[2]
            if c=='KeyEvent':s.f['k']=(a[1],a[2])
            return
        if c=='StringBuilder':
            if n=='append':s.f['t']+=('true' if a[1] else 'false') if ps==['Z'] else 'null' if a[1] is None else 'object' if isinstance(a[1],Obj) else str(a[1])
            elif n=='appendCodePoint':s.f['t']+=chr(a[1])
            elif n=='length':return len(s.f['t'])
            elif n=='toString':return s.f['t']
            else:raise KeyError(n)
            return s
        if c=='String':
            if n=='equals':return int(s==a[1])
            if n=='startsWith':return int(s.startswith(a[1]))
            if n=='substring':return s[a[1]:]
            if n=='length':return len(s)
            if n=='concat':return s+a[1]
            if n=='replace':return s.replace(chr(a[1]),chr(a[2]))
            if n=='split':return s.split(a[1])
            if n=='valueOf':return 'null' if s is None else str(s)
            if n=='contains':return int(a[1] in s)
            if n=='getBytes':return s.encode({'UTF-8':'utf-8','US-ASCII':'ascii'}[a[1]],'replace')
        if c=='Uri' and n=='decode':
            from urllib.parse import unquote
            return unquote(s)
        if c=='Uri' and n=='parse':return s
        if n=='registerGnssStatusCallback':self.sat=a[1];return 1
        if n=='unregisterGnssStatusCallback':assert a[1] is self.sat;self.sat=None;return
        if n=='getSatelliteCount':return len(o['used'])
        if n=='usedInFix':return o['used'][a[1]]
        if n=='forLanguageTag':return Obj('Locale')
        if n=='setLanguage':return o.get('lang',0)
        if n=='speak':assert not a[2] and not a[3];self.said.append(a[1]);return o.get('spoke',0)
        if n=='shutdown':self.said.append('shutdown');return
        if n=='elapsedRealtime':return 500000
        if n=='isMusicActive':return int(o.get('music',0))
        if n=='getActiveSessions':
            assert a[1].f['n']=='pk.eagle.gps.Player'
            if not o.get('allowed'):raise Throw('SecurityException')
            if o.get('song') is not None:return [Obj('Landroid/media/session/MediaController;',pkg='org.music',state=(o['song'] or [3])[-1],song=o['song'])]
            return [Obj('Landroid/media/session/MediaController;',**x) for x in o.get('sessions',())]
        if n=='getPackageName':return s.f['pkg']
        if n=='getTransportControls':
            if o.get('dead'):raise Throw('DeadObjectException')
            return Obj('Landroid/media/session/MediaController$TransportControls;',of=s)
        if n=='getMetadata':return Obj('Meta',song=s.f['song']) if s.f['song'] else None
        if n=='getDescription':return Obj('About',song=s.f['song'])
        if n=='getTitle':return s.f['song'][0]
        if n=='getSubtitle':return s.f['song'][1]
        if n=='getLong':assert a[1].endswith('.DURATION');return s.f['song'][2]
        if n=='getPlaybackState':return Obj('State',state=s.f['state']) if s.f['state'] is not None else None
        if n=='getState':return s.f['state']
        if n=='getProfileConnectionState':
            assert a[1]==11
            if o.get('denied'):raise Throw('SecurityException')
            return 2 if o.get('phone') else 0
        if n=='getContentResolver':return Obj('CR')
        if c=='Settings$Secure':return {'enabled_notification_listeners':'x/y:pk.eagle.gps/pk.eagle.gps.Player' if o.get('allowed') else None,'tts_default_synth':o.get('engine')}[a[1]]
        if n=='queryIntentServices':
            assert a[1].f['action']=='android.media.browse.MediaBrowserService'
            return [Obj('Landroid/content/pm/ResolveInfo;',serviceInfo=Obj('SI',packageName=x,name=y)) for x,y in o.get('services',[('org.music','M'),('com.android.bluetooth','svc.Player')])]
        if n=='registerReceiver':self.receiver=a[1];return
        if n=='getExtras':return Obj('Landroid/os/Bundle;') if o.get('extras') is not None else None
        if n=='requestAudioFocus':assert a[1:]==[0,3,3];self.focus=1;return 1
        if n=='abandonAudioFocus':self.focus=0;return 1
        if n in ('getStreamVolume','getStreamMaxVolume'):return 8 if n=='getStreamVolume' else 15
        if n=='getAssets':return Obj('AM')
        if n=='openFd':
            from pathlib import Path
            if not Path('assets',a[1]).exists():raise Throw('FileNotFoundException')
            self.asset=a[1];return Obj('AFD')
        if n in ('getFileDescriptor','getStartOffset','getLength'):return {'getFileDescriptor':'fd','getStartOffset':40,'getLength':99}[n]
        if n=='loadIcon':return Obj('Drawable')
        if n=='createBitmap':assert a[:3]==[96,96,'ARGB_8888'];return Obj('Bitmap')
        if n=='setBounds':assert a[1:]==[0,0,96,96];return
        if n=='draw':self.drawn=s;return
        if n=='getPosition':return 61000
        if n=='getLastPositionUpdateTime':return 498000
        if n=='getBitmap':return Obj('Bitmap') if a[1] in o.get('art',()) else None
        if n=='extractThumbnail':assert a[1:]==[320,320];return s
        if n=='valueOf':return s
        if n=='compress':assert (a[1],a[2]) in (('JPEG',80),('PNG',100));a[3].f['b']=b'\xff\xd8'+a[1].lower().encode();return 1
        if n=='toByteArray':return s.f['b']
        if n=='parseInt':
            if not re.fullmatch(r'-?\d+',s):raise Throw('NumberFormatException')
            return int(s)
        if n=='encodeToString':assert a[1]==2;return b64encode(s).decode()
        if n=='evaluateJavascript':self.js.append(a[1]);return
        if n=='setWebViewClient':self.client=a[1];return
        if n=='loadUrl':assert a[1]=='file:///android_asset/index.html';return
        if n=='getSettings':return Obj('S')
        if n=='getWindow':return Obj('W')
        if n in ('setContentView','addFlags') and c in ('Activity','Window') or c=='WebSettings' or (c=='Activity' and n in ('onCreate','onResume','onPause','onDestroy')):return
        if n=='getSystemService':return Obj(a[1])
        if n=='checkSelfPermission':return 0 if o['granted'] else -1
        if n=='requestPermissions':self.asked=a[1];return
        if n=='isProviderEnabled':return int(o['gps'])
        if n=='requestLocationUpdates':
            assert a[1:4]==['gps',750,0] and a[4] is self.home;self.tracking=True;return
        if n=='removeUpdates':self.tracking=False;return
        if c=='Location':return o['fix'][n]
        if n=='elapsedRealtimeNanos':return 10**12
        if n=='currentTimeMillis':return 1700000000000
        if n=='getPackageManager':return Obj('PM')
        if n=='queryIntentActivities':
            return [Obj('Landroid/content/pm/ResolveInfo;',label=l,activityInfo=Obj('AI',packageName=p,name=q)) for l,p,q in self.labels]
        if n=='size':return len(s)
        if n=='get':
            if not 0<=a[1]<len(s):raise Throw('IndexOutOfBounds')
            return s[a[1]]
        if n=='toArray':return list(s)
        if n=='loadLabel':return s.f['label']
        if n=='getLaunchIntentForPackage':return Obj('Landroid/content/Intent;',action='pkg:'+a[1],cat=[],flags=0) if o['maps'] else None
        if n=='makeMainSelectorActivity':return Obj('Landroid/content/Intent;',action='selector:'+a[1],cat=[],flags=0)
        if n=='addCategory':s.f['cat'].append(a[1]);return s
        if n=='setComponent':s.f['action']=a[1].f['n'];return s
        if n=='addFlags':s.f['flags']|=a[1];return s
        if n=='flattenToString':return s.f['n']
        if n=='unflattenFromString':return Obj('Landroid/content/ComponentName;',n=s) if '/' in s else None
        if n=='startActivity':
            i=a[1].f
            if i['action'] in o['missing']:raise Throw('ActivityNotFoundException')
            assert i['flags']&0x10000000 or 'LOCATION' in i['action']
            self.started.append(i['action']+''.join(' '+x.split('.')[-1] for x in i['cat'] if x.endswith('.HOME')));return
        if n=='getSharedPreferences':return Obj('Prefs')
        if n=='edit':return Obj('Editor',p={},r=[])
        if n=='putString':s.f['p'][a[1]]=a[2];return s
        if n=='remove':s.f['r'].append(a[1]);return s
        if n in ('apply','commit'):
            self.prefs.update(s.f['p'])
            for k in s.f['r']:self.prefs.pop(k,None)
            return 1
        if n=='getString':return self.prefs.get(a[1],a[2])
        if n=='dispatchMediaKeyEvent':self.keys.append(a[1].f['k']);return
        if n=='adjustStreamVolume':
            if o.get('dnd'):raise Throw('SecurityException')
            self.volume.append(tuple(a[1:]));return
        if n=='getDefaultAdapter':return Obj('BT') if o['bt'] is not None else None
        if n=='isEnabled':return int(o['bt'])
        if n=='getBondedDevices':
            if o.get('denied'):raise Throw('SecurityException')
            return [Obj('D',n=x,a=y) for x,y in o['bonded']]
        if n=='getName':return s.f['n']
        if n=='getAddress':return s.f['a']
        if n=='getRemoteDevice':return Obj('D',n='x',a=a[1])
        if n=='fromString':assert s=='00001101-0000-1000-8000-00805f9b34fb';return Obj('U')
        if n=='createRfcommSocketToServiceRecord':self.dialled=s.f['a'];return Obj('Sock')
        if n=='connect':
            if o.get('refuse'):raise Throw('IOException')
            return
        if n=='close':self.closed+=1;return
        if n=='getInputStream':self.gen=self.feed();return Obj('In')
        if n=='getOutputStream':return Obj('Out')
        if n=='write':self.written.append(a[1].decode());return
        if n=='flush':return
        if n=='read':return next(self.gen)
        if n=='sleep':return
        if n=='start':self.threads.append(s);return
        if n=='runOnUiThread':return self.m.call(a[1].cls,'run',[a[1]])
        raise KeyError((c,n))

def text(js):return b64decode(re.search(r"','([^']*)'",js)[1]).decode('utf-8')

def scenarios(d):
    p=Phone(d);p.call('onResume')
    assert p.tracking and p.js[-1]=='window.resumed && resumed()'
    assert p.sat;p.call('onResume');first=p.sat
    p.call('onPause');assert not p.tracking and p.sat is None
    p.call('onResume');assert p.sat and p.sat is not first
    p.o['used']=[1,0,1,1,0];p.m.call(APP+'Sat;','onSatelliteStatusChanged',[p.sat,Obj('GnssStatus')]);assert p.js[-1]=='window.sats && sats(3,5)'
    p.o['used']=[];p.m.call(APP+'Sat;','onSatelliteStatusChanged',[p.sat,Obj('GnssStatus')]);assert p.js[-1]=='window.sats && sats(0,0)'
    # Android 6 has no satellite API. Tracking must still work.
    p=Phone(d);p.m.sdk=23;p.call('onResume');assert p.tracking and p.sat is None
    p.call('onPause');assert not p.tracking
    p.call('onBackPressed');assert 'back()' in p.js[-1]
    p=Phone(d,granted=False);p.url('eagle://gps');assert len(p.asked)==2 and None not in p.asked
    # Starting GPS at launch must never open a dialog or settings.
    p=Phone(d);p.tracking=False;p.url('eagle://track');assert p.tracking and 'Searching' in p.js[-1]
    for o in (dict(granted=False),dict(gps=False)):p=Phone(d,**o);p.url('eagle://track');assert not p.asked and not p.started
    # Switched off: say so, but keep listening. It then starts without a tap.
    p=Phone(d,gps=False);p.call('onResume');assert p.tracking and any('GPS off' in x for x in p.js) and not any('Searching' in x for x in p.js)
    p.call('onProviderEnabled','gps');assert 'Searching' in p.js[-1]
    p=Phone(d,gps=False);p.url('eagle://gps');assert p.started==['android.settings.LOCATION_SOURCE_SETTINGS']

    fix=dict(hasSpeed=1,hasAccuracy=1,getSpeed=12.5,getAccuracy=4.0,getElapsedRealtimeNanos=10**12-2*10**8,hasSpeedAccuracy=1,getSpeedAccuracyMetersPerSecond=0.5,hasBearing=1,getBearing=271.5,hasAltitude=1,getAltitude=217.25,getLatitude=31.5204,getLongitude=-74.3587)
    p=Phone(d,fix=fix);p.call('onLocationChanged',Obj('Landroid/location/Location;'))
    assert p.js[-1]=='window.sample && sample(12.5,4.0,200,0.5,true,true,271.5,true,217.25,31.5204,-74.3587)',p.js[-1]
    p.m.sdk=25;p.call('onLocationChanged',Obj('Landroid/location/Location;'));assert p.js[-1].startswith('window.sample && sample(12.5,4.0,200,0,true')
    fix['hasAccuracy']=0;p.call('onLocationChanged',Obj('Landroid/location/Location;'));assert 'No speed' in p.js[-1]

    # Shortcuts: default, choose once, remember, and recover when an app is missing.
    p=Phone(d);p.url('eagle://maps');p.url('eagle://music');p.url('eagle://settings')
    assert p.started==['pkg:com.google.android.apps.maps','selector:android.intent.category.APP_MUSIC','android.settings.SETTINGS']
    js=p.url('eagle://radio');assert js.startswith("window.appList && appList('radio','")
    assert text(js)=="Radio\tcom.vendor.radio/com.vendor.radio.Main\nBob's \"Music\" Player\torg.music/org.music.Go\nنقشہ\tpk.maps/pk.maps.M\n"
    p.url('eagle://launch/0');assert p.started[-1]=='com.vendor.radio/com.vendor.radio.Main'
    p.started.clear();assert p.url('eagle://radio') is None and p.started==['com.vendor.radio/com.vendor.radio.Main']
    p.o['missing']=p.started[:];assert "appList('radio'" in p.url('eagle://radio')
    assert "appList(''" in p.url('eagle://apps')
    before=dict(p.prefs);p.url('eagle://launch/1');assert p.prefs==before and p.started[-1]=='org.music/org.music.Go'
    assert "appList('maps'" in p.url('eagle://assign-maps')
    p.url('eagle://launch/2');p.url('eagle://maps');assert p.started[-1]=='pk.maps/pk.maps.M'
    p=Phone(d,maps=False,missing=('selector:android.intent.category.APP_MAPS',));assert "appList('maps'" in p.url('eagle://maps')
    for bad in ('launch/99','launch/x','launch/'):assert p.url('eagle://'+bad)=='window.failed && failed()'
    js=p.url('eagle://icon/1');assert js=="window.icon && icon(1,'"+b64encode(b'\xff\xd8png').decode()+"')",js
    assert p.url('eagle://icon/99')=="window.icon && icon(99,'')"
    n=len(p.started);p.url('https://example.com/');assert len(p.started)==n and not p.js

    p=Phone(d,services=())
    for u in ('play','next','prev','volup','voldown'):p.url('eagle://'+u)
    assert p.keys==[(0,126),(1,126),(0,87),(1,87),(0,88),(1,88)] and p.volume==[(3,1,1),(3,-1,1)]
    p.o['dnd']=1;assert p.url('eagle://volup')=='window.failed && failed()'

    # The phone over Bluetooth. No permission is needed when the Bluetooth app offers its player.
    BT=dict(pkg='com.android.bluetooth',state=2,song=('A','B',0))
    def linked(**o):
        o.setdefault('btsession',BT);q=Phone(d,**o);assert q.link is None;q.call('onResume');assert q.link and q.links==1
        q.m.call(APP+'Link;','onConnected',[q.link]);return q
    def press(q,*keys):
        q.cmds.clear();q.keys.clear()
        for k in keys:q.url('eagle://'+k)
        assert not (q.cmds and q.keys),'one press, one command';return [x[1] for x in q.cmds] or q.keys
    q=linked(phone=1);assert press(q,'play','next','prev')==['play','skipToNext','skipToPrevious']
    q.url('eagle://link');assert q.links==1,'stays connected'
    assert q.sent==[('com.tw.bt.playa2dpsinkcmd',('playCmd',1))],'play also switches the sound on'
    q.sent.clear();assert press(q,'pause')==['pause'] and not q.sent;q.url('eagle://sound');assert len(q.sent)==1
    # The page knows best: a second press during the silence after a pause must play.
    q=linked(phone=1,music=1);assert press(q,'play','pause')==['play','pause']
    q=linked(phone=1,btsession=dict(BT,state=3));assert press(q,'toggle')==['pause'];assert "song('play'" in q.url('eagle://song')
    # Topway: the session is empty and always says paused. Sound decides.
    for state in (2,None):
        q=linked(phone=1,music=1,btsession=dict(BT,state=state,song=()));assert press(q,'toggle','next')==['pause','skipToNext']
        assert q.url('eagle://song')=="window.song && song('play','')";q.o['music']=0;assert press(q,'toggle')==['play']
    # Unknown connection state still reaches the phone. No phone and nothing to show: use the keys.
    assert press(linked(denied=1,btsession=dict(BT,song=())),'next')==['skipToNext']
    assert press(linked(phone=0,btsession=dict(BT,song=())),'next')==[(0,87),(1,87)]
    assert press(linked(phone=1,dead=1),'next')==[(0,87),(1,87)]
    q=linked(phone=1);q.m.call(APP+'Link;','onConnectionSuspended',[q.link]);assert press(q,'play')==[(0,126),(1,126)]
    q.url('eagle://link');assert q.links==2,'tries again after the phone app restarts'
    q=Phone(d,phone=1);q.call('onResume');q.m.call(APP+'Link;','onConnectionFailed',[q.link]);assert press(q,'next')==[(0,87),(1,87)];q.call('onDestroy')
    # With song access: whoever plays gets the buttons, otherwise the connected phone.
    usb=dict(pkg='org.usb',state=2,song=('U','',0));bt=dict(BT)
    for sessions,phone,who in (([usb,bt],1,'com.android.bluetooth'),([usb,bt],0,'org.usb'),([dict(usb,state=3),bt],1,'org.usb'),([usb,dict(bt,state=3)],1,'com.android.bluetooth')):
        q=Phone(d,allowed=1,phone=phone,sessions=sessions);press(q,'next');assert q.cmds==[(who,'skipToNext')],(who,q.cmds)
    # The song announced by broadcast.
    TW,TRACK,SINK,GONE='com.android.getelementattrrsp','android.bluetooth.avrcp-controller.profile.action.TRACK_EVENT','android.bluetooth.a2dp-sink.profile.action.','android.bluetooth.device.action.ACL_DISCONNECTED'
    def news(q,action,extras=None,level=0):
        assert action in q.actions,action;q.js.clear();q.o.update(news=action,extras=extras,level=level)
        q.m.call(APP+'Tag;','onReceive',[q.receiver,None,Obj('Landroid/content/Intent;')]);assert q.js[-1].startswith("window.tag && tag('");return text(q.js[-1])
    q=Phone(d);assert news(q,TW,{'title':'Dil\nSe','x':7,'artist':None})=='action\t'+TW+'\ntitle\tDil Se\nx\t7\nartist\tnull\n'
    assert q.links==1,'news from the phone also looks for its player'
    assert news(q,TRACK,{'k':Obj('Landroid/media/MediaMetadata;',song=('Title\nX','Y',0)),'p':'PlaybackState {state=3, position=5'})=='action\t'+TRACK+'\nk\t\ntitle\tTitle X\nartist\tY\np\tPlaybackState {state=3, position=5\n'
    assert news(q,GONE)=='action\t'+GONE+'\n'
    # Such a panel says "playing" or "paused" at random. Only sound counts, and its player gets
    # the buttons although Android does not know that a phone is connected.
    q=linked(phone=0,btsession=dict(BT,state=3,song=()));assert press(q,'next')==[(0,87),(1,87)];news(q,TW,{})
    assert press(q,'next','toggle')==['skipToNext','play'];assert "song('pause'" in q.url('eagle://song');q.o['music']=1;assert "song('play'" in q.url('eagle://song')
    news(q,GONE);assert press(q,'pause')==['pause']
    # A stereo without that broadcast: connected and gone.
    for level,want in ((2,['skipToNext']),(1,[(0,87),(1,87)]),(0,[(0,87),(1,87)])):
        q=linked(phone=0,btsession=dict(BT,song=()));news(q,SINK+'CONNECTION_STATE_CHANGED',{},level);assert press(q,'next')==want,level
    q=linked(phone=0,btsession=dict(BT,song=()));news(q,SINK+'PLAYING_STATE_CHANGED',{},10);assert press(q,'next')==['skipToNext'];news(q,GONE);assert press(q,'next')==[(0,87),(1,87)]
    q=Phone(d,services=());news(q,'android.bluetooth.device.action.ACL_CONNECTED');assert q.links==0

    # Opens by itself after a start, unless switched off.
    start=lambda q:q.m.call(APP+'Start;','onReceive',[Obj(APP+'Start;'),q.home,Obj('Landroid/content/Intent;')])
    # The message can come late. It must not close the map that the driver has opened by then.
    q=Phone(d);start(q);assert q.started==[];q.props.clear();start(q);assert q.started==['pk.eagle.gps.Home'];q.url('eagle://auto/off');start(q);assert len(q.started)==1;q.url('eagle://auto/on');start(q);assert len(q.started)==2
    q.o['missing']=('pk.eagle.gps.Home',);start(q)
    assert text(q.url('eagle://ready'))=='0\ntrue\nfalse\n\nfalse\n30\non'
    q=Phone(d,granted=False,gps=False,allowed=1,homeapp='pk.eagle.gps',overlay=1);q.url('eagle://auto/off');assert text(q.url('eagle://ready'))=='-1\nfalse\ntrue\npk.eagle.gps\ntrue\n30\noff'
    q.url('eagle://home');q.url('eagle://overlay');assert q.started==['android.settings.HOME_SETTINGS','android.settings.action.MANAGE_OVERLAY_PERMISSION']
    q.o['missing']=q.started[:];q.url('eagle://home');assert q.started[-1]=='android.intent.action.MAIN HOME'
    assert "appList('carplay'" in q.url('eagle://carplay');q.url('eagle://launch/0');q.url('eagle://carplay');assert q.started[-2:]==['com.vendor.radio/com.vendor.radio.Main']*2

    # Volume: the panel's own chip when it has one.
    q=Phone(d,topway=1);q.url('eagle://volup');q.url('eagle://voldown');assert q.knob==[(0x201,1,1),(0x201,1,2)] and not q.volume
    q=Phone(d,topway=2);q.url('eagle://volup');assert not q.knob and q.volume==[(3,1,1)]

    # Recorded voice: in order, music quieter meanwhile, every file really in the APK.
    q=Phone(d);q.url('eagle://clip/ding,morning,n-taha');assert q.played==['voice/ding.wav'] and q.focus
    first=q.home.f['player'];q.call('onCompletion',None);assert first.f['gone'];q.call('onCompletion',None);assert q.played[1:]==['voice/morning.wav','voice/n-taha.wav'] and q.focus
    q.call('onCompletion',None);assert not q.focus and len(q.played)==3
    q.url('eagle://clip/ding');q.url('eagle://clip/slow');assert q.played[-1]=='voice/slow.wav'
    assert q.url('eagle://clip/nothere')=='window.failed && failed()' and not q.focus
    names=set(ZipFile('EagleEyeGPS.apk').namelist())
    from pathlib import Path
    assert {x.as_posix() for x in Path('assets/voice').glob('*.wav')}<=names

    # What the check page is told.
    q=linked(allowed=1,phone=1,engine='com.google.tts',sessions=[usb,bt]);assert text(q.url('eagle://check'))=='Panel\n12\n30\ntrue\ntrue\ncom.android.bluetooth\nobject\ncom.google.tts\n8\n15\nnull\norg.usb com.android.bluetooth \n'
    assert text(Phone(d).url('eagle://check'))=='Panel\n12\n30\nfalse\nfalse\nnull\nnull\nnull\n8\n15\nnull\n\n'

    # Welcome voice: one engine, speaks when ready, tries again after a failure.
    p=Phone(d);p.url('eagle://say/Taha%2C%20it%27s%20%D8%AE');assert p.tts==1 and not p.said
    p.call('onInit',0);assert p.said==["Taha, it's خ"]
    p.url('eagle://say/Again');assert p.tts==1 and p.said[-1]=='Again'
    p.call('onDestroy');assert p.said[-1]=='shutdown'
    p=Phone(d);p.url('eagle://say/x');p.call('onInit',-1);assert 'mute()' in p.js[-1] and not p.said
    p.url('eagle://say/y');assert p.tts==2
    for o in (dict(lang=-2),dict(spoke=-1)):p=Phone(d,**o);p.url('eagle://say/x');p.call('onInit',0);assert 'mute()' in p.js[-1]
    Phone(d).call('onDestroy')
    p=Phone(d);assert p.url('eagle://boot')=='window.boot && boot(500000)' and "mine('','')" in p.js[-2]
    p.url('eagle://keep/%7B%22name%22%3A%22%D8%B7%D8%A7%DB%81%22%7D');assert p.prefs=={'my':'{"name":"طاہ"}'}
    p.url('eagle://boot');assert text(p.js[-2])=='{"name":"طاہ"}'

    # Song names: locked until allowed, then title, artist, times and cover.
    assert "song('locked',''" in Phone(d).url('eagle://song') and "song('lockedplay',''" in Phone(d,music=1).url('eagle://song')
    assert "song('none',''" in Phone(d,allowed=1).url('eagle://song') and "song('noneplay',''" in Phone(d,allowed=1,music=1).url('eagle://song')
    js=Phone(d,allowed=1,song=('Dil\n"Se"',None,215000,3)).url('eagle://song');assert "song('play'" in js and text(js)=='Dil "Se"\n\n215000\n61000\n2000\norg.music'
    js=Phone(d,allowed=1,song=('A','B',0,2)).url('eagle://song');assert "song('pause'" in js
    js=Phone(d,allowed=1,song=('A','B',0,None)).url('eagle://song');assert "song('pause'" in js and text(js)=='A\nB\n0\n0\n0\norg.music'
    for art in ('ALBUM_ART','ART'):
        js=Phone(d,allowed=1,song=('A','B',0,3),art=('android.media.metadata.'+art,)).url('eagle://art');assert js=="window.art && art('"+b64encode(b'\xff\xd8jpeg').decode()+"')"
    for o in (dict(),dict(allowed=1),dict(allowed=1,song=('A','B',0,3))):assert Phone(d,**o).url('eagle://art')=="window.art && art('')"
    p=Phone(d);p.url('eagle://access');assert p.started==['android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS']
    p.o['missing']=p.started[:];assert 'failed()' in p.url('eagle://access')

    # Places open in the map app, and nothing but map addresses can be opened.
    p=Phone(d);p.url('eagle://geo/31.5%2C74.3%3Fq%3Dpetrol%20pump');p.url('eagle://nav/31.5%2C74.3')
    assert p.started==['android.intent.action.VIEW geo:31.5,74.3?q=petrol pump','android.intent.action.VIEW google.navigation:q=31.5,74.3']
    p.o['missing']=p.started[:];assert 'failed()' in p.url('eagle://nav/31.5%2C74.3')

if __name__=='__main__':
    dex=Dex(ZipFile('EagleEyeGPS.apk').read('classes.dex'))
    for mi in dex.code:check(dex,mi)
    print('Type check passed for',len(dex.code),'methods')
    scenarios(dex)
    fake=Path('FakePhone.apk')
    if fake.exists():
        PARENT['Landroid/service/media/MediaBrowserService;']='Landroid/content/Context;'
        phone=Dex(ZipFile(fake).read('classes.dex'))
        for mi in phone.code:check(phone,mi)
        print('Type check passed for the test phone')
    print('Start, GPS, places, apps, icons, phone music, volume, voice, song names and error paths passed')
