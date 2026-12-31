"""Android dashboard source. Each call here emits one or more Dalvik instructions.
The register numbers in each method are local. See dex.py for the small assembler.
"""
from dex import Dex
d=Dex()
Home='Lpk/eagle/gps/Home;'
Client='Lpk/eagle/gps/Links;'
Activity='Landroid/app/Activity;'
Context='Landroid/content/Context;'
Bundle='Landroid/os/Bundle;'
Web='Landroid/webkit/WebView;'
WebClient='Landroid/webkit/WebViewClient;'
Settings='Landroid/webkit/WebSettings;'
Location='Landroid/location/Location;'
Manager='Landroid/location/LocationManager;'
Listener='Landroid/location/LocationListener;'
String='Ljava/lang/String;'
Text='Ljava/lang/CharSequence;'
Object='Ljava/lang/Object;'
Builder='Ljava/lang/StringBuilder;'
Intent='Landroid/content/Intent;'
Uri='Landroid/net/Uri;'
PM='Landroid/content/pm/PackageManager;'
Resolve='Landroid/content/pm/ResolveInfo;'
Info='Landroid/content/pm/ActivityInfo;'
List='Ljava/util/List;'
Component='Landroid/content/ComponentName;'
Prefs='Landroid/content/SharedPreferences;'
Editor='Landroid/content/SharedPreferences$Editor;'
Audio='Landroid/media/AudioManager;'
KeyEvent='Landroid/view/KeyEvent;'
Base64='Landroid/util/Base64;'
Window='Landroid/view/Window;'
V,I,Z,F,J='V','I','Z','F','J'
fine='android.permission.ACCESS_FINE_LOCATION'
Speech='Landroid/speech/tts/TextToSpeech;'
SpeechReady='Landroid/speech/tts/TextToSpeech$OnInitListener;'
Sessions='Landroid/media/session/MediaSessionManager;'
Control='Landroid/media/session/MediaController;'
State='Landroid/media/session/PlaybackState;'
Meta='Landroid/media/MediaMetadata;'
About='Landroid/media/MediaDescription;'
Bitmap='Landroid/graphics/Bitmap;'
Format='Landroid/graphics/Bitmap$CompressFormat;'
Bytes='Ljava/io/ByteArrayOutputStream;'
Listening='Landroid/service/notification/NotificationListenerService;'
Player='Lpk/eagle/gps/Player;'
Sat='Lpk/eagle/gps/Sat;'
SatEvents='Landroid/location/GnssStatus$Callback;'
Sky='Landroid/location/GnssStatus;'
d.cls(Home,Activity,[Listener,SpeechReady])
d.cls(Sat,SatEvents)
d.cls(Client,WebClient)
web=d.field(Home,Web,'web')
gps=d.field(Home,Manager,'gps')
apps=d.field(Home,List,'installed')
slot=d.field(Home,String,'slot')
owner=d.field(Client,Home,'owner')
voice=d.field(Home,Speech,'voice')
words=d.field(Home,String,'words')
sky=d.field(Home,Sat,'sky')
satHome=d.field(Sat,Home,'home')
sdk=d.field('Landroid/os/Build$VERSION;',I,'SDK_INT')

# Player is empty on purpose. Android only reveals the current song to apps that own a
# notification listener the user has allowed. This one never looks at a notification.
d.cls(Player,Listening)
for c,sup in [(Home,Activity),(Client,WebClient),(Player,Listening),(Sat,SatEvents)]:
    b=d.code(c,'<init>',V)
    b.call('d',[15],sup,'<init>',V)
    b.ret()

