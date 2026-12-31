# Report an issue

Search [existing issues](https://github.com/wjdob/lineageos-realmegt2pro/issues) and [known problems](RELEASE_NOTES.md) first. Add details to a matching report or [choose a form](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose).

| What happened | Form |
|---|---|
| Phone freeze, shutdown or data loss, even in a single app | ROM. Skip repeat tests. |
| Boot, recovery, hardware, Google integration or a problem across apps | ROM |
| Problem with a Realme port from this project | Camera, Photos or Clock |
| Problem in one other app, even if the cause is unclear | Third-party app compatibility |

Include `[24.0]` or `[23.2]` and a short symptom in the title. Give the build, app version, device setup, steps, expected result, actual result and frequency. Keep each report to one problem. Maintainers add the version label.

## If one app is affected

When convenient, compare the same action in another app under similar conditions. For a speaker issue in Wire, try another internet calling app with the same audio output. Mention any previous result on stock Realme UI or an earlier build. Skip comparisons that require a reset, reflash or account change.

A working comparison helps narrow the problem. A ROM change can still affect just one app. If the same app version also fails on stock or another phone, contact the app developer first. Link an existing report if you have one. Mention any failure that began after an OTA with the app unchanged.

Share only short, redacted logs or screenshots. Remove account details, messages, credentials, device identifiers and personal media. Keep partition backups private.

## If the screen stays dark

Skip repeat tests. Note the time and time zone, battery level, any charger or accessory, whether sound or vibration continued and whether you held Power to restart.

On Android 17, if a computer already has ADB access, you can run [wake_check.py](tools/wake_check.py) with Python 3 and `adb` on your PATH. Use one phone with ordinary USB or Wireless debugging. Run it while the screen is dark if possible, or once the phone is available again.

```sh
python tools/wake_check.py
```

For an intermittent problem, add `--compare` while the phone works. Leave the window open and press Enter if it happens again naturally. The check waits on the computer without polling the phone. Use the same phone for both readings.

Review the summary before sharing. Say whether the screen lit up, froze or stayed dark. Android can report `screen_ready=true` while the backlight is still changing. A question mark means the reading was unavailable. A lost ADB connection alone cannot confirm a shutdown.

## If fingerprint setup fails or double tap does nothing

On Android 17, you can check what Android reports without trying another unlock or wake. Use Python 3 and `adb` with one authorised phone, ordinary debugging and the main user. Run [phone_check.py](tools/phone_check.py) in Android.

```sh
python tools/phone_check.py device
```

Share the three short result lines after reviewing them. Keep your PIN, fingerprints and settings unchanged. A running service alone cannot confirm the sensor is ready.

## If adaptive brightness jumps

On Android 17, you can record 20 seconds of display readings with [phone_check.py](tools/phone_check.py). Use one authorised phone with adaptive brightness already on. Skip this check if the phone has been shutting down or the light change is uncomfortable.

```sh
python tools/phone_check.py brightness
```

Keep the screen awake. Move from shade into room light when prompted. Note roughly when you saw the jump. The readings cover software requests on the main screen. Dashes mark missing readings.

For code contributions, use the relevant [source repository](SOURCES.md).
Feature requests should explain the use case and desired result.
