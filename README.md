# Eagle Eye GPS

Honda Civic 2005 ke Android stereo ke liye home screen jo **sirf GPS** se chalti hai. OBD2 adapter, sensor ya wiring nahi chahiye.

![Dashboard, demo values](Preview.png)

Peeche ka aasmaan asli suraj ke hisaab se rang badalta hai. Kaale pahaar aap ki **pichle 10 minute ki speed** hain: tez chalein to oonche, rukein to neeche.

![Din mein](Day.png)

![Welcome screen](Welcome.png)

Tasveeron mein demo values hain. App khulne par koi nakli number nahi dikhati. Dash (–) ka matlab hai data abhi nahi mila.

## Install

1. [EagleEyeGPS.apk](https://github.com/KhawajaTaha/Eagle-Eye-GPS/raw/main/EagleEyeGPS.apk) stereo ke browser se download karein, ya USB par daal kar File Manager se kholein. Android 6 ya us se naya chahiye.
2. App kholein aur location ki ijazat dein. Khuli jagah mein pehli dafa ek do minute lag sakte hain. Agli baar GPS khud shuru hota hai.
3. Radio aur Phone ko pehli baar dabane par app list khulegi. Apne stereo ki radio aur phone app chunein. Badalne ke liye button ko **daba kar rakhein**.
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

Neeche play, next, previous aur volume. Gaane ka naam aur cover dekhne ke liye music card dabayein, phir **Allow**, aur Notification access mein "Eagle Eye GPS song names" on karein. Android isi ijazat se gaane ka naam deta hai. App aap ke messages nahi parhti. Kuch stereo ye ijazat nahi dete, wahan buttons phir bhi chalte hain.

Stereo ka apna FM radio aksar in buttons ko nahi sunta, aur kuch stereo ka volume knob alag system par hota hai.

## Settings

Naam, "Welcome to" ka text, message, number plate aur us ka rang, speed alert, screen dimming, welcome aur voice. Jo likhein wo foran save hota hai aur sirf stereo mein rehta hai. Voice ke liye stereo mein voice engine chahiye (Speech Services by Google). Na ho to sirf ghanti bajti hai.

Gaari chalte waqt Settings band rehti hain. Asal speedometer hi par bharosa karein.

## For developers

- A speed is shown only when accuracy is 25 m or better, speed uncertainty is 2 m/s or better when reported, and the fix is under 3 seconds old.
- Distance is speed multiplied by time, counted from 3 km/h. Gaps over 4.5 seconds add nothing.
- The app has no internet permission. The last position, saved places and trip totals stay in the app's private storage. A place leaves the app only when you press Go or a nearby search, which passes it to the map app.
- `Player` is an empty `NotificationListenerService`. Android requires one before `MediaSessionManager` reveals the current song.

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
python test_native.py
node test.cjs
```

`build.py` signs with the key in `.signing/`. **Back that folder up privately and never upload it.** Without it you cannot publish an update that installs over this version.

`assets/index.html` is the dashboard. `dashboard.py` is the Android side as Dalvik instructions, `dex.py` assembles it, `build.py` packages and signs. `test.cjs` needs Playwright and Chrome. Every push to `main` runs all tests and installs the APK on an Android 11 emulator.

Not yet tested on a real stereo.
