"""Test only. Builds FakePhone.apk, which stands in for a stereo's Bluetooth app with a phone
connected: it offers a player the way Android's own Bluetooth app does, and writes every
command it receives to the log. The emulator test installs it. Never install it on a stereo.
"""
from pathlib import Path
from dex import Dex
d=Dex()
String='Ljava/lang/String;'
Context='Landroid/content/Context;'
Bundle='Landroid/os/Bundle;'
Service='Landroid/service/media/MediaBrowserService;'
Root='Landroid/service/media/MediaBrowserService$BrowserRoot;'
Result='Landroid/service/media/MediaBrowserService$Result;'
Session='Landroid/media/session/MediaSession;'
Callback='Landroid/media/session/MediaSession$Callback;'
Token='Landroid/media/session/MediaSession$Token;'
State='Landroid/media/session/PlaybackState;'
StateBuilder='Landroid/media/session/PlaybackState$Builder;'
Meta='Landroid/media/MediaMetadata;'
MetaBuilder='Landroid/media/MediaMetadata$Builder;'
Phone='Lpk/fake/bluetooth/Phone;'
Keys='Lpk/fake/bluetooth/Keys;'
d.cls(Phone,Service);d.cls(Keys,Callback)
session=d.field(Phone,Session,'session')
owner=d.field(Keys,Phone,'owner')
for c,sup in ((Phone,Service),(Keys,Callback)):
    b=d.code(c,'<init>','V');b.call('d',[15],sup,'<init>','V');b.ret()

b=d.code(Phone,'onCreate','V')
b.call('p',[15],Service,'onCreate','V')
b.new(0,Session)
b.string(1,'phone')
b.call('d',[0,15,1],Session,'<init>','V',Context,String)
b.put(0,15,session)
b.new(1,Keys)
b.call('d',[1],Keys,'<init>','V')
b.put(15,1,owner)
b.call('v',[0,1],Session,'setCallback','V',Callback)
b.new(1,MetaBuilder)
b.call('d',[1],MetaBuilder,'<init>','V')
for key,value in (('TITLE','Test Song'),('ARTIST','Test Phone')):
    b.string(2,'android.media.metadata.'+key)
    b.string(3,value)
    b.call('v',[1,2,3],MetaBuilder,'putString',MetaBuilder,String,String)
b.call('v',[1],MetaBuilder,'build',Meta,out=1)
b.call('v',[0,1],Session,'setMetadata','V',Meta)
b.num(1,2) # paused
b.call('v',[15,1],Phone,'tell','V','I')
b.num(1,1)
b.call('v',[0,1],Session,'setActive','V','Z')
b.call('v',[0],Session,'getSessionToken',Token,out=1)
b.call('v',[15,1],Service,'setSessionToken','V',Token)
b.ret()

b=d.code(Phone,'tell','V','I')
b.get(0,14,session)
b.new(1,StateBuilder)
b.call('d',[1],StateBuilder,'<init>','V')
b.wide(2,1000)
b.op(0x0415,0x3f80) # v4 = 1.0f
b.op(0xf501) # move v5, v15
b.call('v',[1,5,2,3,4],StateBuilder,'setState',StateBuilder,'I','J','F')
b.wide(2,1|2|4|16|32|512) # stop, pause, play, previous, next, toggle
b.call('v',[1,2,3],StateBuilder,'setActions',StateBuilder,'J')
b.call('v',[1],StateBuilder,'build',State,out=1)
b.call('v',[0,1],Session,'setPlaybackState','V',State)
b.ret()

b=d.code(Phone,'onGetRoot',Root,String,'I',Bundle)
b.new(0,Root)
b.string(1,'phone')
b.num(2,0)
b.call('d',[0,1,2],Root,'<init>','V',String,Bundle)
b.op(0x0011)
b=d.code(Phone,'onLoadChildren','V',String,Result) # without an answer Android stops the app
b.new(0,'Ljava/util/ArrayList;')
b.call('d',[0],'Ljava/util/ArrayList;','<init>','V')
b.call('v',[15,0],Result,'sendResult','V','Ljava/lang/Object;')
b.ret()

for method,state in (('onPlay',3),('onPause',2),('onSkipToNext',0),('onSkipToPrevious',0)):
    b=d.code(Keys,method,'V')
    b.string(0,'FakePhone')
    b.string(1,method)
    b.call('s',[0,1],'Landroid/util/Log;','i','I',String,String)
    if state:
        b.get(2,15,owner)
        b.num(3,state)
        b.call('v',[2,3],Phone,'tell','V','I')
    b.ret()

def content(start,end,leaf):
    start('manifest',package='pk.fake.bluetooth',versionCode=1,versionName='1')
    leaf('uses-sdk',minSdkVersion=23,targetSdkVersion=28)
    start('application',label='Fake phone')
    start('service',name='pk.fake.bluetooth.Phone',exported=True)
    start('intent-filter');leaf('action',name='android.media.browse.MediaBrowserService');end('intent-filter')
    end('service');end('application');end('manifest')

if __name__=='__main__':
    import os,tempfile
    from build import manifest,signer,v1,v2
    out=Path('FakePhone.apk').resolve()
    os.chdir(tempfile.mkdtemp()) # its own throwaway key, never the real one
    key,cert=signer()
    out.write_bytes(v2(v1({'AndroidManifest.xml':manifest(content),'classes.dex':d.build()},key,cert),key,cert))
    print(out)
