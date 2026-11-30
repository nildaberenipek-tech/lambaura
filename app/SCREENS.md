# App screens

One page (`index.html`); each screen is a `<section>`, only one is visible at a time.
Everything is stored on the phone (`localStorage`). Text is translated through `i18n.js` (English, Turkish).

| Screen | What it does |
|---|---|
| Splash | Logo grows in, name and slogan slide in (skipped with Calm display or reduced motion) |
| `consent` | First launch only: why each permission is needed; one tap asks for motion and location |
| `settings` | Safety plan: language, name and address, doctor's seizure profile, sound sensitivity, doctor contact, people to contact, message app, emergency number, automatic alerts (ntfy family code), check-in times, code word with Siri / Bixby / Google Assistant guides, phone SOS guides, calm display |
| `home` | Sleep mode status, monthly report reminder, big "Start sleep mode", six tiles: aura, diary, log, doctor report, real recording, practice |
| `sleep` | Dark screen, clock, live movement bar, live seizure score, keep-awake note, demo mode, simulate, stop |
| `countdown` | "Are you OK?" ring (20 s after a detected seizure, 60 s after an aura; both adjustable) |
| `alert` | Automatic alert status, one-tap call to the emergency number, the message sent, SMS/WhatsApp buttons, a script to read on the phone, false-alarm button; speaks first-aid instructions unless switched off |
| `aftercare` | Optional questions after a check-in: was it a seizure, strength, memory, feelings, recovery time, triggers, medication, note |
| `log` | Every alarm, check-in, aura and night |
| `diary` / `note` | Notes as cards by date; mood, 0-10 stress slider with a description for each value, sleep hours, medication, note; optional sharing with the doctor (feelings and stress only, or everything) |
| `report` | 7/30/90-day summary, spreadsheet (CSV for Excel), share with doctor |
| `replay` | A real hospital night (test patient sub-031) run through the same detector, with the moment of the alarm |

## Alarm flow
1. Detector fires (2 windows in a row above the threshold) -> contacts get "possible seizure, asking now" (ntfy)
2. "Are you OK?" countdown -> "I'm OK": contacts get "all OK", optional aftercare questions
3. No answer -> emergency message (ntfy automatically; otherwise the message app opens), spoken instructions, call button

## Design decisions
- Emergency messages go to nearby contacts, **not** to the doctor: a doctor may not see a message at night.
- Reports are never sent automatically: health data leaves the phone only when the patient shares it.
- If ntfy has reached the contacts, the app stays on screen instead of opening the message app, so the
  spoken instructions keep playing (opening another app pauses a web page on iPhone).
- Nothing in the app flashes or flickers.
