"""Minimal DEX 035 writer. Only implements instructions used by dashboard.py."""
from struct import pack,pack_into
from hashlib import sha1
from zlib import adler32

def u(n): return pack('<I',n)
def h(n): return pack('<H',n)
def pad(n): return b'\0'*(-n%4)
def leb(n):
    assert n>=0
    return bytes([n]) if n<128 else bytes([128|(n&127)])+leb(n>>7)

class Dex:
    def __init__(self):
        self.s=set()
        self.t=set()
        self.m=set()
        self.f=set()
        self.p=set()
        self.classes={}
        self.bodies={}
    def string(self,s):
        self.s.add(s)
        return s
    def typ(self,t):
        self.t.add(self.string(t))
        return t
    def cls(self,name,parent,interfaces=()):
        self.classes[self.typ(name)]=(self.typ(parent),tuple(map(self.typ,interfaces)))
    def field(self,c,t,n):
        key=(self.typ(c),self.string(n),self.typ(t))
        self.f.add(key)
        return key
    def method(self,c,n,r,*args):
        p=(self.typ(r),tuple(map(self.typ,args)))
        self.string(self.short(p))
        self.p.add(p)
        m=(self.typ(c),self.string(n),p)
        self.m.add(m)
        return m
    def code(self,c,name,ret,*args):
        m=self.method(c,name,ret,*args)
        self.bodies[m]=b=Body(self)
        return b
    @staticmethod
    def short(p):
        return ''.join('L' if t[0] in 'L[' else t for t in (p[0],)+p[1])
    def build(self):
        S,T,P,F,M,C=map(sorted,(self.s,self.t,self.p,self.f,self.m,self.classes))
        idx=lambda a:{s:i for i,s in enumerate(a)}
        self.si,self.ti,self.pi,self.fi,self.mi=si,ti,pi,fi,mi=tuple(map(idx,(S,T,P,F,M)))
        b=bytearray(112)
        table=[(0,1,0)]
        for k,(seq,size) in enumerate(zip((S,T,P,F,M,C),(4,4,12,8,8,32)),1):
            table.append((k,len(seq),len(b)))
            pack_into('<II',b,48+8*k,len(seq),len(b))
            b.extend(bytes(len(seq)*size))
        start=len(b)
        def begin(kind,count,align=False):
            if align:b.extend(pad(len(b)))
            table.append((kind,count,len(b)))
        begin(0x2002,len(S))
        for i,s in enumerate(S):
            pack_into('<I',b,table[1][2]+4*i,len(b))
            b.extend(leb(len(s))+s.encode('ascii')+b'\0')
        for i,t in enumerate(T):pack_into('<I',b,table[2][2]+4*i,si[t])
        lists=set(a for _,a in P if a)
        lists.update(tuple(sorted(a)) for _,a in self.classes.values() if a)
        offsets={():0}
        begin(0x1001,len(lists),True)
        for l in sorted(lists):
            b.extend(pad(len(b)))
            offsets[l]=len(b)
            b.extend(u(len(l))+b''.join(h(ti[t]) for t in l))
        for i,p in enumerate(P):
            pack_into('<III',b,table[3][2]+12*i,si[self.short(p)],ti[p[0]],offsets[p[1]])
        for i,(c,n,t) in enumerate(F):pack_into('<HHI',b,table[4][2]+8*i,ti[c],ti[t],si[n])
        for i,(c,n,p) in enumerate(M):pack_into('<HHI',b,table[5][2]+8*i,ti[c],pi[p],si[n])
        begin(0x2001,len(self.bodies),True)
        code={}
        for m,body in sorted(self.bodies.items()):
            b.extend(pad(len(b)))
            code[m]=len(b)
            b.extend(body.emit(1+sum(2 if t in ('D','J') else 1 for t in m[2][1])))
        begin(0x2000,len(C))
        for i,c in enumerate(C):
            sup,intfs=self.classes[c]
            pack_into('<8I',b,table[6][2]+32*i,ti[c],1,ti[sup],offsets[tuple(sorted(intfs))],0xffffffff,0,len(b),0)
            fields=[f for f in F if f[0]==c]
            direct=[m for m in M if m[0]==c and m[1]=='<init>']
            virtual=[m for m in M if m[0]==c and m[1]!='<init>']
            b.extend(leb(0)+leb(len(fields))+leb(len(direct))+leb(len(virtual)))
            for seq in (fields,direct,virtual):
                last=0
                for x in seq:
                    j=fi[x] if seq is fields else mi[x]
                    b.extend(leb(j-last)+leb(0x10001 if seq is direct else 1))
                    if seq is not fields:b.extend(leb(code[x]))
                    last=j
        begin(0x1000,1,True)
        mappos=len(b)
        b.extend(u(len(table)))
        for kind,count,off in table:b.extend(pack('<HHII',kind,0,count,off))
        b[:8]=b'dex\n035\0'
        pack_into('<6I',b,32,len(b),112,0x12345678,0,0,mappos)
        pack_into('<II',b,104,len(b)-start,start)
        b[12:32]=sha1(b[32:]).digest()
        pack_into('<I',b,8,adler32(b[12:]))
        return bytes(b)

