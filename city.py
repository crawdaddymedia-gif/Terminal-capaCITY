# city.py
# This file reads the computer and draws the skyline.
# main.py is only the Textual screen, so this part is easy to test by itself.

import math
import time

import psutil
from rich.text import Text

# colors from the mockup
BUILDING_BG = "#0a2a2c"
MINT = "#63f2b3"
TEAL = "#1f9d8a"
DARK_WINDOW = "#1c4a46"
GRAY = "#7d8b96"
BLUE = "#38bdf8"
AMBER = "#fbbf24"
ROSE = "#fb7185"

# I have to remember the last readings or I cannot work out
# cpu percent per app or network speed. First reading is always junk.
psutil.cpu_percent(interval=None)
last_cpu_times = {}
last_net = None
last_net_time = None


def format_size(size):
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1000 or unit == "GB":
            text = f"{size:.1f}".replace(".0", "")
            return text + unit
        size = size / 1024


def format_rate(rate):
    # the stat card wants the number and unit separate, like 17 and KB/s
    for unit in ["B", "KB", "MB", "GB"]:
        if rate < 1000 or unit == "GB":
            number = f"{rate:.1f}".replace(".0", "")
            return number, unit + "/s"
        rate = rate / 1024


def clean_app_name(exe, name):
    # On a Mac the exe path has the .app name in it.
    # That groups all the helper processes into one building.
    if exe and ".app/" in exe:
        for part in exe.split("/"):
            if part.endswith(".app"):
                return part.replace(".app", "")
    if not name:
        return "unknown"
    return name.split(" Helper")[0]


def weather_from_cpu(cpu):
    # psutil cannot read the temperature on a Mac, so for now
    # the weather is based on how hard the cpu is working.
    if cpu < 30:
        return "clear night"
    if cpu < 55:
        return "cloudy"
    if cpu < 80:
        return "rain"
    return "storm"


def get_live_data():
    global last_net, last_net_time

    now = time.time()
    apps = {}
    process_count = 0
    new_cpu_times = {}

    for proc in psutil.process_iter(["pid", "name", "exe", "memory_info", "cpu_times"]):
        try:
            info = proc.info
            process_count += 1

            # macOS hides cpu times for some system processes,
            # psutil gives None for those, so skip them
            if info["cpu_times"] is None:
                continue

            cpu_time = info["cpu_times"].user + info["cpu_times"].system
            cpu = 0
            if info["pid"] in last_cpu_times:
                old_time, old_when = last_cpu_times[info["pid"]]
                if now > old_when:
                    cpu = (cpu_time - old_time) / (now - old_when) * 100
            new_cpu_times[info["pid"]] = (cpu_time, now)

            memory = info["memory_info"].rss if info["memory_info"] else 0
            name = clean_app_name(info["exe"], info["name"])

            if name not in apps:
                apps[name] = {"name": name, "memory": 0, "cpu": 0}
            apps[name]["memory"] += memory
            apps[name]["cpu"] += max(0, cpu)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    last_cpu_times.clear()
    last_cpu_times.update(new_cpu_times)

    # tiny processes just make the skyline messy
    app_list = [app for app in apps.values() if app["memory"] > 15 * 1024 * 1024]
    app_list.sort(key=lambda app: app["memory"], reverse=True)

    net = psutil.net_io_counters()
    net_down = 0
    net_up = 0
    if last_net is not None:
        seconds = max(0.1, now - last_net_time)
        net_down = max(0, net.bytes_recv - last_net.bytes_recv) / seconds
        net_up = max(0, net.bytes_sent - last_net.bytes_sent) / seconds
    last_net = net
    last_net_time = now

    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory()

    return {
        "cpu": cpu,
        "ram": ram.percent,
        "ram_used": ram.used,
        "ram_total": ram.total,
        "net_down": net_down,
        "net_up": net_up,
        "apps": app_list,
        "processes": process_count,
        "weather": weather_from_cpu(cpu),
    }


