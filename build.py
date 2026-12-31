"""Offline APK packager for Eagle Eye GPS. Run from this folder with Python 3.10+."""
from pathlib import Path
import base64, datetime, io, zipfile
from struct import pack,unpack_from
from hashlib import sha256
from cryptography import x509
from cryptography.hazmat.primitives import serialization as ser, hashes
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID
from dex import u,h,pad
from dashboard import d

def home(start,end,leaf):
    start('manifest',package='pk.eagle.gps',versionCode=3,versionName='1.2')
    leaf('uses-sdk',minSdkVersion=23,targetSdkVersion=28)
    for perm in ('ACCESS_COARSE_LOCATION','ACCESS_FINE_LOCATION','BLUETOOTH','RECEIVE_BOOT_COMPLETED','SYSTEM_ALERT_WINDOW'):
        leaf('uses-permission',name='android.permission.'+perm)
    start('application',label='Eagle Eye GPS',theme=(1,0x01030007),hardwareAccelerated=True)
    start('activity',name='pk.eagle.gps.Home',exported=True,launchMode=2,screenOrientation=0,configChanges=0x1ff0,windowSoftInputMode=0x20)
    for category in ('LAUNCHER','HOME'):
        start('intent-filter')
        leaf('action',name='android.intent.action.MAIN')
        leaf('category',name='android.intent.category.'+category)
        if category=='HOME':leaf('category',name='android.intent.category.DEFAULT')
        end('intent-filter')
    end('activity')
    # Lets the dashboard show the song name, after the user allows it in Android settings.
    start('service',name='pk.eagle.gps.Player',label='Eagle Eye GPS song names',exported=True,
        permission='android.permission.BIND_NOTIFICATION_LISTENER_SERVICE')
    start('intent-filter')
    leaf('action',name='android.service.notification.NotificationListenerService')
    end('intent-filter')
    end('service')
    # Opens the dashboard after the stereo has started. The last two are for fast starts.
    start('receiver',name='pk.eagle.gps.Start',exported=False)
    start('intent-filter')
    for action in ('android.intent.action.BOOT_COMPLETED','android.intent.action.QUICKBOOT_POWERON','com.htc.intent.action.QUICKBOOT_POWERON'):
        leaf('action',name=action)
    end('intent-filter')
    end('receiver')
    end('application')
    end('manifest')

def manifest(content=home):
    # Android binary XML. The name IDs are public android.R.attr identifiers.
    rid={'theme':0,'label':1,'name':3,'permission':6,'exported':16,'launchMode':29,'screenOrientation':30,'configChanges':31,
        'minSdkVersion':0x20c,'windowSoftInputMode':0x22b,'versionCode':0x21b,'versionName':0x21c,
        'targetSdkVersion':0x270,'hardwareAccelerated':0x2d3}
    pool=list(rid)
    def sid(s):
        if s not in pool:pool.append(s)
        return pool.index(s)
    def chunk(t,head,data):
        return h(t)+h(8+len(head))+u(8+len(head)+len(data))+head+data
    no=0xffffffff
    ns=sid('http://schemas.android.com/apk/res/android')
    prefix=sid('android')
    line=u(1)+u(no)
    xml=[chunk(0x100,line,u(prefix)+u(ns))]
    def start(tag,**attrs):
        items=b''
        for key,val in sorted(attrs.items(),key=lambda kv:rid.get(kv[0],-1)):
            raw=no
            if type(val)==bool:typ,value=18,no if val else 0
            elif type(val)==int:typ,value=16,val
            elif type(val)==tuple:typ,value=val
            else:typ,value=3,sid(val);raw=value
            items+=pack('<IIIHBBI',ns if key in rid else no,sid(key),raw,8,0,typ,value)
        xml.append(chunk(0x102,line,pack('<II6H',no,sid(tag),20,20,len(attrs),0,0,0)+items))
    def end(tag):xml.append(chunk(0x103,line,u(no)+u(sid(tag))))
    def leaf(tag,**attrs):start(tag,**attrs);end(tag)
    content(start,end,leaf)
    xml.append(chunk(0x101,line,u(prefix)+u(ns)))
    offsets=b''
    data=b''
    for s in pool:
        offsets+=u(len(data))
        data+=h(len(s))+s.encode('utf-16le')+h(0)
    sp=chunk(1,pack('<5I',len(pool),0,0,28+len(offsets),0),offsets+data+pad(len(data)))
    resources=chunk(0x180,b'',b''.join(u(0x1010000+v) for v in rid.values()))
    return chunk(3,b'',sp+resources+b''.join(xml))

