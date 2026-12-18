# Terminal capaCITY

I wanted my computer to look like a little city at night.

- Buildings are running apps
- Taller buildings are using more memory
- Lit windows mean the app is using CPU
- The little dashes on the road are network traffic
- Weather changes with how hard the computer is working

This is step 1, so it is just the main screen for now. It reads the real
computer with psutil, and the Simulate load button switches to fake data
so I can demo it without opening a bunch of apps.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Press `l` or click Simulate load to switch between fake and live data.
Press `q` to quit.

## Next steps

- [x] Step 1: city screen that matches the mockup
- [ ] Step 2: package it as a Mac binary
- [ ] Step 3: construction cranes for new apps, power outages for apps that quit
- [ ] Step 4: click a building to see the app details