def get_fake_data(tick):
    # fake city for the Simulate load button / screenshots
    # starts close to the mockup: 25% cpu, 48% ram, 17 KB/s network
    # apps come and go on a 45 second loop so cranes and outages show
    seconds = tick // 4
    cycle = seconds % 45

    names = [
        ("Browser", 2400, 34), ("Editor", 1500, 20), ("Docker", 1150, 14),
        ("Music", 620, 8), ("Term", 470, 11), ("Mail", 390, 3),
        ("Finder", 300, 2), ("Notes", 210, 1),
    ]
    if 8 <= cycle < 28:
        names.append(("Photos", 760, 6))   # shows up, later quits
    if cycle < 16 or cycle >= 36:
        names.append(("Chat", 540, 5))     # quits, later comes back

    apps = []
    for i, (name, memory_mb, cpu) in enumerate(names):
        wobble = 1 + 0.07 * math.sin(tick / 5 + i)
        apps.append({
            "name": name,
            "memory": int(memory_mb * 1024 * 1024 * wobble),
            "cpu": max(0, cpu + 10 * math.sin(tick / 4 + i)),
        })
    apps.sort(key=lambda app: app["memory"], reverse=True)

    cpu = 25 + 18 * math.sin(tick / 8)
    return {
        "cpu": max(3, cpu),
        "ram": 48 + 5 * math.sin(tick / 11),
        "ram_used": int(7.7 * 1024 * 1024 * 1024),
        "ram_total": 16 * 1024 * 1024 * 1024,
        "net_down": 12000 + 900000 * max(0, math.sin(tick / 6)),
        "net_up": 5000 + 200000 * max(0, math.sin(tick / 7)),
        "apps": apps,
        "processes": 342,
        "weather": weather_from_cpu(cpu),
    }


class CityEvents:
    # remembers which apps were here last time, so new apps get
    # a construction crane and apps that quit get a power outage
    def __init__(self):
        self.known = {}
        self.construction = {}   # name -> when the crane goes away
        self.outages = {}        # name -> (old app, when the building goes away)
        self.last_event = ""
        self.event_until = 0
        self.started = False

    def update(self, apps, now=None):
        if now is None:
            now = time.time()
        current = {app["name"]: app for app in apps}

        if not self.started:
            # first look at the city, everything here is just normal
            self.known = current
            self.started = True
            return self.display_apps(current, now)

        for name, app in current.items():
            if name not in self.known and app["memory"] > 50 * 1024 * 1024:
                self.construction[name] = now + 8
                self.outages.pop(name, None)
                self.last_event = f"╬ {name} under construction"
                self.event_until = now + 10

        for name, app in self.known.items():
            if name not in current and app["memory"] > 50 * 1024 * 1024:
                if name not in self.outages:
                    self.outages[name] = (app, now + 6)
                    self.construction.pop(name, None)
                    self.last_event = f"⚡ {name} power outage"
                    self.event_until = now + 10

        self.known = current
        return self.display_apps(current, now)

    def display_apps(self, current, now):
        # clean up anything whose time is up
        self.construction = {
            name: until for name, until in self.construction.items()
            if until > now and name in current
        }
        self.outages = {
            name: (app, until) for name, (app, until) in self.outages.items()
            if until > now and name not in current
        }
        if now > self.event_until:
            self.last_event = ""

        display = []
        for app in current.values():
            copy = dict(app)
            copy["state"] = "construction" if app["name"] in self.construction else "normal"
            display.append(copy)
        for app, until in self.outages.values():
            copy = dict(app)
            copy["cpu"] = 0
            copy["state"] = "outage"
            display.append(copy)

        display.sort(key=lambda app: app["memory"], reverse=True)
        return display


