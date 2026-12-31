// Dashboard tests in desktop Chrome. Made-up positions and songs exist only in this file.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os'),assert=require('assert');
// Served over HTTP: Chrome does not reliably keep local storage for file:// pages on a slow machine.
let base='';
const site=require('http').createServer((q,r)=>{
 const f=path.join(process.cwd(),path.normalize(decodeURIComponent(q.url.split('?')[0])));
 if(!/[\\/](assets|test-output)[\\/]/.test(f)||!fs.existsSync(f)){r.statusCode=404;return r.end()}
 r.setHeader('Content-Type',f.endsWith('.html')?'text/html; charset=utf-8':'image/webp');r.end(fs.readFileSync(f))});
const b64=s=>Buffer.from(s,'utf8').toString('base64');
const LAHORE=[31.5204,74.3587];

// `at` freezes nothing: the page's clock is moved there and keeps running. skip(ms) moves it on.
async function open(b,file,{size=[1024,600],my={hello:false},zone='Asia/Karachi',at=null}={}){
 const c=await b.newContext({viewport:{width:size[0],height:size[1]},timezoneId:zone}),p=await c.newPage();
 p.errors=[];p.on('pageerror',e=>p.errors.push(e));
 await p.addInitScript(([my,at])=>{
  const R=Date;let shift=at===null?0:new R(...at).getTime()-R.now();
  window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+shift)}static now(){return R.now()+shift}};
  window.skip=ms=>{shift+=ms};
  // One fix a second, exactly as the panel sends them.
  window.ride=(kmh,seconds,lat,lon)=>{for(let i=0;i<seconds;i++){shift+=1000;fix(kmh,lat,lon)}};
  window.fix=(kmh,lat=31.5204,lon=74.3587,way=48)=>sample(kmh/3.6,4,0,0.1,true,true,way,true,217,lat,lon);
  if(!localStorage.getItem('my'))localStorage.setItem('my',my)
 },[JSON.stringify(my),at]);
 await p.goto(base+file);
 p.text=id=>p.locator('#'+id).textContent();p.seen=id=>p.locator('#'+id).isVisible();
 p.took=()=>p.evaluate(()=>(window.sent||[]).splice(0));
 p.done=async()=>{assert.deepEqual(p.errors,[]);await c.close()};
 return p
}

async function gps(b){
 const p=await open(b,'assets/index.html');
 assert.equal(await p.text('speed'),'–');
 // speed m/s, accuracy, age, uncertainty, has speed
 for(const [v,a,t,s,has,w] of [[20,4,20,.2,true,'72'],[0,4,0,0,true,'0'],[240/3.6,4,0,0,true,'240'],[null,3,0,0,true,'–'],[0,3,0,0,false,'–'],[10,30,0,0,true,'–'],[10,null,0,0,true,'–'],[10,5,3000,0,true,'–'],[10,5,0,3,true,'–'],[100,4,0,0,true,'–']]){
  await p.evaluate(x=>sample(...x),[v,a,t,s,has,false,0,false,0,...LAHORE]);assert.equal(await p.text('speed'),w,[v,a,t,s,has].join())}
 await p.evaluate(x=>sample(10,6,2750,0,true,false,0,false,0,...x),LAHORE);assert.equal(await p.text('speed'),'36');
 await p.waitForTimeout(550);assert.equal(await p.text('speed'),'–','an old speed is not left on screen');assert.equal(await p.text('status'),'GPS lost');
 // Compass: turns the short way and keeps the last direction when the car stops.
 for(const [d,w] of [[48,'48° NE'],[0,'0° N'],[359.7,'0° N'],[180,'180° S'],[271.5,'272° W']]){await p.evaluate(d=>fix(40,31.5,74.3,d),d);assert.equal(await p.text('way'),w)}
 await p.evaluate(()=>fix(0,31.5,74.3,90));assert.equal(await p.text('way'),'272° W','a parked GPS has no direction');
 await p.waitForTimeout(900);const x=await p.evaluate(()=>new DOMMatrix(getComputedStyle(document.getElementById('tape')).transform).m41/innerHeight*100/-.52);assert.equal(Math.abs(x-271.5)<1.5,true,'tape at '+x);
 // Satellites and the details page.
 await p.evaluate(()=>{sats(9,17);fix(0)});assert.equal(await p.text('status'),'GPS, 9 satellites');
 await p.click('#facts');assert.equal(await p.text('gSats'),'9 of 17');assert.equal(await p.text('gAcc'),'4 m');assert.equal(await p.text('gAlt'),'217 m');assert.equal(await p.text('gPos'),'31.5204, 74.3587');
 await p.click('[data-close=drive]');
 await p.evaluate(()=>{signal('Searching');sats(0,6)});assert.equal(await p.text('status'),'Searching, sees 6');
 // Bad positions are ignored.
 await p.evaluate(()=>sample(0,4,0,0,true,false,0,false,0,NaN,900));assert.equal(await p.text('gPos'),'31.5204, 74.3587');
 await p.done()
}

