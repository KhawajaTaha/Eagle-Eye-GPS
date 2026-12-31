# Eagle Eye GPS

Honda Civic 2005 ke Android stereo ke liye home screen jo **sirf GPS** se chalti hai. OBD2 adapter, sensor ya wiring nahi chahiye.

![Dashboard, demo values](Preview.png)

Peeche ka aasmaan asli suraj ke hisaab se rang badalta hai. Kaale pahaar aap ki **pichle 10 minute ki speed** hain: tez chalein to oonche, rukein to neeche.

![Din mein](Day.png)

Gaari start hone par andhere mein headlights jalti hain, roshni gaari par daurti hai, phir airline ki tarah awaaz mein welcome.

![Start](Start.png)

![Welcome screen](Welcome.png)

![Apps](Apps.png)

Tasveeron mein demo values hain. App khulne par koi nakli number nahi dikhati. Dash (–) ka matlab hai data abhi nahi mila.

## Install

1. [EagleEyeGPS.apk](https://github.com/KhawajaTaha/Eagle-Eye-GPS/raw/main/EagleEyeGPS.apk) stereo ke browser se download karein, ya USB par daal kar File Manager se kholein. Android 6 ya us se naya chahiye.
2. App kholein aur location ki ijazat dein. Khuli jagah mein pehli dafa ek do minute lag sakte hain. Agli baar GPS khud shuru hota hai.
3. Radio ko pehli baar dabane par app list khulegi. Apne stereo ki radio app chunein. Badalne ke liye button ko **daba kar rakhein**.
4. Sab theek chale to Settings → Apps → Default apps → Home app mein Eagle Eye GPS chunein. Original launcher ko uninstall ya disable na karein.

Ye purani Eagle Eye app se alag hai. Dono ek sath install ho sakti hain.

## GPS se kya kya milta hai

| Feature | Tafseel |
|---|---|
| Speed | Bara number. Signal na ho to dash dikhata hai, purani speed nahi |
| Compass | Kis taraf ja rahe hain. Gaari chal rahi ho tab hi badalta hai |
| Trip | Faasla, driving time, rukne ka time, average aur top speed. 45 minute rukne ke baad nayi trip khud shuru |
| Last trips | Pichli trips ki list |
| Speed alert | Apni limit chunein. Us se upar number laal, ghanti aur awaaz |
| Rest reminder | 2 ghante driving ke baad aaram ki yaad dahani |
| Sunrise, sunset | Aap ki jagah ka waqt. Raat ko screen khud dim |
| Satellites, accuracy, altitude, position | Trip wale hisse ko dabayein |
| Places | Home aur Work save karein, **Go** se Google Maps mein rasta. Petrol, mechanic, mosque, food, parking, hospital |

GPS se **RPM, engine temperature, petrol aur gaari ki lights nahi milti**. Un ke liye [Car-Stereo-Civic](https://github.com/KhawajaTaha/Car-Stereo-Civic) wali app aur OBD2 ya sensor box chahiye.

## Music

Neeche play, pause, next, previous aur volume. Phone Bluetooth se juda ho aur us par YouTube ya koi bhi gaana chal raha ho, to buttons **phone tak** jate hain. App pehle stereo ki Bluetooth app se seedha baat karti hai, phir baqi players se, aur aakhir mein aam media key bhejti hai.

Agar buttons kaam na karein ya gaane ka naam na aaye: music card dabayein, phir **Allow**, aur Notification access mein "Eagle Eye GPS song names" on karein. App aap ke messages nahi parhti.

Topway panels (TS7, TS10, TS18) par volume Android mein nahi, panel ki apni chip mein hota hai. App wahan usi chip ko volume bhejti hai. Stereo ka apna FM radio aksar in buttons ko nahi sunta.

## Voice

**Recorded** awaaz app ke andar hai, is liye har stereo par chalti hai. Welcome, speed alert aur rest reminder bolti hai. Kuch aam naam bhi record hain (Taha, Ahmed, Ali, Bilal, Hamza, Usman, Ayesha, Fatima waghera). Baqi naamon ke liye "captain" kehti hai, naam screen par phir bhi aata hai.

**Stereo voice** aap ke apne alfaz bol sakti hai, lekin us ke liye stereo mein voice engine chahiye. Na ho to recorded awaaz khud chal jati hai.

## Kuch na chale to

Settings → **Stereo check → Open**. Yahan stereo khud batata hai ke phone juda hai ya nahi, Bluetooth player mila ya nahi, volume aur voice engine kya hai. Har cheez ka test button bhi hai. Is page ki photo se masla samajh aa jata hai.

## Settings

Naam, "Welcome to" ka text, message, number plate aur us ka rang, speed alert, screen dimming, welcome (Airline ya Simple) aur voice. Jo likhein wo foran save hota hai aur sirf stereo mein rehta hai.

Gaari chalte waqt Settings band rehti hain. Asal speedometer hi par bharosa karein.

## For developers

- A speed is shown only when accuracy is 25 m or better, speed uncertainty is 2 m/s or better when reported, and the fix is under 3 seconds old.
- Distance is speed multiplied by time, counted from 3 km/h. Gaps over 4.5 seconds add nothing.
- The app has no internet permission. The last position, saved places and trip totals stay in the app's private storage. A place leaves the app only when you press Go or a nearby search, which passes it to the map app.
- Music control: `Home.session` picks the playing session, then the connected phone, then the first session. The phone's session comes from the Bluetooth app's `MediaBrowserService`, which needs no user permission. `fake_phone.py` builds a stand-in for that app, and the emulator test checks that each button reaches it once.
- Speech clips in `assets/voice` were recorded with a Windows voice and are stored uncompressed, because Android streams them straight from the APK.
- `Player` is an empty `NotificationListenerService`. Android requires one before `MediaSessionManager` reveals the current song.

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
python test_native.py
node test.cjs            # or a part: node test.cjs "music|welcome"
```

`build.py` signs with the key in `.signing/`. **Back that folder up privately and never upload it.** Without it you cannot publish an update that installs over this version.

`assets/index.html` is the dashboard. `dashboard.py` is the Android side as Dalvik instructions, `dex.py` assembles it, `build.py` packages and signs. `test.cjs` needs Playwright and Chrome. Every push to `main` runs all tests and installs the APK on an Android 11 emulator.

Version 1.0 runs on the owner's stereo (SC7731E, sold as Android 12) with GPS working. The 1.1 music, volume and voice changes are tested on the emulator, not yet on that stereo.