b=d.code(Home,'onCreate',V,Bundle)
b.call('p',[14,15],Activity,'onCreate',V,Bundle)
b.call('v',[14],Activity,'getWindow',Window,out=0)
b.num(1,1152) # FULLSCREEN | KEEP_SCREEN_ON
b.call('v',[0,1],Window,'addFlags',V,I)
b.string(1,'location')
b.call('v',[14,1],Context,'getSystemService',Object,String,out=0)
b.cast(0,Manager)
b.put(0,14,gps)
b.new(0,Web)
b.call('d',[0,14],Web,'<init>',V,Context)
b.put(0,14,web)
b.call('v',[0],Web,'getSettings',Settings,out=1)
b.num(2,1)
for method in ('setJavaScriptEnabled','setDomStorageEnabled','setBlockNetworkLoads'):
    b.call('v',[1,2],Settings,method,V,Z)
b.num(2,0)
b.call('v',[1,2],Settings,'setMediaPlaybackRequiresUserGesture',V,Z) # the welcome chime
for method in ('setAllowFileAccess','setAllowContentAccess','setAllowUniversalAccessFromFileURLs'):
    b.call('v',[1,2],Settings,method,V,Z)
b.new(2,Client)
b.call('d',[2],Client,'<init>',V)
b.put(14,2,owner)
b.call('v',[0,2],Web,'setWebViewClient',V,WebClient)
b.call('v',[14,0],Activity,'setContentView',V,'Landroid/view/View;')
b.string(1,'file:///android_asset/index.html')
b.call('v',[0,1],Web,'loadUrl',V,String)
b.ret()

b=d.code(Home,'script',V,String)
b.get(0,14,web)
b.num(1,0)
b.call('v',[0,15,1],Web,'evaluateJavascript',V,String,'Landroid/webkit/ValueCallback;')
b.ret()

def signal(b,me,status):
    b.string(10,"window.signal && signal('"+status+"')")
    b.call('v',[me,10],Home,'script',V,String)

b=d.code(Home,'track',V)
b.label('begin')
b.string(1,fine)
b.call('v',[15,1],Context,'checkSelfPermission',I,String,out=2)
b.nz(2,'end')
b.get(0,15,gps)
b.zero(0,'missing')
b.string(1,'gps')
b.call('v',[0,1],Manager,'isProviderEnabled',Z,String,out=6)
b.zero(6,'missing')
signal(b,15,'Searching')
b.wide(2,750)
b.num(4,0)
b.op(0xf507) # move-object v5, v15
b.call('v',[0,1,2,3,4,5],Manager,'requestLocationUpdates',V,String,J,F,Listener)
# Satellite counts need Android 7. They show whether the antenna hears anything at all.
b.op(0x0660,('fi',sdk))
b.num(7,24)
b.branch(0x7634,'end') # if-lt v6, v7
b.get(8,15,sky)
b.nz(8,'end')
b.new(8,Sat)
b.call('d',[8],Sat,'<init>',V)
b.put(15,8,satHome)
b.call('v',[0,8],Manager,'registerGnssStatusCallback',Z,SatEvents)
b.put(8,15,sky)
b.label('end')
b.ret()
b.label('error')
b.op(0x000d)
b.label('missing')
signal(b,15,'GPS off')
b.ret()
b.catch('begin','end','error')

b=d.code(Home,'onResume',V)
b.call('p',[15],Activity,'onResume',V)
b.call('v',[15],Home,'track',V)
b.string(0,'window.resumed && resumed()')
b.call('v',[15,0],Home,'script',V,String)
b.ret()

b=d.code(Home,'onPause',V)
b.call('p',[15],Activity,'onPause',V)
b.label('start')
b.get(0,15,gps)
b.zero(0,'stop')
b.call('v',[0,15],Manager,'removeUpdates',V,Listener)
b.get(1,15,sky)
b.zero(1,'stop')
b.num(2,0)
b.put(2,15,sky)
b.call('v',[0,1],Manager,'unregisterGnssStatusCallback',V,SatEvents)
b.label('stop')
b.ret()
b.label('error')
b.op(13)
b.ret()
b.catch('start','stop','error')

