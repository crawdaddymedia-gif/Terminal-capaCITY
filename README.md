# Terminal capaCITY

I wanted my computer to look like a little city at night.

- Buildings are running apps
- Taller buildings are using more memory
- Lit windows mean the app is using CPU
- The little dashes on the road are network traffic
- Weather changes with how hard the computer is working
- A new app gets a construction crane for a few seconds
- An app that quits becomes a dark power outage building, then disappears
- Click a building to see the app details, arrow keys move between buildings
- Day and night cycle, 70 seconds each: light blue sky, sun, clouds
  and planes in the day. Press `d` to switch right away
- Press `s` to sort the skyline by memory or CPU, biggest first

It reads the real computer with psutil, and the Simulate load button
switches to fake data so I can demo it without opening a bunch of apps.
In fake mode apps come and go on a loop, so the cranes and outages show up.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Press `l` or click Simulate load to switch between fake and live data.
Press `q` to quit. You can also start in fake mode with `python main.py --demo`.

## Build the Mac binary

```bash
./build_mac.sh
./dist/terminal-capacity
```

That uses PyInstaller and makes one file, `dist/terminal-capacity`.
Built on my M1, so it is an arm64 binary for Apple Silicon Macs.
The binary is not committed to GitHub, `dist/` is in .gitignore.

## Next steps

- [x] Step 1: city screen that matches the mockup
- [x] Step 2: package it as a Mac binary
- [x] Step 3: construction cranes for new apps, power outages for apps that quit
- [x] Step 4: click a building to see the app details
- [x] Step 5: day and night cycle with a plane
- [x] Step 6: sort the skyline by memory or CPU
