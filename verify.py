"""Offline checks of the release container, signatures, manifest and DEX."""
from pathlib import Path
from struct import unpack_from,pack
from hashlib import sha1,sha256
from zlib import adler32
from base64 import b64encode
from zipfile import ZipFile
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import pkcs7

def uint(b,p):return unpack_from('<I',b,p)[0]
def word(b,p):return unpack_from('<H',b,p)[0]
def take(b):
    n=uint(b,0)
    assert n<=len(b)-4
    return b[4:4+n],b[4+n:]
def single(b):
    a,left=take(b)
    assert not left
    return a

def check_v2(raw):
    end=raw[-22:]
    central=uint(end,16)
    assert raw[central:central+4]==b'PK\x01\x02'
    assert raw[central-16:central]==b'APK Sig Block 42'
    n=unpack_from('<Q',raw,central-24)[0]
    start=central-n-8
    assert unpack_from('<Q',raw,start)[0]==n
    assert uint(raw,start+16)==0x7109871a
    signer=single(single(raw[start+20:central-24]))
    signed,rest=take(signer)
    signatures,rest=take(rest)
    pub=single(rest)
    signature=single(signatures)
    digests,rest=take(signed)
    certificates,rest=take(rest)
    cert=x509.load_der_x509_certificate(single(certificates))
    assert pub==cert.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    assert uint(signature,0)==uint(single(digests),0)==0x103
    cert.public_key().verify(single(signature[4:]),signed,padding.PKCS1v15(),hashes.SHA256())
    blocks=[]
    for section in (raw[:start],raw[central:-22],end[:16]+pack('<I',start)+end[20:]):
        while section:
            chunk,section=section[:2**20],section[2**20:]
            blocks.append(sha256(pack('<BI',165,len(chunk))+chunk).digest())
    expected=sha256(pack('<BI',90,len(blocks))+b''.join(blocks)).digest()
    assert expected==single(single(digests)[4:])
    return cert

def check_manifest(b):
    assert word(b,0)==3 and uint(b,4)==len(b)
    n=uint(b,16)
    strings=[]
    for i in range(n):
        a=8+uint(b,28)+uint(b,36+4*i)
        strings.append(b[a+2:a+2+2*word(b,a)].decode('utf-16le'))
    p=8+uint(b,12)
    stack=[]
    permissions=[]
    while p<len(b):
        t,length=word(b,p),uint(b,p+4)
        assert length>=8 and p+length<=len(b)
        if t==0x102:
            tag=strings[uint(b,p+20)]
            stack.append(tag)
            attrs={}
            for j in range(word(b,p+28)):
                a=p+36+j*20
                val=uint(b,a+16)
                attrs[strings[uint(b,a+4)]]=strings[val] if b[a+15]==3 else val
            if tag=='uses-permission':permissions.append(attrs['name'])
            if tag=='activity':assert attrs['name']=='pk.eagle.gps.Home' and attrs['launchMode']==2
            if tag=='service':assert (attrs['name'],attrs['permission'])==('pk.eagle.gps.Player','android.permission.BIND_NOTIFICATION_LISTENER_SERVICE')
            if tag=='receiver':assert attrs['name']=='pk.eagle.gps.Start' and attrs['exported']==0
            if tag=='uses-sdk':assert attrs['minSdkVersion']==23
        if t==0x103:assert strings[uint(b,p+20)]==stack.pop()
        p+=length
    assert not stack and set(permissions)=={'android.permission.ACCESS_FINE_LOCATION','android.permission.ACCESS_COARSE_LOCATION','android.permission.BLUETOOTH','android.permission.RECEIVE_BOOT_COMPLETED','android.permission.SYSTEM_ALERT_WINDOW'}

def check_dex(b):
    assert b[:8]==b'dex\n035\0' and uint(b,32)==len(b)
    assert adler32(b[12:])==uint(b,8) and sha1(b[32:]).digest()==b[12:32]
    assert uint(b,104)+uint(b,108)==len(b)
    m=uint(b,52)
    items=[unpack_from('<HHII',b,m+4+i*12) for i in range(uint(b,m))]
    assert [i[3] for i in items]==sorted(i[3] for i in items)
    for i in (1,2,3,4,5,6):
        assert items[i][2:]==unpack_from('<II',b,48+8*i)
    count,off=unpack_from('<II',b,56)
    strings=[]
    for i in range(count):
        a=uint(b,off+i*4)
        assert b[a]<128
        strings.append(b[a+1:a+1+b[a]])
    assert strings==sorted(set(strings))
    assert b'Lpk/eagle/gps/Home;' in strings
    n,p=next(item[2:] for item in items if item[0]==0x2001)
    for _ in range(n):
        p=(p+3)&~3
        regs,ins,outs,tries,debug,size=unpack_from('<4HII',b,p)
        assert regs==16 and ins<=regs and not debug
        p+=16
        codes=unpack_from('<%dH'%size,b,p)
        cursor=0
        seen=set()
        targets=set()
        while cursor<size:
            seen.add(cursor)
            opcode=codes[cursor]&255
            if opcode in (7,10,11,12,13,14,15,0x11,0x21):width=1
            elif 0x6e<=opcode<=0x72 or opcode==0x74:width=3
            else:
                assert opcode in (0x13,0x15,0x16,0x1a,0x1f,0x20,0x22,0x23,0x29,0x32,0x33,0x34,0x35,0x38,0x39,0x3a,0x3c,0x46,0x4d,0x51,0x52,0x54,0x59,0x5b,0x60,0x62,0x9c,0x9e,0xd8)
                width=2
            if opcode in (0x29,0x32,0x33,0x34,0x35,0x38,0x39,0x3a,0x3c):
                targets.add(cursor+unpack_from('<h',b,p+2*cursor+2)[0])
            cursor+=width
        assert cursor==size and targets<=seen
        p+=size*2
        if tries:
            p=(p+3)&~3
            tail=p+8*tries
            assert b[tail]==tries
            for j in range(tries):
                pos,length,offset=unpack_from('<IHH',b,tail-8*tries+j*8)
                assert pos in seen and pos+length in seen
                last=tail+offset
                assert b[last]==0
                last+=1
                while b[last]&128:last+=1
                p=last+1
    assert p==next(x[3] for x in items if x[0]==0x2000)

def verify(path):
    raw=Path(path).read_bytes()
    cert=check_v2(raw)
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert pkcs7.load_der_pkcs7_certificates(z.read('META-INF/EAGLE.RSA'))==[cert]
        mf=z.read('META-INF/MANIFEST.MF')
        sf=z.read('META-INF/EAGLE.SF')
        assert b64encode(sha256(mf).digest()) in sf
        sounds=[i for i in z.infolist() if i.filename.endswith('.wav')]
        assert len(sounds)>30 and all(i.compress_type==0 for i in sounds)
        for f in ['classes.dex','AndroidManifest.xml','assets/index.html','assets/civic.webp']+[i.filename for i in sounds]:
            assert b64encode(sha256(z.read(f)).digest()) in mf
        check_manifest(z.read('AndroidManifest.xml'))
        check_dex(z.read('classes.dex'))
    print('APK v2 signature, ZIP, JAR digests, certificate, binary XML and DEX checks passed.')
    print('SHA-256',sha256(raw).hexdigest())

if __name__=='__main__':verify('EagleEyeGPS.apk')