b=d.code(Home,'permission',V)
b.string(1,fine)
b.call('v',[15,1],Context,'checkSelfPermission',I,String,out=2)
b.zero(2,'granted')
b.num(2,2)
b.array(3,2,'['+String)
b.num(4,0)
b.op(0x014d,0x0403) # aput-object v1, v3, v4
b.string(1,'android.permission.ACCESS_COARSE_LOCATION')
b.num(4,1)
b.op(0x014d,0x0403)
b.call('v',[15,3,4],Activity,'requestPermissions',V,'['+String,I)
b.ret()
b.label('granted')
b.get(0,15,gps)
b.zero(0,'settings')
b.string(1,'gps')
b.call('v',[0,1],Manager,'isProviderEnabled',Z,String,out=2)
b.zero(2,'settings')
b.call('v',[15],Home,'track',V)
b.ret()
b.label('settings')
b.new(0,Intent)
b.string(1,'android.settings.LOCATION_SOURCE_SETTINGS')
b.call('d',[0,1],Intent,'<init>',V,String)
b.call('v',[15,0],Context,'startActivity',V,Intent)
b.ret()

b=d.code(Home,'onRequestPermissionsResult',V,I,'['+String,'[I')
b.string(1,fine)
b.call('v',[12,1],Context,'checkSelfPermission',I,String,out=2)
b.nz(2,'denied')
b.call('v',[12],Home,'track',V)
b.ret()
b.label('denied')
signal(b,12,'GPS denied')
b.ret()

b=d.code(Home,'onProviderDisabled',V,String)
signal(b,14,'GPS off')
b.ret()
b=d.code(Home,'onProviderEnabled',V,String)
signal(b,14,'Searching')
b.ret()
d.code(Home,'onStatusChanged',V,String,I,Bundle).ret()

# Everything one GPS fix knows. It goes to the page inside this app and nowhere else:
# the app has no internet permission.
# sample(speed, accuracy, age, sigma, hasSpeed, hasBearing, bearing, hasAltitude, altitude, lat, lon)
b=d.code(Home,'onLocationChanged',V,Location)
b.call('v',[15],Location,'hasAccuracy',Z,out=0)
b.zero(0,'bad')
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
def append(text):
    b.string(1,text)
    b.call('v',[0,1],Builder,'append',Builder,String)
def value(method,kind):
    b.call('v',[15],Location,method,kind,out=2)
    b.call('v',[0,2,3] if kind=='D' else [0,2],Builder,'append',Builder,kind)
append('window.sample && sample(')
for method in ('getSpeed','getAccuracy'):
    value(method,F)
    append(',')
b.call('s',[],'Landroid/os/SystemClock;','elapsedRealtimeNanos',J,out=2)
b.call('v',[15],Location,'getElapsedRealtimeNanos',J,out=4)
b.op(0x029c,0x0402) # sub-long v2, v2, v4
b.wide(4,1000)
for i in range(2):b.op(0x029e,0x0402) # div-long
b.call('v',[0,2,3],Builder,'append',Builder,J)
append(',')
b.num(2,0)
# The uncertainty API starts at Android 8.
b.op(0x0360,('fi',sdk))
b.num(4,26)
b.branch(0x4334,'finish')
b.call('v',[15],Location,'hasSpeedAccuracy',Z,out=3)
b.zero(3,'finish')
b.call('v',[15],Location,'getSpeedAccuracyMetersPerSecond',F,out=2)
b.label('finish')
b.call('v',[0,2],Builder,'append',Builder,F)
for method,kind in (('hasSpeed',Z),('hasBearing',Z),('getBearing',F),('hasAltitude',Z),('getAltitude','D'),('getLatitude','D'),('getLongitude','D')):
    append(',')
    value(method,kind)
append(')')
b.call('v',[0],Builder,'toString',String,out=1)
b.call('v',[14,1],Home,'script',V,String)
b.ret()
b.label('bad')
signal(b,14,'No speed')
b.ret()