def traffic_line(width, rate, tick, direction):
    # little dashes like the mockup. blue goes right, amber goes left.
    chars = [" "] * width
    if rate > 1000:
        count = max(1, min(12, round(math.log2(rate / 1024))))
        spacing = max(8, width // count)
        offset = (tick * direction) % spacing
        for i in range(count):
            x = (offset + i * spacing) % width
            if x + 1 < width:
                chars[x] = "━"
                chars[x + 1] = "━"
    color = BLUE if direction > 0 else AMBER
    return Text("".join(chars), style=color)


def draw_city(data, width, height, tick):
    width = max(40, width)
    height = max(14, height)
    apps = data["apps"][:max(3, width // 9)]

    sky_rows = 3
    building_rows = max(6, height - sky_rows - 6)
    city = Text()

    # sky
    for row in range(sky_rows):
        line = ""
        for col in range(width):
            if data["weather"] in ("rain", "storm") and (col + tick + row * 3) % 7 == 0:
                line += "╱"
            elif (col * 13 + row * 7) % 29 == 0:
                line += "·"
            else:
                line += " "
        if row == 0 and data["weather"] == "clear night":
            line = line[:width - 6] + "☾" + line[width - 5:]
        city.append(line + "\n", style=GRAY)

    if not apps:
        city.append("No apps found yet...\n", style=GRAY)
        return city

    biggest = max(app["memory"] for app in apps)
    heights = []
    for app in apps:
        # square root so the small buildings do not disappear
        # leave one row of headroom for a crane
        ratio = math.sqrt(app["memory"] / biggest)
        heights.append(max(3, round(3 + ratio * (building_rows - 4))))

    # buildings, top row first
    for level in range(building_rows, 0, -1):
        for i, app in enumerate(apps):
            state = app.get("state", "normal")
            if i > 0:
                city.append("  ")
            if state == "construction" and level == heights[i] + 1:
                city.append("  ╥━━━ ", style=AMBER)
            elif level > heights[i]:
                city.append(" " * 7)
            elif level == heights[i]:
                if state == "outage":
                    city.append("┌─╳─╳─┐", style=f"{ROSE} on {BUILDING_BG}")
                elif state == "construction":
                    city.append("╬╬╬╬╬╬╬", style=f"{AMBER} on {BUILDING_BG}")
                else:
                    city.append("┌─────┐", style=f"{TEAL} on {BUILDING_BG}")
            else:
                if state == "construction":
                    wall = AMBER
                elif state == "outage":
                    wall = GRAY
                else:
                    wall = TEAL
                city.append("│", style=f"{wall} on {BUILDING_BG}")
                lit_chance = min(90, 12 + app["cpu"] / 2)
                for window in range(3):
                    if window > 0:
                        city.append(" ", style=f"on {BUILDING_BG}")
                    if state == "outage":
                        city.append("·", style=f"{DARK_WINDOW} on {BUILDING_BG}")
                    elif state == "construction" and (level + window) % 2 == 0:
                        city.append("╬", style=f"{AMBER} on {BUILDING_BG}")
                    else:
                        # hash keeps the same windows lit for a few frames
                        roll = hash((app["name"], level, window, tick // 5)) % 100
                        if roll < lit_chance:
                            city.append("■", style=f"bold {MINT} on {BUILDING_BG}")
                        else:
                            city.append("□", style=f"{DARK_WINDOW} on {BUILDING_BG}")
                city.append("│", style=f"{wall} on {BUILDING_BG}")
        city.append("\n")

    # street
    city.append("━" * width + "\n", style="#155e63")
    city.append_text(traffic_line(width, data["net_down"], tick, 1))
    city.append("\n")
    city.append_text(traffic_line(width, data["net_up"], tick, -1))
    city.append("\n")

    for i, app in enumerate(apps):
        if i > 0:
            city.append("  ")
        state = app.get("state", "normal")
        if state == "construction":
            style = AMBER
        elif state == "outage":
            style = ROSE
        else:
            style = "#c8f7e3"
        city.append(app["name"][:7].center(7), style=style)
    city.append("\n")
    for i, app in enumerate(apps):
        if i > 0:
            city.append("  ")
        if app.get("state") == "outage":
            city.append("outage".center(7), style=ROSE)
        else:
            city.append(format_size(app["memory"]).center(7), style=GRAY)

    return city