async function trips(b){
 const p=await open(b,'assets/index.html',{at:[2026,11,31,9,0]});
 await p.evaluate(()=>{ride(60,1800);ride(0,121)});
 assert.equal(await p.text('km'),'30.0 km','half an hour at 60');assert.equal(await p.text('time1'),'30 min');assert.equal(await p.text('avg'),'60 km/h');assert.equal(await p.text('top'),'60 km/h');assert.equal(await p.text('dStop'),'2 min');
 // Kept after the power is cut. A short stop belongs to the same trip.
 await p.evaluate(()=>{Storage.prototype.setItem=()=>{}});await p.reload();await p.evaluate(()=>skip(3e5));
 assert.equal(await p.text('km'),'30.0 km');
 await p.evaluate(()=>{skip(3e5+42e4);ride(60,60)});assert.equal(await p.text('km'),'31.0 km','a stop at the petrol pump continues the trip');
 // After 45 minutes the next drive is a new trip and the old one is listed.
 await p.evaluate(()=>{ride(0,1);skip(46*6e4);ride(0,5)});assert.equal(await p.text('km'),'31.0 km','standing alone does not end it');
 await p.evaluate(()=>ride(36,100));assert.equal(await p.text('km'),'1.0 km');assert.equal(await p.locator('#past .fact').count(),1);
 assert.match(await p.locator('#past .fact').textContent(),/^31 Dec, 9:00 am31\.0 km$/);assert.equal(await p.text('dTotal'),'32.0 km');
 // A lost signal must not invent distance.
 await p.evaluate(()=>{signal('GPS lost');skip(6e5);ride(36,1)});assert.equal(await p.text('km'),'1.0 km');
 // GPS drift while parked is not a trip.
 await p.evaluate(()=>ride(0,2));await p.click('#facts');await p.click('#newDrive');await p.evaluate(()=>ride(1.6,600));assert.equal(await p.text('km'),'0.0 km');assert.equal(await p.locator('#past .fact').count(),2);
 await p.done()
}

// Sunrise and sunset against published times for the same dates.
async function sun(b){
 const near=(shown,h,m)=>{const [,a,c,x]=/^(\d+):(\d+) (am|pm)$/.exec(shown);const got=(a%12+(x==='pm'?12:0))*60+ +c;assert.equal(Math.abs(got-(h*60+m))<=3,true,shown+' should be near '+h+':'+m)};
 for(const [zone,at,lat,lon,rise,set] of [['Asia/Karachi',[2026,11,31,12],31.5204,74.3587,[7,1],[17,10]],['Asia/Karachi',[2026,5,21,12],24.8607,67.0011,[5,42],[19,24]],['Europe/London',[2026,5,21,12],51.5074,-.1278,[4,43],[21,21]],['Australia/Sydney',[2026,11,21,12],-33.8688,151.2093,[5,41],[20,5]]]){
  const p=await open(b,'assets/index.html',{zone,at});assert.equal(await p.text('sun'),'','unknown before the first position');
  await p.evaluate(([a,c])=>fix(0,a,c),[lat,lon]);near(await p.text('gRise'),...rise);near(await p.text('gSet'),...set);assert.match(await p.text('sun'),/^Sunset/);await p.done()}
 // Far north in June the sun does not set.
 const n=await open(b,'assets/index.html',{zone:'Europe/Oslo',at:[2026,5,21,12]});await n.evaluate(()=>fix(0,69.65,18.96));assert.equal(await n.text('gSet'),'–');assert.equal(await n.text('sun'),'');await n.done();
 // Auto dims after sunset only. The choice can override it.
 for(const [h,dim] of [[13,false],[21,true],[3,true]]){
  const p=await open(b,'assets/index.html',{at:[2026,11,31,h]});await p.evaluate(()=>fix(0));assert.equal(await p.seen('shade'),dim,'at '+h);
  if(h!==13)assert.match(await p.text('sun'),/^Sunrise7:0\d am$/);
  if(h===21){await p.click('#settings');await p.click('#myDim');await p.click('#myDim');assert.equal(await p.text('myDim'),'Off');assert.equal(await p.seen('shade'),false)}
  await p.done()}
}