def signer():
    path=Path('.signing/key.pem')
    if path.exists():
        key=ser.load_pem_private_key(path.read_bytes(),None)
        cert=x509.load_pem_x509_certificate(path.with_name('cert.pem').read_bytes())
        return key,cert
    path.parent.mkdir(exist_ok=True)
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Eagle Eye Personal Build')])
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
          .public_key(key.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(datetime.datetime(2024,1,1)).not_valid_after(datetime.datetime(2056,1,1))
          .sign(key,hashes.SHA256()))
    with path.open('xb') as file:
        file.write(key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
    path.with_name('cert.pem').write_bytes(cert.public_bytes(ser.Encoding.PEM))
    return key,cert

def digest(b):return sha256(b).digest()
def lp(b):return u(len(b))+b
def q(n):return pack('<Q',n)
def v1(files,key,cert):
    def b64(buf):return base64.b64encode(digest(buf))
    def section(name,data):
        return b'Name: '+name.encode()+b'\r\nSHA-256-Digest: '+b64(data)+b'\r\n\r\n'
    items={k:section(k,v) for k,v in files.items()}
    mf=b'Manifest-Version: 1.0\r\n\r\n'+b''.join(items.values())
    sf=(b'Signature-Version: 1.0\r\nX-Android-APK-Signed: 2\r\nSHA-256-Digest-Manifest: '
        +b64(mf)+b'\r\n\r\n'+b''.join(section(k,v) for k,v in items.items()))
    opts=pkcs7.PKCS7Options
    sig=(pkcs7.PKCS7SignatureBuilder().set_data(sf).add_signer(cert,key,hashes.SHA256())
         .sign(ser.Encoding.DER,[opts.DetachedSignature,opts.Binary,opts.NoAttributes]))
    files.update({'META-INF/MANIFEST.MF':mf,'META-INF/EAGLE.SF':sf,'META-INF/EAGLE.RSA':sig})
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in files.items():z.writestr(k,v,zipfile.ZIP_STORED if k.endswith('.wav') else None) # Android streams sounds straight from the APK
    return f.getvalue()

def v2(apk,key,cert):
    eocd=apk[-22:]
    offset=unpack_from('<I',eocd,16)[0]
    head,cd=apk[:offset],apk[offset:-22]
    pieces=[]
    for section in (head,cd,eocd):
        for i in range(0,len(section),1048576):
            pieces.append(digest(b'\xa5'+lp(section[i:i+1048576])))
    content=digest(b'\x5a'+u(len(pieces))+b''.join(pieces))
    alg=u(0x0103)
    data=lp(lp(alg+lp(content)))+lp(lp(cert.public_bytes(ser.Encoding.DER)))+lp(b'')
    sig=key.sign(data,padding.PKCS1v15(),hashes.SHA256())
    pub=cert.public_key().public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo)
    value=lp(lp(lp(data)+lp(lp(alg+lp(sig)))+lp(pub)))
    pair=q(4+len(value))+u(0x7109871a)+value
    length=q(24+len(pair))
    block=length+pair+length+b'APK Sig Block 42'
    return head+block+cd+eocd[:16]+u(offset+len(block))+eocd[20:]

if __name__=='__main__':
    files={'AndroidManifest.xml':manifest(),'classes.dex':d.build()}
    for name in ['assets/index.html','assets/civic.webp']+sorted(p.as_posix() for p in Path('assets/voice').glob('*.wav')):files[name]=Path(name).read_bytes()
    key,cert=signer()
    apk=v2(v1(files,key,cert),key,cert)
    Path('EagleEyeGPS.apk').write_bytes(apk)
    print('EagleEyeGPS.apk',len(apk),'bytes',sha256(apk).hexdigest())
