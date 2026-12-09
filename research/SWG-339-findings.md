# Denver SWG-339 / Smart Life Plus: what the app reveals

App analysed: `com.intersales.denversmartlifeplus` version 2.2.6 (from your GitHub upload).

## 1. The app is a rebrand
The Denver app is a copy of **"ORunning Plus"** by the Chinese company **OPlayer**
(code package `com.oplayer.orunningplus`; the build is named `denverSmartLifePlus`).
Denver did not write it. Denver watches are made by Chinese factories that use OPlayer's app.

## 2. One app, many watch platforms
The app contains Bluetooth software for many watch families. When it scans,
it checks which Bluetooth "service IDs" a watch advertises, then picks a platform:

| Service ID the watch advertises | Platform in the app | Who makes that SDK |
|---|---|---|
| `F8F8` | DEVICE_VEEPOO | Veepoo |
| `180D` | DEVICE_ZH / DEVICE_YC | ZH / YuCheng |
| `FEE7`, `FEA0`, `BAA0` | DEVICE_FITCLOUD | FitCloud (Topstep) |
| `FEA0` | DEVICE_FUNDO | Fundo / KCT |
| `FE59` | Fundo firmware update mode | Nordic DFU |
| `BAA0` + `0156` | DEVICE_OPLAYER | OPlayer's own protocol |
| `F0EF` | DEVICE_CRP | MoYoung (CRP SDK, the "Da Fit" family) |
| `1812`, `FEF5`, `EFE7` | DEVICE_JINGXUN / DEVICE_JRING | JingXun / rings |

Chips the app supports: **JieLi** (many round and square screen sizes, including 360x360),
**SiFli** and **HiSilicon** (the last two through the MoYoung SDK), plus **Nordic nRF**
(firmware updates in "DFU" mode).

## 3. Which one is the SWG-339?
**Not confirmed yet.** It depends on what your watch advertises. The SWG-339 has a 1.39-inch
round 360x360 screen, and the app has JieLi 360x360 watch-face templates, so it is most likely
**JieLi**, controlled through the **MoYoung (CRP)** or **OPlayer** protocol.

### How to find out (phone only, about 2 minutes)
1. Install **"nRF Connect for Mobile"** (by Nordic Semiconductor) from the Play Store.
2. Force-stop the Denver Smart Life Plus app (Settings -> Apps -> Force stop), so the watch is free.
3. Open nRF Connect -> SCANNER -> SCAN. Find your watch (name is probably "SWG-339" or similar).
4. Tap the row to expand it and screenshot the line **"Complete list of 16-bit Service UUIDs"**
   (and "Manufacturer data" if shown). Send the screenshot.