async function alerts(b){
 const p=await open(b,'test-output/panel.html',{at:[2026,11,31,9,0]}),said=async()=>{await p.waitForTimeout(1500);return (await p.took()).filter(x=>x.startsWith('say/')).map(x=>decodeURIComponent(x.slice(4)))};
 await p.evaluate(()=>boot(5));await p.click('#settings');assert.equal(await p.text('limitText'),'Off');assert.equal(await p.seen('limit'),false);
 await p.click('#faster');assert.equal(await p.text('limitText'),'60');await p.click('#slower');await p.click('#slower');await p.click('#slower');await p.click('#slower');assert.equal(await p.text('limitText'),'Off');
 for(let i=0;i<12;i++)await p.click('#faster');assert.equal(await p.text('limitText'),'140');for(let i=0;i<6;i++)await p.click('#slower');assert.equal(await p.text('limitText'),'80');await p.click('#closeMine');
 assert.equal(await p.text('limit'),'80');const red=()=>p.locator('main').evaluate(e=>e.className.includes('over'));
 await p.evaluate(()=>ride(82,10));assert.equal(await red(),false,'a small overshoot is allowed');
 await p.evaluate(()=>ride(90,1));assert.equal(await red(),true);assert.deepEqual(await said(),[],'one fast reading is not an alarm');
 await p.evaluate(()=>ride(90,20));assert.deepEqual(await said(),['Slow down. Your limit is 80.'],'once, not every second');
 await p.evaluate(()=>ride(90,50));assert.deepEqual(await said(),['Slow down. Your limit is 80.'],'again after a minute');
 await p.evaluate(()=>ride(70,5));assert.equal(await red(),false);await p.took();
 // Two hours at the wheel.
 await p.evaluate(()=>ride(70,7200));assert.deepEqual(await said(),['You have been driving for 2 hours. Please take a break.']);
 await p.evaluate(()=>{ride(0,660);ride(70,3600)});assert.deepEqual(await said(),[],'a ten minute rest starts the count again');
 await p.evaluate(()=>ride(0,1));await p.click('#settings');await p.click('#myVoice');await p.click('#closeMine');await p.evaluate(()=>ride(120,10));assert.deepEqual(await said(),[],'voice off');
 await p.done()
}

async function places(b){
 const p=await open(b,'test-output/panel.html');await p.evaluate(()=>boot(5));await p.waitForTimeout(400);await p.took();
 const sent=async()=>{await p.waitForTimeout(400);return (await p.took()).filter(x=>/^(geo|nav)/.test(x)).map(decodeURIComponent)};
 await p.click('#spots');await p.click('[data-near="petrol pump"]');assert.deepEqual(await sent(),['geo/0,0?q=petrol%20pump'],'works before the first position');
 await p.click('[data-save=home]');assert.equal(await p.text('homeText'),'Not saved yet.','cannot save without GPS');assert.equal(await p.locator('[data-go=home]').isVisible(),false);
 await p.evaluate(()=>fix(0));await p.click('[data-save=home]');assert.equal(await p.text('homeText'),'You are here.');
 await p.evaluate(()=>fix(0,31.5820,74.3294));assert.equal(await p.text('homeText'),'7.4 km away in a straight line.');
 await p.click('[data-go=home]');await p.click('[data-near=hospital]');assert.deepEqual(await sent(),['nav/31.520400,74.358700','geo/31.582000,74.329400?q=hospital']);
 await p.evaluate(()=>back());assert.equal(await p.seen('places'),false);
 await p.done()
}