b=d.code(Sat,'onSatelliteStatusChanged',V,Sky)
b.call('v',[15],Sky,'getSatelliteCount',I,out=4)
b.num(5,0) # used in the fix
b.num(6,0)
b.label('loop')
b.branch(0x4635,'show') # if-ge v6, v4
b.call('v',[15,6],Sky,'usedInFix',Z,I,out=7)
b.zero(7,'skip')
b.op(0x05d8,0x0105)
b.label('skip')
b.op(0x06d8,0x0106)
b.jump('loop')
b.label('show')
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
append('window.sats && sats(')
b.call('v',[0,5],Builder,'append',Builder,I)
append(',')
b.call('v',[0,4],Builder,'append',Builder,I)
append(')')
b.call('v',[0],Builder,'toString',String,out=1)
b.get(2,14,satHome)
b.call('v',[2,1],Home,'script',V,String)
b.ret()

# Saved choices: one app per shortcut, plus the last Bluetooth device and its mode.
b=d.code(Home,'prefs',Prefs)
b.string(0,'eagle')
b.num(1,0)
b.call('v',[15,0,1],Context,'getSharedPreferences',Prefs,String,I,out=0)
b.op(0x0011) # return-object v0

# Lists go to the page as Base64, so a label can never break out of the script.
# Runs window.fn && fn('arg','base64 of text'). fn and arg are internal constants.
b=d.code(Home,'send',V,String,String,String)
b.string(0,'UTF-8')
b.call('v',[15,0],String,'getBytes','[B',String,out=2)
b.num(3,2)
b.call('s',[2,3],Base64,'encodeToString',String,'[B',I,out=2)
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
def appendreg(r):b.call('v',[0,r],Builder,'append',Builder,String)
append('window.')
appendreg(13)
append(' && ')
appendreg(13)
append("('")
appendreg(14)
append("','")
appendreg(2)
append("')")
b.call('v',[0],Builder,'toString',String,out=1)
b.call('v',[12,1],Home,'script',V,String)
b.ret()

# App list. An empty slot means "just open it". Otherwise the choice is saved there.
b=d.code(Home,'drawer',V,String)
b.put(15,14,slot)
b.call('v',[14],Context,'getPackageManager',PM,out=3)
b.new(4,Intent)
b.string(5,'android.intent.action.MAIN')
b.call('d',[4,5],Intent,'<init>',V,String)
b.string(5,'android.intent.category.LAUNCHER')
b.call('v',[4,5],Intent,'addCategory',Intent,String)
b.num(5,0)
b.call('v',[3,4,5],PM,'queryIntentActivities',List,Intent,I,out=6)
b.put(6,14,apps)
b.call('i',[6],List,'size',I,out=7)
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
b.num(2,0)
b.num(9,10)
b.num(10,32)
b.label('loop')
b.branch(0x7235,'show') # if-ge v2, v7
b.call('i',[6,2],List,'get',Object,I,out=8)
b.cast(8,Resolve)
b.call('v',[8,3],Resolve,'loadLabel',Text,PM,out=8)
b.call('s',[8],String,'valueOf',String,Object,out=8)
b.call('v',[8,9,10],String,'replace',String,'C','C',out=8)
appendreg(8)
append('\n')
b.op(0x02d8,0x0102)
b.jump('loop')
b.label('show')
b.call('v',[0],Builder,'toString',String,out=1)
b.string(5,'appList')
b.call('v',[14,5,15,1],Home,'send',V,String,String,String)
b.ret()

b=d.code(Home,'start',V,Component)
b.new(0,Intent)
b.string(1,'android.intent.action.MAIN')
b.call('d',[0,1],Intent,'<init>',V,String)
b.string(1,'android.intent.category.LAUNCHER')
b.call('v',[0,1],Intent,'addCategory',Intent,String)
b.call('v',[0,15],Intent,'setComponent',Intent,Component)
b.op(0x0115,0x1020) # NEW_TASK | RESET_TASK_IF_NEEDED
b.call('v',[0,1],Intent,'addFlags',Intent,I)
b.call('v',[14,0],Context,'startActivity',V,Intent)
b.ret()