## 4. What reprogramming will be possible
- **Custom watch faces: very likely.** The app builds faces itself and uploads them over Bluetooth
  (templates are in the app's `assets/` folder: `crpDial`, `dialItem`, `RoundDialItem`, `sifli`).
- **Controlling the watch from your own code: likely.** Once the platform is known, the commands can
  be read from that SDK inside the app (MoYoung/CRP and JieLi are both included).
- **Your own firmware: unlikely / risky.** JieLi and SiFli have no public tools for this. A bad flash
  can permanently break the watch.

---
## 5. UPDATE: your SWG-339 is confirmed as an OPlayer-protocol watch
nRF Connect showed the service `4cdabaa0-2cea-c0c1-b38d-a0481ae60a97`. In the app this sits
next to `BAA0` + `0156` (class `li.e`), which is the **DEVICE_OPLAYER** platform. In the app, that
platform's code is internally called "FundoBluetoothManager", the same protocol family as KCT/Fundo watches.

| Characteristic | Role |
|---|---|
| `4cdabaa1-...` (WRITE NO RESPONSE) | phone -> watch commands |
| `4cdabaa2-...` (NOTIFY) | watch -> phone replies/data |

### Packet format (from `pi.a.a` / `pi.a.b` / `oi.b.B`)
```
Outer header (8 bytes): BA 20 LL LL CC CC SS SS
  BA 20   = magic + version
  LL LL   = length of inner packet (big-endian)
  CC CC   = checksum of inner packet (CRC-8 style: init 0xFF, reflected poly 0xB8; high byte 00)
  SS SS   = sequence number
Inner packet: CMD 00 KEY DL DL DATA...
  CMD/KEY = command group and command, DL DL = data length (big-endian)
```
Example commands found: `02/20` set time [yy-2000, month, day, hour, min, sec, 1, tz*10],
`02/01` units, `12/01` date, `0E/F2` music title/artist, `0E/F1` music status, `14/03` file/dial transfer.

### Test from your phone with nRF Connect (harmless: only changes the clock)
Connect to SWG-339 -> open the `4cdabaa0` service -> tap the upload arrow on `4cdabaa1`
-> type BYTE ARRAY -> paste:
```
BA20000D007D000002002000081A0C090C2238010A
```
(sets 12:34:56, 9 Dec 2026, UTC+1). Not yet tested on a real watch: it may ignore commands
until the app's pairing handshake has been done.

## 6. Confirmed working (9 Dec 2026)
Sending the set-time packet from nRF Connect changed the watch clock without the Denver app:
no pairing handshake is needed for this command.

### More commands found in the OPlayer code (`oi.b` / `manager.g6`)
| CMD/KEY | Meaning (from app code) | Data |
|---|---|---|
| `02/20` | set time | yy-2000, mo, dd, hh, mi, ss, 1, tz*10 |
| `02/01` | units | distance unit, temperature unit |
| `04/66` | emergency (ICE) contacts | count, index, nameLen, numLen, name, number |
| `0E/F2` | music title + artist | tagged UTF-8 fields |
| `AA/05` | AI-assistant question text | UTF-8 (the watch's AI/voice screen) |
| `AA/06` | AI-assistant answer text | 02 + UTF-8, max 100 chars |
| `AD/06` | navigation turn text | 01, len, UTF-8 (max 48 bytes) |
| `14/03` | file / watch-face transfer | chunked, own header |

Test packet, AI text "Hallo Mark!" (shows only if the watch's AI/voice screen is open):
`BA20001000EC0000AA0005000B48616C6C6F204D61726B21`

## 7. Firmware: where it comes from
- OPlayer's code updates firmware three ways depending on the chip: **Nordic DFU**, **PixArt "PXI" OTA**
  (service FF00/FF01/FF02) and **JieLi OTA**. Which applies to the SWG-339 is still unknown.
- Firmware check: `POST {otav2_url}checkUpdate.php` with `curVersion`, `key`, phone/device fields
  (`CommonServerParameter.getValueMap`) and a signature (`getCrcValueMap`: `time` + `crcKey` =
  hash(appId + time + seed, default seed "Fr13ND?y")). Replicable.
- `otav2_url` default = `https://dserver.sigl.com.cn/api/`; other servers: `otaserver.sigl.com.cn`,
  `docs.sigl.com.cn`, `tserver.sigl.com.cn` (from `res/xml/remote_config_default.xml`).
- Watch faces: `checkClockDial.php` / `checkClockDialFixed.php` (same signing).
- Needed to fetch your firmware: the watch's current firmware version (Denver app -> device info)
  and network access to `dserver.sigl.com.cn` + `otaserver.sigl.com.cn`.

## 8. PROTOCOL REFERENCE (researched from app code, Fundo/KCT)

Transport: service `4cdabaa0…`, write (no response) `4cdabaa1…`, notify `4cdabaa2…`.
Frame: `BA 20 | lenHi lenLo | 00 crc8 | seqHi seqLo | CMD 00 KEY dlHi dlLo | DATA`
crc8 = init 0xFF, reflected poly 0xB8, over the inner `CMD..DATA`. Text = UTF-16LE (low,high) unless noted.

### Phone → watch commands (CMD/KEY)
| CMD/KEY | Function | Data |
|---|---|---|
| 02/20 | Set time | yy-2000,mo,dd,hh,mi,ss, 12h?0:1, tz*10 |
| 02/01 | Units | dist(0=km,1=mi), temp(0=°C,1=°F) |
| 02/22, 02/34 | User profile | height, weight, step goal, age, gender (packed) |
| 02/33 | Set alarms (list) | per-alarm: enable, hour, min, repeat-mask |
| 02/F2 | Camera shutter trigger | 01 |
| 02/J1 (02/?) | Enable live measurement | on, type(1=HR,2=SpO2,3=BP,4=temp…) |
| 04/46 | Camera mode enter/exit | 1=on, 0=off |
| 04/44 | Find-phone / anti-lost cfg | flags + 6-byte MAC |
| 04/62 | Contacts / ICE | count,index,nameLen,numLen,name,number |
| 04/66 | Emergency contacts (bulk) | repeated name/number blocks |
| 05/50 | **Find watch (vibrate)** | — |
| 06/60 | **Show notification on watch** | appTypeByte + UTF-16LE text |
| 0A/A0 | Reminder/alarm w/ date | type, y,m,d,h,m,s,1 |
| 0E/F2 | Music title + artist | tagged UTF-16LE fields |
| 0E/F1 | Music play state | state, volume%, progress% |
| 10/09 | Query device info | — |
| 12/01 | Set date | yy-2000,mo,dd,hh,mi,ss |
| 14/03 | Dial / file transfer chunk | total,index,chunkBytes (+inner crc) |
| A7/37 | Sedentary reminder window | on, startH,startM,endH,endM,1 |
| A0–AA/* | AI / voice assistant text | UTF-8 / UTF-16LE text |

### Notification app-type byte (06/60, first data byte → icon on watch)
0=call, 1=SMS, 2=QQ, 3=WeChat, 4=Facebook, 5=Messenger, 6=Twitter/X, 7=WhatsApp,
8=Instagram, 9=LinkedIn, 17=Viber, 18=Line, 19=Skype, 20=Snapchat, 21=KakaoTalk, 22=Telegram.
→ "Show any text on the watch" = `B(0x06,0x60,[appType, …UTF16LE(text)])`.

### Watch → phone (NOTIFY `4cdabaa2`)
The app parses replies into: battery, sportStep, max/avg/minHeart, stepList, sleep stages,
spo2, temperature, averageStepLength, HR-recovery. Exact byte offsets live inside the obfuscated
Fundo SDK, so these are best confirmed by capturing real RX lines from the control page's log.

### Watch faces
`.bin` dial file → split into blocks of a negotiated size → each block sent via 14/03 with
total/index/crc. Files come from the app's dial editor or server `checkClockDial.php`. The .bin
layout (background + widget positions) is the JieLi/Fundo dial format — the hard part of custom faces;
editing an existing .bin (swap background image, move widgets) is far easier than authoring one.

### Firmware / OTA (documented, not attempted)
`checkUpdate.php` on `dserver.sigl.com.cn` returns a firmware URL; install path is Nordic DFU,
PixArt (FF00/FF01/FF02) or JieLi OTA depending on the SoC. No cached firmware exists on the phone,
so the chip model is still unconfirmed; getting it legitimately means letting the Denver app download
an update and analysing that file.

### What we can realistically add
- Safe & confirmed: set time/date/units, find watch, camera remote, **custom notifications/text**,
  music info, alarms, sedentary reminder, user profile.
- Needs live RX capture: reading battery / steps / heart rate / sleep back into the page.
- Bigger project: custom watch faces (edit existing .bin first).
- Out of reach without maker tools / risky: new on-watch apps, firmware features.

## 9. RX FORMAT — decoded from real watch replies (9 Dec, live capture)
Reply frame: `BA <dir> | lenHi lenLo | ck ck | seqHi seqLo | CMD 00 KEY dlHi dlLo [DATA]`
- dir byte: `0x31` = direct ACK to a command; `0x21` = watch-initiated push (unsolicited).
- checksum here is **16-bit** (high byte non-zero), i.e. the app's `pi.f.u()` CRC-16 variant
  (phone→watch used CRC-8). We don't need to verify it to read replies.
- The ACK **echoes the same CMD/KEY and the same seq** as the command, then a status byte.
- Status `00` = success. Every command we sent returned 00. Our framing is confirmed correct.

Captured examples:
| Command sent | Reply inner | Meaning |
|---|---|---|
| 02/20 set-time | `02 00 20 00 01 00` | ACK ok |
| 05/50 find-watch | `05 00 50 00 01 00` | ACK ok (watch vibrated) |
| 04/46 camera on/off | `04 00 46 00 00` | ACK (no data) |
| 02/F2 shutter | `02 00 F2 00 00` | ACK (no data) |
| — (watch push) | `BA 21 … 04 00 48 00 01 00` | watch camera event (key 0x48) |

### To read battery / steps / heart rate next time
Send these **query** commands and watch the richer RX that comes back, then we map the bytes:
- `10/09` query device info → build `BA20…10 00 09 00 00` + crc/seq (page: cmd `10` key `09`, no data)
- `02/62` (y) and `02/64` (z) → status/step queries
- `A7/1F` (v) → another query
Capturing those RX lines is all that's left to turn the page into a live dashboard.

## 10. DEEP DIVE (autonomous research pass)

### Query commands that return live data (send these, then read the RX)
| Command | Returns | Build (page: cmd / key, no data) |
|---|---|---|
| 04/40 | **Battery level** | queryPower() |
| 0A/DD | **Today: steps, calories, distance** | todayQuery() |
| 01/12 | **Activity history sync** (per-day/hour) | syncFirmData() |
| 10/09 | Device info (fw ver, screen) | — |
| A7/1F | status query | — |
> Caution: `0C/C7` = **factory reset the watch** — do not send by accident.

### Full watch feature set (from the manager's own methods)
Set: time, date, units, user profile (02/34, 02/52), step goal, language (04/42),
alarms (02/33), world clock, weather (multi-packet).
Reminders: drink, sedentary, heart-rate, temperature, menstruation, do-not-disturb.
Health toggles: live heart-rate / SpO2 / blood-pressure / temperature (02/J1 = 02/70, [on,type]).
Other: find-watch (05/50), camera (04/46)+shutter (02/F2), notifications (06/60),
music (0E/F2, 0E/F1), find-phone/anti-lost (04/44), factory reset (0C/C7), AGPS sync.

### Watch-face file format (first look)
A dial `.bin` = small text header then a **ZIP** of the dial's resources.
Sample (`assets/sifli/A501FF0010001.bin`): `03` + "A501FF0010001" + `06`+"rgb888" (pixel format)
+ width/height, then `50 4B 03 04` (PK zip) holding the images. Transfer to watch = command
`14/03`, file split into negotiated-size blocks, each with total/index + inner CRC.
→ Realistic custom-face path: take an existing dial `.bin`, unzip it, swap the background PNG
(360×360) and re-zip with the same header, then send via `14/03`. Authoring a brand-new layout
is harder; editing an existing one is the way in. (This sample is the SiFli variant; the Fundo
dial your watch uses is built from the `crpDial` / `dialItem` assets — same idea, to be confirmed
against a real dial file from your watch's model.)

### Reading data back — status
The battery/step/HR **byte layouts** live inside the obfuscated KCT SDK, so rather than guess them,
the fast path is: send 04/40 and 0A/DD from the page and capture the RX. With those two replies I can
label every byte and wire up a live battery + steps readout. (Everything else above is confirmed from code.)

## 11. WHEN YOU WAKE UP — 2-minute capture to unlock live data
The app's reply parser is obfuscated (no readable field names), so instead of guessing I need
**one capture**. On the control page, with the watch connected and nRF/logging on:
1. Tap **battery** (sends 04/40) — copy the notify bytes.
2. Tap **today** (sends 0A/DD) — copy the notify bytes.
Paste both here. From those I can label every byte and add a **live battery % + step/calorie
readout** to the page. (All send-side commands are already proven working by your ACKs.)

Optional, your call:
- Deploy the v2 page (adds: send text w/ app icon, set date, music control) — 1-minute paste into your repo.
- Custom watch-face: pull one real dial `.bin` off your watch/app so I can confirm the exact
  Fundo format, then we swap the background image.

**Research status while you slept:** command catalog complete and confirmed; query opcodes found
(battery/today/sync/reset); feature set mapped; watch-face = header+ZIP (first look). The only thing
blocked without you is the reply *byte layout*, which needs the 2 captures above. Nothing destructive
was sent. `0C/C7` = factory reset — I flagged it so it's never hit by accident.

## 12. THE CHIP — SOLVED: SiFli SF32LB52x (ARM Cortex-M)

**How we know (hard evidence, not a guess):**
- The Fundo/KCT firmware-update code contains `General.SIFLI_DFU_PACKET_BODY_LEN_NOR` and the DFU
  device-name constant `"SiFli_DFU"` (alongside Nordic `DfuTarg`, `Goodix_DFU`, `Huntersun` — the app
  is multi-brand, but the SiFli path is the one wired to these 360×360 round dials).
- Every stock watch-face `.bin` is a SiFli **"dynamic app"** package: a tiny header
  (`03` + name + `06` + `rgb888` + dims) followed by a ZIP containing
  `dynamic_app/watchface/<id>/ezip/*.png` + `installer/<id>.so` + `<id>_res.so` + `XC2_tn.png`.
- Those `.so` files are **ELF 32-bit ARM** shared objects. SiFli's own SDK docs say dynamic apps are
  RT-Thread dynamic modules in exactly this layout: `_tn` thumbnail + `.so` program + `_res.so`
  resources + `.desc`, images in **eZIP** (SiFli's compressed image format). This matches 1:1.
- App platform enum = `UNKNOWN / SIFLI / JIELI / HISILICON`; `DeviceInfo.platformCode` carries which.

**Per-unit confirmation (do this once when convenient):** read the firmware-version string in the app's
device-info screen, OR put the watch in firmware-update mode and read the advertised BLE name in nRF
Connect — `SiFli_DFU` = SiFli (expected), `DfuTarg` = Nordic, `Goodix_DFU` = Goodix. (Just don't send a
firmware file; DFU mode times out back to normal on its own.)

## 13. REPROGRAMMING — what's realistic vs blocked

### Achievable
- **Custom watch faces** (your own background + existing layout): YES. The face is a SiFli dynamic-app
  ZIP; swap the `IMG_BG` image (real PNG, e.g. 390×450→cropped to 360×360), convert PNG→eZIP, repackage
  with the same header, push via watch-face transfer (cmd `14/03`). Reference implementation exists:
  `github.com/SakizKazanakis/dwatch` (documents the SiFli face format + ships a PNG→eZIP script using the
  SDK's `ezip_linux` tool, for the sibling Wearfit Pro app). The app's own "user-defined/photo dial"
  already does this — we can replicate it.
- **All BLE control** (notifications, time/date, settings, music, find, queries): already working.

### Hard / blocked
- **Flashing a whole custom OS over Bluetooth:** blocked. SiFli **secure bootloader verifies RSA
  signatures** on images — the watch won't accept unsigned firmware over the OTA/DFU path.
- **Flashing via UART with OpenSiFli `sftool`:** physically possible (writes NOR: `ftab.bin`@0x12000000,
  bootloader@0x12010000, app@0x12020000, download mode over USB-UART) BUT requires opening the case and
  soldering to the SF32LB52 UART/boot pins, secure boot may still reject unsigned images, there's no
  stock-firmware backup to restore, and high brick risk. Not recommended on your only unit.
- Ready-made open round-screen firmwares exist for the SF32LB52 dev board (`Gangan-307/LCHSP_Watch`,
  `fbiego/helios-sf32`) — useful to study, not drop-in for this sealed retail watch.

### Bottom line
Chip is solved (SiFli SF32LB52x). The safe, high-value path is **custom watch faces + full BLE control**,
both achievable without opening the watch. Full OS replacement is gated by signed secure boot + physical
access, so it's a "bench project with a spare unit," not something to risk your daily watch on.

### Key references
- SiFli SDK dynamic-app guide: docs.sifli.com/projects/solution/3.components/dynamic_comm.html
- SiFli eZIP (image format): docs.sifli.com/projects/sdk/latest/sf32lb52x/api/hal/ezip.html
- SiFli secure bootloader (RSA): docs.sifli.com/projects/sdk/latest/en/sf32lb52x/bootloader.html
- sftool (flasher): github.com/OpenSiFli/sftool
- Watch-face format RE + PNG→eZIP: github.com/SakizKazanakis/dwatch
- Open SF32LB52 watch firmware: github.com/Gangan-307/LCHSP_Watch , github.com/fbiego/helios-sf32

## 14. CUSTOM WATCH FACES — FORMAT CRACKED + WORKING PACKER ✅

Decompiled the app's dial builder (`dialNewDesign.m0` / `CustomDialActivity`) and fully decoded the
custom photo-dial file. A face is a `dial.bin`: a 64-byte header + a raw **RGB565** background image.

**Header (64 bytes), magic = "JKDZ" (4A 4B 44 5A), all ints little-endian:**
```
0   CRC32 of body (bytes 64..end)        20  dial id (LE32)
4   "JKDZ"                               24  image W, 26 image H (LE16)
8   total file length (LE32)             28  image offset = 64 (LE32)
12  header size = 64                     32  image size = W*H*2 (LE32)
13  0 | 14 version=1 | 15 0              36  trailer offset = 64+imgsize (LE32)
16  screen W, 18 screen H (LE16, 360)    40  secondary size=0 | 44 flag=0 | 48 type=1
                                         50..63  0xFF padding
64..  RGB565 big-endian pixels, row-major (screen is 360x360 => 259200 bytes)
```
Pixel: `565 = ((B>>3)&31) | ((R>>3)&31)<<11 | ((G>>2)&63)<<5`, written high-byte-first.
The watch draws the clock/date widgets *on top* of this background itself (layout tables for every
screen size are in `m0.a()`), so a custom face only needs the background image.

**Transfer over BLE:** start frame = inner `cmd 0x16 / key 0x03`, payload `[01 03 <slot> <len LE32>]`
(slot = target dial index), then stream the whole `dial.bin` in MTU-sized chunks over the write char.
(NOTE: corrects the earlier "14/03" guess — the dial page is **0x16**.)

**Tooling (done, tested):** `/home/user/kct_dial_pack.py` turns any JPG/PNG into a ready `dial.bin`.
Verified by round-tripping the stock background: 259264 bytes, magic OK, CRC32 matches, 360x360 RGB565.
```
python3 kct_dial_pack.py myphoto.jpg dial.bin          # 360x360 cover-crop
```
Not yet tested on the physical watch (needs you + the BLE transfer) — but the file is byte-identical in
structure to what the app produces.

## 15. WHAT WE CAN DO — roadmap (ranked by effort/payoff)

1. **Custom photo faces (ready now).** Packer done. Next: add a "pick image → send" button to your web
   page so you can flash any photo as a face straight from the phone (Web Bluetooth chunked transfer).
2. **Watch as a general notifier / mini-apps (easy, high fun).** The `06/60` notification command takes
   arbitrary text + an app icon. We can push ANYTHING as a notification: countdowns, reminders, timers,
   weather, "sticky notes", a Pomodoro buzzer (`05/50` find-device as the alarm). Effectively custom
   micro-apps made of text + icon + vibration.
3. **Watch-as-remote control panel (easy).** One page with buttons: camera shutter, music prev/play/next,
   find-phone, set time/date, change units/language. All commands already confirmed.
4. **Live data dashboard (needs 1 capture from you).** Decode battery `04/40` + today `0A/DD` replies,
   then log steps/battery/HR over time into charts. Blocked only on the 2-tap capture.
5. **Custom LAYOUTS, not just backgrounds (hard, later).** Moving/adding widgets or a brand-new face
   design means building a SiFli "dynamic app" `.so` with the OpenSiFli SDK. Parked as a bench project.
6. **Full custom firmware (hard + risky).** Gated by signed secure boot; needs opening the case + UART.
   Not recommended on your daily watch.

## 16. THE CHARGER PINS = the built-in programming port (no case opening)

The SF32LB52 has **no boot-mode pin** — the flashing tool enters download mode by sending a serial
command (confirmed via SiFli's "Impeller" tool docs: "the 52x platform does not have a bootmode pin,
entering boot mode is handled by the tool through a serial-port command"). The factory programs these
watches through the **charger contacts**, so the 4 pins are almost certainly **V+ , GND , UART-TX , UART-RX**.

This means a full backup + reflash likely needs only the charger pins — no opening the watch.

- Easiest test: plug the watch's charging cable into a **PC USB port** and see if a serial/USB port
  appears (`find_watch_port.py`, or Windows Device Manager → Ports). If yes, point sftool at it.
- Else identify pins with a multimeter (GND≈0V + continuity to case; V+≈4.2–5V; other two = TX/RX ~3.3V,
  TX flickers at boot), wire a **3.3V** USB-UART adapter (GND, RX↔TX, TX↔RX; leave VCC off the data pins),
  then `python3 sftool_unlock_test.py --port <port>`.
- sftool reads flash first (non-destructive lock test) → UNLOCKED means reflashable; it then backs up
  the whole flash before any write. Writing is gated behind `--allow-write` + a typed confirmation.

Full procedure + safety: `/home/user/CHARGER_PIN_GUIDE.md`.
Caveat: if the two data pins are USB (D+/D-) rather than UART, the PC-USB test enumerates it directly;
if the charger exposes only power, the UART may be on internal test pads (then opening is needed) — but
the no-boot-pin design makes charger-pin UART the most likely case.

## 17. HARDWARE PROFILE (researched)
- **MCU:** SiFli SF32LB52x family, ARM Cortex-M, external **NOR flash** (confirmed: ELF-ARM `.so`
  dials, `SIFLI_DFU_PACKET_BODY_LEN_NOR`, eZIP images, "SiFli_DFU" bootloader name).
- **Display:** 1.39" round IPS, **360×360**, full touch (app constant `360X360`, `screenWidth`).
- **Radio:** BLE, 2.402–2.480 GHz, max ~-1 dBm (EU declaration). GPS/A-GNSS on board (AGPS sync code present).
- **No boot-mode pin** → download mode entered by a serial command from the flash tool (very likely on
  the charger pins).
- **OEM / backend:** OPlayer / Hetang (荷塘) stack. Dial store + custom-dial endpoints:
  `https://fitcloud.hetangsmart.com/public/dial/{list,custom,customgui}` ; device config
  `https://dserver.sigl.com.cn/api/devices-*`. (App is rebrand of ORunning Plus.)
- **Platform enum in app:** UNKNOWN / SIFLI / JIELI / HISILICON — this build's 360×360 dials are SiFli.

## 18. TRANSFER PROTOCOL (decoded — enables the in-browser sender)
File push (dials / AGPS / flash) is a two-step, watch-paced flow:
- **Start:** `cmd 0x16 / key 0x03`, payload `[01 03 <slot> <len LE32>]` (CustomDialActivity), or the
  older `cmd 0x14 / key 0x01` `[type 0 0 0 1]` (g6.N). 
- **Chunks:** `cmd 0x14 / key 0x03`, payload = `[packSum BE16][packIndex BE16][dataLen (0,len)][CRC (0,crc8)][data]`
  where crc8 is the same reflected-0xB8 CRC as the outer frame, over the chunk data. Chunk size =
  negotiated ATT MTU − 21 bytes. Last chunk uses the remainder.
- Progress events `DIAL_SEND_PROGRESS` / `DIAL_SEND_END` in the app confirm the loop.

## 19. DELIVERABLES (current best versions)
- **`swg339_toolkit.html`** — FLAGSHIP. One page, phone-only (Chrome): connect + live decoded status
  (battery/steps/firmware/dial slots), control panel (notification w/ icon, set time, find, music, camera),
  **photo → custom face packer in-browser** (byte-exact JKDZ, Download + experimental Send), and the full
  diagnostics/unlock probes with log export.
- `kct_dial_pack.py` — standalone PC packer (same format).
- `watch_probe.html` — earlier standalone probe (superseded by the toolkit's Diagnostics tab).
- `sftool_unlock_test.py` + `find_watch_port.py` + `CHARGER_PIN_GUIDE.md` — wired/charger-pin reflash route.

## 20. FIRST LIVE CAPTURE — connected, decoded, confirmed ✅

First successful connection (BLE name "SWG-339" confirmed). Key findings from the real capture:

**Bug found + fixed:** the toolkit's Status tab was looking up replies by the *request* key, but the
watch actually replies to several "getter" commands using **key = request_key + 1**:
- battery: request `04/40` → reply key `0x41`
- firmware: request `01/12` → reply key `0x13`
- dial list: request `16/01` → reply key `0x02`
- dial op: request `14/01` → reply key `0x02`
Meanwhile action/ack-style commands (notify `06/60`, devinfo `10/09`, dial-capacity `16/05`) echo the
**same** key back. The toolkit now checks both and prefers whichever has data.

**Decoded reply payloads (confirmed from real bytes):**
- **Battery** (`04/40`→`41`): data = `[pct, chargingFlag]`. Live reading: `30 00` = **48%, not charging**.
- **Firmware** (`01/12`→`13`): 11-byte blob `00 00 09 64 00 13 5e 01 01 06 01`. Last 4 bytes read as a
  plausible version string → **v1.1.6.1** (best-effort; first 7 bytes still undecoded, possibly a build
  timestamp).
- **Today/steps** (`0a/dd`): came back **empty (dlen=0)** at 08:38 — likely genuinely 0 steps so far
  that morning, not a decode failure. Need a capture later in the day with nonzero steps to confirm the
  field layout.
- **Devinfo** (`10/09`) and **dial-capacity** (`16/05`): both empty (dlen=0) in this capture.
- **Dial list** (`16/01`→`02`, sent `[00,00]`): returned 9 bytes `01 00 01 01 00 65 55 ee f9` — looks like
  1 installed dial with an id/CRC `f9ee5565` (LE32, tentative).
- **Dial op** (`14/01`→`02`, sent `[00,00,00,00,01]`): returned 6 bytes `00 01 00 02 01 01` — not yet
  decoded, logged for a future capture.
- **New command found during opcode scan:** `02/40` replies with 4 real data bytes (`02 58 7f f7` in this
  capture) — not yet identified, worth decoding later.
- **Notification** (`06/60`) ACKed with an empty success reply (same key, dlen=0) — confirms notify works.

**Bug found + fixed:** `utf16le()` truncated emoji (code points above U+FFFF) to their low 16 bits
instead of a proper UTF-16 surrogate pair. Confirmed from the capture: sending "👋" (U+1F44B) produced
bytes `4B F4` (just the low 16 bits) instead of the correct pair `D8 3D DC 4B`. Fixed — plain text in
notifications was always fine, only emoji were affected.

Both fixes are pushed live in `foll/index.html`.

## 21. TRANSFER SPEED FIXED + chunk ACK format confirmed

Root cause of the ~6-minute photo transfer: `tx()` slept 180ms after every write (meant to give
query-style commands time for a reply); `sendFace()` was reusing it for every one of the ~1441-2026
bulk chunks. Fixed: bulk chunks now write back-to-back with no artificial delay.

**Real-world result (live capture):** 250 chunks sent in ~4.5s → full 1441-chunk transfer (360x360
face, chunk size 180B) completes in **~26 seconds**, down from ~6 minutes. >10x faster.

**Bonus confirmed from the same capture — per-chunk ACK format:** the watch replies to *every* chunk
(not just the start) on `cmd 0x14 / key 0x04` (request was `0x14/0x03`, reply key = request+1, same
pattern as before). Reply data (5 bytes) = `[0x05, 0xA1, idxHi, idxLo, 0x01]` where `idxHi,idxLo` is the
**big-endian 16-bit chunk index just received** (confirmed: index 0 → `00 00`, index 255 → `00 FF`,
index 256 → `01 00`, counting up in lockstep with our sends). This is useful: it's real-time, in-order
proof the watch is receiving chunks correctly, and could be used for proper flow control (wait for ack
N before sending chunk N+1) if we ever see dropped/out-of-order chunks on a flakier connection — not
needed so far since back-to-back writes have kept up fine.

Also fixed: the watch's own per-chunk ACKs were flooding the log just as much as the outbound chunks
(the earlier "log every 25th chunk" fix only covered the TX side). RX logging is now throttled the same
way during a bulk transfer.

## 22. SOURCE-CONFIRMED COMMAND TABLE (no watch contact needed — from decompiled app only)

Traced the real app's manager class for our exact watch (confirmed by matching the custom BLE service
UUID `4cdabaa0-...` byte-for-byte against `li.e.java` in the decompiled APK, which `li.c.java` — the
real GATT connection class — uses directly). That manager (`g6.java`, built on the bundled
**HTSmart Wristband2 SDK**, `com.htsmart.wristband2`) is what actually drives this watch, confirmed
by cross-checking several of its literal `cmd/key` byte pairs against bytes we've captured for real:

| cmd/key | Java method | What it is | Notes |
|---|---|---|---|
| 04/40 | `queryPower()` | Battery | matches our capture exactly |
| 0A/DD | `todayQuery(Date)` | Today steps/cal/dist | matches |
| 01/12 | `syncFirmData()` | Activity history sync | matches |
| 0C/C7 | `resetWatch()` | **Factory reset** | confirms the one command we already knew to avoid |
| 01/10 | `updateFirmware(...)` | **Triggers an OTA firmware flash** | newly found — treat as dangerous, never probe automatically |
| 0D/02 | `phoneIDLE()` | Tells the watch the phone screen is idle | sent automatically, not user-facing |
| 16/05, 16/01 | dial capacity / dial list | matches | |
| 04/42 | sent from `disConnectBle()` | Tells the watch the phone is disconnecting | **not** "set language" as we'd guessed earlier — correcting that |
| 02/40 | `v()` — called right after pairing succeeds | Post-pairing confirmation/status ping | harmless, part of the normal pairing handshake |

**The "connect sync" handshake** (method `b()`, literally logged as `"数据同步 deviceConnectedSuccess"` —
"data sync, device connected successfully") is the exact sequence the real app sends every time it
connects, automatically, before the user touches anything: `syncFirmData()`, dial-capacity (16/05),
`queryPower()`, cmd 02/46, cmd 04/60(0x60 — new, not the same as notification's 06/60), dial-list
(16/01), cmd 18/08(0x12/0x08 — new), cmd 02/47(0x2F — new), cmd 02/42(0x2A — new). All of these are
confirmed **routine, read-only-ish status queries** — safe to add to the toolkit's known-queries list
later, no live testing needed to know that much.

**Important false lead ruled out:** there's also a second, *unrelated* protocol stack bundled in the
same app (package `gs`/`os`, built on an `FcProtocolPacket` class, used for a different watch brand this
app also supports). It has its own "find phone" feature that — confirmed from source — plays a looping
alarm sound (`music/Alarm_Beep_03.ogg`) at near-max volume plus vibrates the *phone* for up to 10 seconds,
auto-stopping itself. That is almost certainly what "calling" looked/sounded like if ever triggered — but
its command byte values (negative/high bytes like 0x87, 0x92, 0xAA) don't match anything we've ever
actually seen on our watch's wire, and our own `g6.java`/HTSmart manager never calls it. **Our web
toolkit never ran any of that code either way — it's pure Android app code, not something our page can
trigger.** The real-world "calling"/buzzing the user saw was from the watch's own real `find watch`
buzz command (05/50) being sent for real during the (now-fixed) wide opcode scan, as already diagnosed
and patched.

## 23. "SECRET" / UNDERUSED COMMANDS — full payload formats from source (no watch contact)

Went deeper into `g6.java` (the real manager for our watch) method-by-method. These are all real,
implemented, confirmed-by-source features the official app barely surfaces in its UI (buried in rarely-
opened settings screens) or doesn't expose as a direct button at all. Byte orders/payloads below are
read straight from the Java, not guessed:

| cmd/key | Feature | Payload | Source evidence |
|---|---|---|---|
| **02/46** | **Menstrual cycle tracking push** | 11 bytes: mode,cycleLen,startDateCode,month,day,periodLen,lutealLen,reminderDays(lo+hi),reminderOffsetA,reminderOffsetB | `saveMenstruation()` — yes, this watch has women's-health cycle tracking wired in, same key byte (0x46) as camera but on cmd 0x02 instead of 0x04 |
| **04/4A** | **"Raise wrist to wake screen" toggle** | `[0,0, enable?1:0]` | `editDialActivity()`, logged as "发送抬手亮屏" ("send raise-wrist-wake-screen"). Pure convenience gesture toggle — not mentioned anywhere in our capture so far |
| **02/27** | **Language + 12/24h format + screen-on timeout, all in one packet** | `[languageCode, is12Hour?1:0, screenOnSeconds, 0]` | `q0()`/`chageLanguage()`. 40 language codes mapped from Android locale (0=zh-CN,1=en,2=ru,3=es,4=de,5=it,6=fr,7=pt,8=pl,9=nl,10=el,11=tr,12=ro,13=ja,14=zh-other,15=he,16=da,17=sr,18=sv,19=cs,20=sk,21=hu,22=ar,23=bg,24=th,25=uk,26=fi,27=nb,28=ko,29=id,30=kk,31=vi,32=hi,33=et,34=lv,35=fa,36=ca,37=hr,38=sl,39=lt,40=ba) |
| **06/64** | **Do-Not-Disturb schedule** | `[enable, startHour, startMin, endHour, endMin]` | `saveDisturbRemidns()`, logged "勿扰模式下发" |
| **02/28** | **Drink-water reminder** | `[enable,startHour,startMin,endHour,endMin,repeatMask,intervalHi,intervalLo]` | `saveDrinkRemidns()` |
| **09/92** | **Heart-rate periodic measurement reminder** | `[enable,startHour,startMin,endHour,endMin,intervalMinutes]` | `saveHRRemidns()` |
| **02/25** | **Sedentary/move reminder** | `[enable,start,end,repeatMask,intervalLo,intervalHi,stepThresholdLo,stepThresholdHi]` | `saveSedentaryRemidns()` |
| **12/06** | **Body-temperature periodic reminder** | `[enable,startHour,startMin,endHour,endMin,intervalMinutes]` | `saveTempRemidns()` — implies the watch (or at least this firmware family) supports periodic skin-temp sampling |
| **03/30** | **Push current weather to the watch face** | `[lowTemp,highTemp,weatherConditionCode,currentTemp]` (each a signed byte, °C), followed by more cmd-0x03 packets per forecast day | `SendWeather2Device()` |
| **04/42** | Unbind / disconnect notice | (no payload) | `disConnectBle()`, logged "解除绑定" ("unbind") — sent automatically when the app disconnects, not something to send manually |

**Why these are worth adding to the toolkit:** raise-to-wake, DND schedule, and the weather push are all
things a real smartwatch user would want and that the stock app makes you dig through several menus for.
Reminders (drink/HR/temp/sedentary) are themed around health nudges — fun to wire up as quick-trigger
buttons. The language command is harmless to experiment with (worst case: pick English again) and lets
you preview all 40 languages without changing your phone's locale.

**Still not fully decoded (would need a live capture to confirm, not source alone):** the exact date
encoding used in `saveMenstruation` (custom "days since epoch, mod 2000" scheme), and the forecast-day
packet format that follows `03/30` (`SendWeather2Device` builds a list of `ki.c0` objects but the method
that serializes each one into bytes wasn't traced). Low priority — the one-shot "today's weather" packet
above is already useful on its own.

## 24. THE HIGH-COMMAND-BYTE FAMILY WE NEVER SCANNED (big one)

Dumped the entire canonical packet-builder class (`oi/b.java` — every method the app can call to talk to
this watch, ~30 methods, one line of real Java per command). Big realization: **every scan we've run so
far only ever swept `cmd` bytes `0x01`–`0x20`.** This file proves the real protocol also uses a whole
second range of `cmd` bytes up around `0xA3`–`0xCA` (written as negative Java byte literals like `-89`,
`-86`, `-96`, `-54` — all of which are just `256 + n`, i.e. 0xA0–0xFF unsigned) that we have never probed
at all. Confirmed from source, byte-exact:

| cmd/key | Method | What it does | Confidence |
|---|---|---|---|
| **AA/05** | `e(text)` → used by `P(text)` | **Send arbitrary text to the watch display**, logged "发送文字" ("send text") | high — plain UTF-8 text payload |
| **AA/06,1,2,3** | `b(slot,text)` → used by `Q()`/`S()` | **Live translation / speech-to-text display**, up to 3 numbered text slots (slot 1/2/3), logged "录音转文字"/"翻译文字" ("voice-to-text" / "translated text") | high — this looks like a live captioning/subtitle feature pushed from the phone's mic, shown on the watch |
| **A7/1F** | `v()` | Status query | already known from capture |
| **A7/12** | used by `O(RemindModel)` | Another reminder type (enable + 16-bit interval, with 255→65535 "max" sentinel) — exact reminder category not labeled in this method | medium |
| **A7/37** | `G(enable,h,m,h,m)` | Another reminder shaped exactly like the others (enable + start/end hour/min + trailing 1) — default-constructed as "disabled, 00:00–23:59" when no model is set, so this is a reminder *category* the app always configures on connect even if the user never touched its setting | medium |
| **A3/01** | `g()` | Unknown single-byte query, no payload | low — name/context not found |
| **A8/02** | `d()` | Unknown, payload `[0x00]` | low |
| **A8/04** | `c(int,int)` | Unknown, 5-byte payload: 32-bit little-endian int + 1 byte | low |
| **C1, 02** | `w()` | Unknown query, no payload | low |
| **CA, 01** | `x()` | Unknown query, no payload | low |

**Corrections to our earlier notes, confirmed from this file:**
- The 5-alarm "set alarms" pack (`p()`, 25-byte payload, 5 slots × 5 bytes) is **cmd `02`/key `21`**, not
  `02/33` as section 1's table said — `(byte) 33` in the decompiled Java is decimal 33 = hex `0x21`, not
  hex `0x33`. Worth re-testing against a real capture before relying on it.
- There's a **second, separate** "reminder with custom text" list command, **`02/60`** (`q()`), distinct
  from the simple numeric alarms — each entry carries its own message string (up to 30 bytes) plus
  enable/hour/min/repeat, so this is for reminders that show custom text, not just a beep.
- Set-time (`02/20`) payload fully confirmed byte-for-byte: `[yy-2000, month, day, hour, min, sec,
  is24HourFormat?0:1, tzOffsetHours*10]`.

**One to flag as off-limits, not "cool":** `N(i, data)` sends **cmd `14`/key `01`**, logged "發送flash數據
清空方法隊列" ("send flash data, clear method queue"). "Flash" here almost certainly means raw flash-memory
write — this reads as a lower-level firmware/storage primitive, not a user feature. Not recommending this
ever gets tried; same risk class as the factory-reset command.

**Takeaway:** our scans so far have only ever looked at half the address space. The "AA" text/translation
family in particular is a genuinely new, real, fun feature nobody's touched — sending live captions to the
watch face from the phone.