// The page as it runs on the panel, with commands recorded instead of sent to Android.
async function panel(b){
 const p=await open(b,'test-output/panel.html');
 const sent=async()=>{await p.waitForTimeout(500);return (await p.took()).filter(x=>x!=='song'&&!x.startsWith('keep/'))};
 await p.waitForTimeout(500);assert.deepEqual(await sent(),['boot','track'],'GPS starts by itself');
 for(const id of ['play','next','prev','volup','voldown','maps','music','radio','phone','apps'])await p.click('#'+id);
 await p.click('#settings');await p.click('#android');await p.click('#closeMine');await p.waitForTimeout(500);
 assert.deepEqual(await sent(),['play','next','prev','volup','voldown','maps','music','radio','phone','apps','settings'],'fast taps are all delivered');
 await p.evaluate(()=>signal('Start GPS'));await p.click('#fix');assert.deepEqual(await sent(),['gps']);
 await p.click('#radio',{delay:800});assert.deepEqual(await sent(),['assign-radio'],'hold changes the app');
 await p.evaluate(x=>appList('radio',x),b64('Zebra\n<b>Bob\'s</b>\nنقشہ\n'));
 assert.equal(await p.locator('#list b').count(),0,'labels are text, not markup');
 await p.locator('#list button',{hasText:'Zebra'}).click();assert.deepEqual(await sent(),['launch/0'],'sorting keeps the original number');
 await p.evaluate(x=>appList('',x),b64('A\n'));await p.evaluate(()=>back());assert.equal(await p.seen('chooser'),false);
 await p.done()
}

// Name, welcome text and number plate: typed once, shown on the car, kept after a restart.
async function personal(b){
 const p=await open(b,'assets/index.html');
 assert.equal(await p.seen('plate'),false);
 await p.click('#settings');await p.fill('#myName','Taha <b>');await p.fill('#myTo','My Civic');await p.fill('#mySay','Seatbelt please');
 await p.fill('#myPlate','lea-1234!');await p.click('[data-tone=yellow]');assert.equal(await p.text('platetext'),'LEA-1234');
 await p.click('#myVoice');await p.reload();
 assert.equal(await p.text('platetext'),'LEA-1234');assert.equal(await p.locator('#plateback').getAttribute('fill'),'#e2b21c');
 await p.click('#settings');assert.equal(await p.inputValue('#myName'),'Taha <b>');assert.equal(await p.inputValue('#myPlate'),'LEA-1234');assert.equal(await p.text('myVoice'),'Off');
 for(const plate of ['A','WWWWWWWWWW','ICT 05 999']){
  await p.fill('#myPlate',plate);
  assert.equal(await p.evaluate(()=>{const a=document.getElementById('platetext').getBoundingClientRect(),c=document.getElementById('plateback').getBoundingClientRect();return a.left>c.left&&a.right<c.right}),true,plate+' fits the plate')}
 await p.click('#tryHello');assert.equal(await p.text('where'),'Welcome to My Civic');assert.equal(await p.text('who'),'Taha <b>');assert.equal(await p.text('saying'),'Seatbelt please');
 await p.waitForTimeout(400);await p.click('#hello');assert.equal(await p.seen('hello'),false,'a tap skips the welcome');
 // Parked GPS wander must not lock typing. Driving closes the welcome and locks it.
 await p.evaluate(()=>fix(2));await p.click('#settings');assert.equal(await p.seen('mine'),true);await p.click('#tryHello');
 await p.evaluate(()=>fix(18));assert.equal(await p.seen('hello'),false);await p.click('#settings');assert.equal(await p.seen('mine'),false);
 await p.done()
}