b=d.code(Home,'launch',V,I)
b.get(0,14,apps)
b.call('i',[0,15],List,'get',Object,I,out=1)
b.cast(1,Resolve)
b.get(2,1,d.field(Resolve,Info,'activityInfo'))
package='Landroid/content/pm/ComponentInfo;'
b.get(3,2,d.field(package,String,'packageName'))
b.get(4,2,d.field(package,String,'name'))
b.new(5,Component)
b.call('d',[5,3,4],Component,'<init>',V,String,String)
b.get(6,14,slot)
b.call('v',[6],String,'length',I,out=7)
b.zero(7,'go')
b.call('v',[14],Home,'prefs',Prefs,out=7)
b.call('i',[7],Prefs,'edit',Editor,out=7)
b.call('v',[5],Component,'flattenToString',String,out=8)
b.call('i',[7,6,8],Editor,'putString',Editor,String,String,out=7)
b.call('i',[7],Editor,'apply',V)
b.label('go')
b.call('v',[14,5],Home,'start',V,Component)
b.ret()

# Shortcut order: saved app, then the panel's default, then ask the user to choose.
b=d.code(Home,'open',V,String)
b.label('begin')
b.call('v',[14],Home,'prefs',Prefs,out=0)
b.num(1,0)
b.call('i',[0,15,1],Prefs,'getString',String,String,String,out=1)
b.zero(1,'default')
b.call('s',[1],Component,'unflattenFromString',Component,String,out=2)
b.zero(2,'default')
b.call('v',[14,2],Home,'start',V,Component)
b.ret()
b.label('default')
b.string(3,'maps')
b.call('v',[3,15],String,'equals',Z,Object,out=4)
b.zero(4,'music')
b.call('v',[14],Context,'getPackageManager',PM,out=4)
b.string(2,'com.google.android.apps.maps')
b.call('v',[4,2],PM,'getLaunchIntentForPackage',Intent,String,out=1)
b.nz(1,'launch')
b.string(3,'android.intent.category.APP_MAPS')
b.jump('selector')
b.label('music')
b.string(3,'music')
b.call('v',[3,15],String,'equals',Z,Object,out=4)
b.zero(4,'ask')
b.string(3,'android.intent.category.APP_MUSIC')
b.label('selector')
b.string(2,'android.intent.action.MAIN')
b.call('s',[2,3],Intent,'makeMainSelectorActivity',Intent,String,String,out=1)
b.label('launch')
b.op(0x0215,0x1000) # NEW_TASK
b.call('v',[1,2],Intent,'addFlags',Intent,I)
b.call('v',[14,1],Context,'startActivity',V,Intent)
b.ret()
b.label('error')
b.op(13)
b.label('ask')
b.call('v',[14,15],Home,'drawer',V,String)
b.ret()
b.catch('begin','error','error')

# Welcome voice. The engine starts on first use and speaks once it is ready.
b=d.code(Home,'say',V,String)
b.call('s',[15],Uri,'decode',String,String,out=0)
b.put(0,14,words)
b.get(1,14,voice)
b.nz(1,'ready')
b.new(1,Speech)
b.call('d',[1,14,14],Speech,'<init>',V,Context,SpeechReady)
b.put(1,14,voice)
b.ret()
b.label('ready')
b.call('v',[14],Home,'speak',V)
b.ret()

b=d.code(Home,'speak',V)
b.get(0,15,voice)
b.zero(0,'end')
b.string(1,'en-US')
b.call('s',[1],'Ljava/util/Locale;','forLanguageTag','Ljava/util/Locale;',String,out=1)
b.call('v',[0,1],Speech,'setLanguage',I,'Ljava/util/Locale;')
b.get(1,15,words)
b.num(2,0)
b.num(3,0)
b.string(4,'eagle')
b.call('v',[0,1,2,3,4],Speech,'speak',I,Text,I,Bundle,String)
b.label('end')
b.ret()

b=d.code(Home,'onInit',V,I)
b.nz(15,'failed')
b.call('v',[14],Home,'speak',V)
b.ret()
b.label('failed')
b.num(0,0)
b.put(0,14,voice) # the next request tries again
b.string(0,'window.mute && mute()')
b.call('v',[14,0],Home,'script',V,String)
b.ret()