class Body:
    # Sixteen registers. Incoming arguments occupy the high registers.
    def __init__(self,d):
        self.d=d
        self.v=[]
        self.labels={}
        self.handlers=[]
    def op(self,*words):self.v.extend(words)
    def label(self,name):self.labels[name]=len(self.v)
    def branch(self,opcode,dest):self.op(opcode,('label',dest))
    def zero(self,r,dest):self.branch(0x38|r<<8,dest)
    def nz(self,r,dest):self.branch(0x39|r<<8,dest)
    def jump(self,dest):self.branch(0x29,dest)
    def num(self,r,n):self.op(0x13|r<<8,n&65535)
    def wide(self,r,n):self.op(0x16|r<<8,n&65535)
    def string(self,r,s):self.op(0x1a|r<<8,('si',self.d.string(s)))
    def new(self,r,t):self.op(0x22|r<<8,('ti',self.d.typ(t)))
    def cast(self,r,t):self.op(0x1f|r<<8,('ti',self.d.typ(t)))
    def isa(self,r,obj,t):self.op(0x20|r<<8|obj<<12,('ti',self.d.typ(t)))
    def array(self,r,size,t):self.op(0x23|r<<8|size<<12,('ti',self.d.typ(t)))
    def get(self,r,obj,f):self.op(0x54|r<<8|obj<<12,('fi',f))
    def put(self,r,obj,f):self.op(0x5b|r<<8|obj<<12,('fi',f))
    def geti(self,r,obj,f):self.op(0x52|r<<8|obj<<12,('fi',f))
    def puti(self,r,obj,f):self.op(0x59|r<<8|obj<<12,('fi',f))
    def call(self,kind,regs,c,name,ret,*args,out=None):
        m=self.d.method(c,name,ret,*args)
        assert len(regs)==(0 if kind=='s' else 1)+sum(2 if t in ('D','J') else 1 for t in args),m
        op={'v':0x6e,'p':0x6f,'d':0x70,'s':0x71,'i':0x72}[kind]
        if len(regs)>5:
            assert list(regs)==list(range(regs[0],regs[0]+len(regs)))
            self.op(op+6|len(regs)<<8,('mi',m),regs[0])
        else:
            self.op(op|len(regs)<<12|(regs[4]<<8 if len(regs)==5 else 0),('mi',m),
                    sum(r<<(4*i) for i,r in enumerate(regs[:4])))
        if out is not None:
            move=12 if ret[0] in '[L' else 11 if ret in ('D','J') else 10
            self.op(move|out<<8)
    def ret(self):self.op(14)
    def catch(self,start,end,handler):self.handlers.append((start,end,handler))
    def emit(self,incoming):
        words=[]
        for i,w in enumerate(self.v):
            if isinstance(w,tuple):
                k,x=w
                w=(self.labels[x]-i+1)&65535 if k=='label' else getattr(self.d,k)[x]
            words.append(w)
        b=pack('<4HII',16,incoming,6,len(self.handlers),0,len(words))+pack('<%dH'%len(words),*words)
        if self.handlers:
            b+=pad(len(b))
            data=leb(len(self.handlers))
            for a,e,t in self.handlers:
                b+=pack('<IHH',self.labels[a],self.labels[e]-self.labels[a],len(data))
                data+=leb(0)+leb(self.labels[t])
            b+=data
        return b