async function welcome(b){
 const p=await open(b,'test-output/panel.html',{my:{name:'Taha',to:'My Civic',plate:'LEA 1234'}}),showing=()=>p.seen('hello');
 await p.evaluate(()=>boot(20000));assert.equal(await showing(),true,'first start');
 await p.waitForTimeout(2500);const said=(await p.took()).filter(x=>x.startsWith('say/')).map(x=>decodeURIComponent(x.slice(4)));
 assert.deepEqual(said,['Taha, welcome to My Civic. Please fasten your seatbelt.']);
 await p.evaluate(()=>mute());await p.waitForTimeout(2700);assert.equal((await p.took()).filter(x=>x.startsWith('say/')).length,1,'a late voice engine gets a second chance');
 await p.waitForTimeout(3600);assert.equal(await showing(),false,'ends by itself');
 const start=async(up,store)=>{await p.evaluate(x=>{for(const k in x)localStorage.setItem(k,x[k]);Storage.prototype.setItem=()=>{}},store);await p.reload();await p.evaluate(u=>boot(u),up);return showing()};
 assert.equal(await start(900000,{up:'600000',away:'1'}),false,'back from Maps');
 assert.equal(await start(30000,{up:'600000',away:'1'}),true,'stereo restarted while Maps was open');
 assert.equal(await start(660000,{up:'600000',away:'0'}),true,'app opened again');
 await p.evaluate(()=>document.getElementById('hello').click());await p.evaluate(()=>boot(700000));assert.equal(await showing(),false,'short pause');
 await p.evaluate(()=>boot(9900000));assert.equal(await showing(),true,'woke after a long sleep');
 await p.done();
 const q=await open(b,'test-output/panel.html');await q.evaluate(()=>boot(5));assert.equal(await q.seen('hello'),false,'switched off');assert.equal(await q.locator('header').isVisible(),true);await q.done()
}

// Android holds the settings, trips and places. The page sends them at once and accepts them back.
async function kept(b){
 const p=await open(b,'test-output/panel.html'),last=async()=>JSON.parse(decodeURIComponent((await p.took()).filter(x=>x.startsWith('keep/')).pop().slice(5)));
 await p.evaluate(()=>boot(5));await p.click('#settings');await p.fill('#myName','Taha');await p.fill('#myPlate','lea 1234');await p.click('#closeMine');
 await p.evaluate(()=>{fix(0);ride(60,600);ride(0,40)});await p.click('#spots');await p.click('[data-save=work]');await p.waitForTimeout(800);
 const all=await last();assert.equal(all.plate,'LEA 1234');assert.equal(all.name,'Taha');assert.equal(Math.round(all.log.km),10);assert.deepEqual(all.log.work,{lat:31.5204,lon:74.3587});
 await p.evaluate(()=>{localStorage.clear();Storage.prototype.setItem=()=>{}});await p.reload();assert.equal(await p.text('platetext'),'');assert.equal(await p.text('km'),'0.0 km');
 all.hello=true;await p.evaluate(x=>mine('',x),b64(JSON.stringify(all)));await p.evaluate(()=>boot(9));
 assert.equal(await p.text('platetext'),'LEA 1234');assert.equal(await p.inputValue('#myName'),'Taha');assert.equal(await p.text('who'),'Taha','the welcome uses the restored name');assert.equal(await p.text('km'),'10.0 km');
 await p.evaluate(()=>mine('',''));assert.equal(await p.text('platetext'),'LEA 1234');
 // Damaged data must not stop the dashboard.
 for(const bad of ['{','null','[]','{"limit":7,"dim":"x","tone":"x","log":{"at":9e15,"km":"a","home":{"lat":999,"lon":0},"past":[null,{"from":1}]}}'])await p.evaluate(x=>mine('',x),b64(bad));
 assert.equal(await p.text('homeText'),'Not saved yet.');assert.equal(await p.text('limitText'),'Off');
 await p.done()
}