b=d.code(Home,'onDestroy',V)
b.call('p',[15],Activity,'onDestroy',V)
b.get(0,15,voice)
b.zero(0,'end')
b.call('v',[0],Speech,'shutdown',V)
b.label('end')
b.ret()

# Hands a place to the map app. Only these two kinds of address can be opened.
for method,prefix in (('geo','geo:'),('nav','google.navigation:q=')):
    b=d.code(Home,method,V,String)
    b.call('s',[15],Uri,'decode',String,String,out=0)
    b.string(1,prefix)
    b.call('v',[1,0],String,'concat',String,String,out=0)
    b.call('s',[0],Uri,'parse',Uri,String,out=0)
    b.new(1,Intent)
    b.string(2,'android.intent.action.VIEW')
    b.call('d',[1,2,0],Intent,'<init>',V,String,Uri)
    b.op(0x0215,0x1000) # NEW_TASK
    b.call('v',[1,2],Intent,'addFlags',Intent,I)
    b.call('v',[14,1],Context,'startActivity',V,Intent)
    b.ret()

# Name, welcome text and plate. commit() writes to storage before it returns, so the
# settings survive a stereo that loses power right after typing.
b=d.code(Home,'keep',V,String)
b.call('s',[15],Uri,'decode',String,String,out=1)
b.call('v',[14],Home,'prefs',Prefs,out=0)
b.call('i',[0],Prefs,'edit',Editor,out=0)
b.string(2,'my')
b.call('i',[0,2,1],Editor,'putString',Editor,String,String,out=0)
b.call('i',[0],Editor,'commit',Z)
b.ret()

# Milliseconds since the stereo started. The page uses it to tell a start from a return.
b=d.code(Home,'boot',V)
b.call('v',[15],Home,'prefs',Prefs,out=0)
b.string(1,'my')
b.string(2,'')
b.call('i',[0,1,2],Prefs,'getString',String,String,String,out=1)
b.string(0,'mine')
b.call('v',[15,0,2,1],Home,'send',V,String,String,String)
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
append('window.boot && boot(')
b.call('s',[],'Landroid/os/SystemClock;','elapsedRealtime',J,out=2)
b.call('v',[0,2,3],Builder,'append',Builder,J)
append(')')
b.call('v',[0],Builder,'toString',String,out=1)
b.call('v',[15,1],Home,'script',V,String)
b.ret()

# The player Android ranks first, normally the one playing. Throws until the user allows it.
b=d.code(Home,'session',Control)
b.string(0,'media_session')
b.call('v',[15,0],Context,'getSystemService',Object,String,out=0)
b.cast(0,Sessions)
b.new(1,Component)
b.string(2,'pk.eagle.gps.Player')
b.call('d',[1,15,2],Component,'<init>',V,Context,String)
b.call('v',[0,1],Sessions,'getActiveSessions',List,Component,out=3)
b.call('i',[3],List,'size',I,out=4)
b.num(0,0)
b.zero(4,'end')
b.call('i',[3,0],List,'get',Object,I,out=0)
b.cast(0,Control)
b.op(0x0011)
b.label('end')
b.num(0,0)
b.op(0x0011)

b=d.code(Home,'tidy',String,Text)
b.zero(15,'empty')
b.call('s',[15],String,'valueOf',String,Object,out=0)
b.num(1,10)
b.num(2,32)
b.call('v',[0,1,2],String,'replace',String,'C','C',out=0)
b.op(0x0011)
b.label('empty')
b.string(0,'')
b.op(0x0011)

# Title, artist, length, position, and how long ago that position was true. One per line.
b=d.code(Home,'song',V)
b.label('begin')
b.call('v',[15],Home,'session',Control,out=3)
b.zero(3,'none')
b.call('v',[3],Control,'getMetadata',Meta,out=4)
b.zero(4,'none')
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
b.call('v',[4],Meta,'getDescription',About,out=5)
for part in ('getTitle','getSubtitle'):
    b.call('v',[5],About,part,Text,out=6)
    b.call('v',[15,6],Home,'tidy',String,Text,out=6)
    appendreg(6)
    append('\n')