async function music(b){
 const p=await open(b,'test-output/panel.html');
 await p.evaluate(()=>boot(5));await p.waitForTimeout(4600);const polls=(await p.took()).filter(x=>x==='song').length;assert.equal(polls>=1&&polls<=3,true,'polls '+polls);
 await p.evaluate(()=>song('lockedplay',''));assert.equal(await p.text('artist'),'Tap to show song names');assert.equal(await p.locator('#media.playing').count(),1);
 await p.click('#song');assert.equal(await p.seen('allow'),true);await p.took();await p.click('#access');await p.waitForTimeout(300);assert.equal((await p.took()).includes('access'),true);
 await p.evaluate(x=>song('play',x),b64('<i>Dil</i>\nنصرت\n200000\n50000\n0\n'));
 assert.equal(await p.text('title'),'<i>Dil</i>');assert.equal(await p.text('bigartist'),'نصرت');assert.equal(await p.seen('allow'),false);
 assert.equal(await p.seen('player'),true,'a song update keeps the player open');
 await p.waitForTimeout(300);assert.equal((await p.took()).filter(x=>x==='art').length,1);
 const picture=await p.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d');g.fillStyle='#a03020';g.fillRect(0,0,64,64);return c.toDataURL('image/jpeg').split(',')[1]});
 await p.evaluate(x=>art(x),picture);await p.waitForTimeout(400);assert.equal(await p.locator('#bigcover img').isVisible(),true);
 assert.match(await p.evaluate(()=>document.getElementById('media').style.backgroundColor),/^rgb/);
 await p.evaluate(x=>song('play',x),b64('<i>Dil</i>\nنصرت\n200000\n53000\n0\n'));await p.waitForTimeout(200);assert.equal((await p.took()).includes('art'),false,'the same song keeps its cover');
 await p.waitForTimeout(2100);assert.match(await p.text('now'),/^0:5[4-6]$/);assert.equal(await p.text('length'),'3:20');
 await p.click('#big-next');await p.waitForTimeout(1000);const sent=await p.took();assert.equal(sent.includes('next')&&sent.lastIndexOf('song')>sent.indexOf('next'),true,'asks for the new song');
 await p.evaluate(x=>song('pause',x),b64('B\n\n0\n0\n0\n'));assert.equal(await p.locator('#bigcover img').isVisible(),false,'old cover is gone');assert.equal(await p.text('now'),'');
 await p.evaluate(()=>back());assert.equal(await p.seen('player'),false);
 await p.evaluate(()=>song('none',''));assert.equal(await p.text('title'),'Music');
 await p.done()
}

async function screens(b,width,height){
 const p=await open(b,'assets/index.html',{size:[width,height],at:[2026,11,31,16,50],my:{hello:false,name:'Taha',to:'my Honda Civic 2005',plate:'CIVIC 05',limit:80}}),shot=n=>p.screenshot({path:`test-output/${n}-${width}x${height}.png`});
 assert.equal(await p.locator('#civic').evaluate(async e=>{const i=new Image;i.src=e.getAttribute('href');await i.decode();return i.naturalWidth}),960,'the car picture loads');
 // Nothing may leave the screen, be cut off, or cover something else.
 const check=async(box,scrolls)=>assert.deepEqual(await p.evaluate(([box,scrolls])=>{
  const root=document.querySelector(box),bad=[],r=[...root.querySelectorAll('button,input')].filter(e=>e.offsetWidth&&(box!=='main'||!e.closest('.sheet,#hello'))).map(e=>({id:e.id||e.textContent,b:e.getBoundingClientRect()}));
  r.forEach((x,i)=>{if(x.b.left<-1||x.b.right>innerWidth+1||!scrolls&&(x.b.top<-1||x.b.bottom>innerHeight+1))bad.push('outside '+x.id);
   r.slice(i+1).forEach(y=>{if(Math.min(x.b.right,y.b.right)-Math.max(x.b.left,y.b.left)>2&&Math.min(x.b.bottom,y.b.bottom)-Math.max(x.b.top,y.b.top)>2)bad.push(x.id+' covers '+y.id)})});
  root.querySelectorAll('.fact,#facts span,#fix,#dock button,#time,#sun,.key').forEach(e=>{if(e.offsetWidth&&e.scrollWidth>e.clientWidth+1)bad.push('cut off '+e.textContent)});
  return bad},[box,scrolls]),[],box+' '+width+'x'+height);
 await shot('idle');await check('main');
 // Longest realistic readings.
 await p.evaluate(x=>{song('play',x);sats(14,21);ride(128,7200);ride(188,60)},b64('Tajdar-e-Haram\nAtif Aslam\n622000\n205000\n0\n'));await p.waitForTimeout(500);
 await check('main');assert.deepEqual(await p.evaluate(()=>{
  const at=i=>document.getElementById(i).getBoundingClientRect(),s=document.createRange();s.selectNodeContents(document.getElementById('speed'));const v=s.getBoundingClientRect(),bad=[];
  if(v.right>at('facts').left)bad.push('speed reaches the trip');if(at('time').right>at('compass').left+1||at('compass').right>at('sun').left+1)bad.push('header');
  document.querySelectorAll('#facts span').forEach(e=>{const r=document.createRange();r.selectNode(e.firstChild);if(r.getBoundingClientRect().right>e.lastChild.getBoundingClientRect().left-2)bad.push('tight '+e.textContent)});return bad}),[],'readings '+width+'x'+height);
 await shot('fast');
 await p.evaluate(()=>{ride(0,3);skip(28e5);ride(40,700);ride(0,60)});
 await p.click('#facts');await shot('drive');await check('#drive',true);await p.click('[data-close=drive]');
 await p.click('#spots');await p.click('[data-save=home]');await shot('places');await check('#places',true);await p.click('[data-close=places]');
 await p.click('#settings');await shot('mine');await check('#mine',true);
 await p.click('#tryHello');await p.waitForTimeout(2300);await shot('hello');
 assert.deepEqual(await p.evaluate(()=>[...document.querySelectorAll('#hello div')].filter(e=>{const r=e.getBoundingClientRect();return r.left<-1||r.right>innerWidth+1||r.top<-1||r.bottom>innerHeight+1}).length),0);await p.click('#hello');
 await p.evaluate(x=>song('play',x),b64('Tajdar-e-Haram, a very long title that needs two lines\nAtif Aslam\n622000\n205000\n0\n'));
 await p.click('#cover');await shot('player');await check('#player');await p.click('#closePlayer');
 await p.evaluate(x=>appList('radio',x),b64(['Radio','Spotify','YouTube','Bluetooth Music','Maps','Settings','File Manager','Chrome','Steering Wheel Control Setup','نقشہ'].join('\n')+'\n'));await shot('apps');
 await p.done()
}

function writePanel(){
 let html=fs.readFileSync('assets/index.html','utf8');
 for(const [a,c] of [["location.href.indexOf('file:///android_asset/')===0",'true'],["location.href='eagle://'+queue.shift()",'(window.sent=window.sent||[]).push(queue.shift())']]){
  assert.equal(html.split(a).length,2,a);html=html.replace(a,()=>c)}
 fs.mkdirSync('test-output',{recursive:true});fs.writeFileSync('test-output/panel.html',html);
 fs.copyFileSync('assets/civic.webp','test-output/civic.webp');
}

(async()=>{
 writePanel();
 await new Promise(f=>site.listen(0,'127.0.0.1',f));base='http://127.0.0.1:'+site.address().port+'/';
 const b=await chromium.launch({channel:'chrome',headless:true,timeout:60000});
 try{
  // Some tests measure time, so a small machine runs fewer of them at once.
  const failed=[],named=(n,f)=>async x=>{try{await f(x)}catch(e){e.message=n+': '+e.message;failed.push(e)}};
  const jobs=[panel,alerts,welcome,music,kept,gps,trips,sun,places,personal].map(f=>named(f.name,f)).concat([[1024,600],[800,480],[1280,720],[1280,480],[600,1024]].map(s=>named('screen '+s,x=>screens(x,...s))));
  const lane=async()=>{while(jobs.length)await jobs.shift()(b)};
  await Promise.all([...Array(Math.max(2,Math.min(jobs.length,os.cpus().length)))].map(lane));
  if(failed.length)throw new Error(failed.map(e=>String(e.stack).slice(0,1100)).join('\n\n'));
  console.log('GPS, compass, trips, sunrise, alerts, places, music, welcome, number plate, shortcuts and layout passed')
 }finally{await b.close();site.close()}
})().catch(e=>{console.error(e.message);if(process.env.GITHUB_ACTIONS)console.log('::error::'+e.message.slice(0,1800).replace(/%/g,'%25').replace(/\r?\n/g,'%0A'));process.exitCode=1});