b.string(1,'android.media.metadata.DURATION')
b.call('v',[4,1],Meta,'getLong',J,String,out=6)
b.call('v',[0,6,7],Builder,'append',Builder,J)
append('\n')
b.string(9,'pause')
b.call('v',[3],Control,'getPlaybackState',State,out=8)
b.zero(8,'still')
b.call('v',[8],State,'getState',I,out=10)
b.num(11,3) # STATE_PLAYING
b.branch(0xba33,'position') # if-ne v10, v11
b.string(9,'play')
b.label('position')
b.call('v',[8],State,'getPosition',J,out=10)
b.call('v',[0,10,11],Builder,'append',Builder,J)
append('\n')
b.call('s',[],'Landroid/os/SystemClock;','elapsedRealtime',J,out=10)
b.call('v',[8],State,'getLastPositionUpdateTime',J,out=12)
b.op(0x0a9c,0x0c0a) # sub-long v10, v10, v12
b.call('v',[0,10,11],Builder,'append',Builder,J)
b.jump('show')
b.label('still')
append('0\n0')
b.label('show')
append('\n')
b.call('v',[0],Builder,'toString',String,out=1)
b.jump('send')
b.label('none')
b.string(9,'none')
b.string(1,'')
b.jump('send')
b.label('end')
b.label('locked')
b.op(13)
b.string(0,'audio')
b.call('v',[15,0],Context,'getSystemService',Object,String,out=0)
b.cast(0,Audio)
b.call('v',[0],Audio,'isMusicActive',Z,out=0)
b.string(1,'')
b.string(9,'lockedplay')
b.nz(0,'send')
b.string(9,'locked')
b.label('send')
b.string(2,'song')
b.call('v',[15,2,9,1],Home,'send',V,String,String,String)
b.ret()
b.catch('begin','end','locked')

# Cover picture, cropped to a square and small enough for a slow panel.
b=d.code(Home,'art',V)
b.label('begin')
b.call('v',[15],Home,'session',Control,out=0)
b.zero(0,'none')
b.call('v',[0],Control,'getMetadata',Meta,out=1)
b.zero(1,'none')
b.string(2,'android.media.metadata.ALBUM_ART')
b.call('v',[1,2],Meta,'getBitmap',Bitmap,String,out=3)
b.nz(3,'have')
b.string(2,'android.media.metadata.ART')
b.call('v',[1,2],Meta,'getBitmap',Bitmap,String,out=3)
b.zero(3,'none')
b.label('have')
b.num(4,320)
b.call('s',[3,4,4],'Landroid/media/ThumbnailUtils;','extractThumbnail',Bitmap,Bitmap,I,I,out=3)
b.zero(3,'none')
b.new(5,Bytes)
b.call('d',[5],Bytes,'<init>',V)
b.string(6,'JPEG')
b.call('s',[6],Format,'valueOf',Format,String,out=6)
b.num(7,80)
b.call('v',[3,6,7,5],Bitmap,'compress',Z,Format,I,'Ljava/io/OutputStream;')
b.call('v',[5],Bytes,'toByteArray','[B',out=8)
b.num(2,2)
b.call('s',[8,2],Base64,'encodeToString',String,'[B',I,out=8)
b.new(0,Builder)
b.call('d',[0],Builder,'<init>',V)
append("window.art && art('")
appendreg(8)
append("')")
b.call('v',[0],Builder,'toString',String,out=1)
b.jump('send')
b.label('end')
b.label('failure')
b.op(13)
b.label('none')
b.string(1,"window.art && art('')")
b.label('send')
b.call('v',[15,1],Home,'script',V,String)
b.ret()
b.catch('begin','end','failure')

# Opens one of Android's own settings pages.
b=d.code(Home,'page',V,String)
b.new(0,Intent)
b.call('d',[0,15],Intent,'<init>',V,String)
b.op(0x0115,0x1000) # NEW_TASK
b.call('v',[0,1],Intent,'addFlags',Intent,I)
b.call('v',[14,0],Context,'startActivity',V,Intent)
b.ret()

# Media keys reach whichever player is active, exactly like headset buttons.
b=d.code(Home,'media',V,I)
b.string(0,'audio')
b.call('v',[14,0],Context,'getSystemService',Object,String,out=0)
b.cast(0,Audio)
for state in (0,1): # key down, key up
    b.new(1,KeyEvent)
    b.num(2,state)
    b.call('d',[1,2,15],KeyEvent,'<init>',V,I,I)
    b.call('v',[0,1],Audio,'dispatchMediaKeyEvent',V,KeyEvent)
b.ret()

b=d.code(Home,'volume',V,I)
b.string(0,'audio')
b.call('v',[14,0],Context,'getSystemService',Object,String,out=0)
b.cast(0,Audio)
b.num(1,3) # STREAM_MUSIC
b.num(2,1) # FLAG_SHOW_UI
b.call('v',[0,1,15,2],Audio,'adjustStreamVolume',V,I,I,I)
b.ret()

# A home screen has nowhere to go back to. Back only closes an open panel.
b=d.code(Home,'onBackPressed',V)
b.string(0,'window.back && back()')
b.call('v',[15,0],Home,'script',V,String)
b.ret()

# Block all WebView navigation and dispatch only the explicit local commands.
b=d.code(Client,'shouldOverrideUrlLoading',Z,Web,String)
b.get(0,13,owner)
b.label('begin')
slots=('maps','music','radio','phone')
# 'gps' may ask for permission or open settings. 'track' only starts what is already allowed.
routes={'gps':('permission',None),'track':('track',None),'apps':('drawer',''),
    'play':('media',85),'next':('media',87),'prev':('media',88),'volup':('volume',1),'voldown':('volume',-1),
    'boot':('boot',None),'song':('song',None),'art':('art',None),
    'settings':('page','android.settings.SETTINGS'),'access':('page','android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS')}
for name in slots:
    routes[name]=('open',name)
    routes['assign-'+name]=('drawer',name)
for action,(method,arg) in routes.items():
    b.string(1,'eagle://'+action)
    b.call('v',[1,15],String,'equals',Z,Object,out=2)
    b.zero(2,'next'+action)
    if arg is None:b.call('v',[0],Home,method,V)
    elif type(arg)==int:
        b.num(1,arg)
        b.call('v',[0,1],Home,method,V,I)
    else:
        b.string(1,arg)
        b.call('v',[0,1],Home,method,V,String)
    b.jump('done')
    b.label('next'+action)
for action,method in (('launch/','launch'),):
    b.string(1,'eagle://'+action)
    b.call('v',[15,1],String,'startsWith',Z,String,out=2)
    b.zero(2,'next'+action)
    b.num(1,len('eagle://'+action))
    b.call('v',[15,1],String,'substring',String,I,out=1)
    b.call('s',[1],'Ljava/lang/Integer;','parseInt',I,String,out=1)
    b.call('v',[0,1],Home,method,V,I)
    b.jump('done')
    b.label('next'+action)
for action in ('say','keep','geo','nav'):
    b.string(1,'eagle://'+action+'/')
    b.call('v',[15,1],String,'startsWith',Z,String,out=2)
    b.zero(2,'not'+action)
    b.num(1,len('eagle://'+action+'/'))
    b.call('v',[15,1],String,'substring',String,I,out=1)
    b.call('v',[0,1],Home,action,V,String)
    b.jump('done')
    b.label('not'+action)
b.label('done')
b.num(0,1)
b.op(0x000f)
b.label('error')
b.op(13)
b.get(0,13,owner)
b.string(1,'window.failed && failed()')
b.call('v',[0,1],Home,'script',V,String)
b.jump('done')
b.catch('begin','done','error')

