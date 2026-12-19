# Terminal capaCITY
# Trying to match my mockup: title, skyline, three stat cards,
# CITY ONLINE and a Simulate load button.

import subprocess
import sys

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Digits, Input, Static

import city

VERSION = "0.7.0"


class CityView(Static):
    # the skyline itself, so clicking a building can select it
    def on_click(self, event):
        x = event.screen_x - self.region.x
        y = event.screen_y - self.region.y
        self.app.select_building(x, y)


class TerminalCapaCity(App):
    CSS = """
    Screen {
        background: #050d14;
        color: #c8f7e3;
        padding: 0 1;
    }
    #title {
        color: #63f2b3;
        text-style: bold;
    }
    #subtitle {
        color: #7d8b96;
    }
    #city {
        height: 1fr;
    }
    #details {
        height: 4;
        padding: 0 1;
        border: solid #134e4a;
        background: #07141d;
        color: #c8f7e3;
    }
    #details.selected {
        border: solid #63f2b3;
    }
    #cards {
        height: 7;
    }
    .card {
        width: 1fr;
        height: 7;
        margin-right: 1;
        padding: 0 1;
        border: solid #134e4a;
        background: #07141d;
    }
    #net-card {
        margin-right: 0;
    }
    .card-label {
        color: #1f9d8a;
    }
    .value-row {
        height: 3;
    }
    Digits {
        width: auto;
        color: #63f2b3;
    }
    .unit {
        width: auto;
        padding: 2 0 0 1;
        color: #63f2b3;
    }
    .detail {
        color: #7d8b96;
    }
    #bottom {
        height: 3;
    }
    #status {
        width: 1fr;
        padding: 1 0;
        color: #63f2b3;
        text-style: bold;
    }
    #simulate {
        width: 22;
        height: 3;
        background: #07141d;
        color: #63f2b3;
        border: round #1f9d8a;
    }
    #simulate:hover, #simulate:focus {
        background: #0a2a2c;
    }
    #search {
        display: none;
        height: 3;
        border: solid #1f9d8a;
        background: #07141d;
        color: #c8f7e3;
    }
    #search.visible {
        display: block;
    }
    #keys {
        height: 1;
        color: #7d8b96;
    }
    Screen.day {
        background: #bfe6f5;
        color: #12303a;
    }
    Screen.day #title {
        color: #0b6e4f;
    }
    Screen.day #subtitle {
        color: #4a6b76;
    }
    Screen.day #details, Screen.day .card {
        background: #e8f7fd;
        border: solid #7fc4dd;
        color: #12303a;
    }
    Screen.day #details.selected {
        border: solid #0b9d6c;
    }
    Screen.day .card-label {
        color: #2a7f9e;
    }
    Screen.day Digits, Screen.day .unit {
        color: #0b7a55;
    }
    Screen.day .detail {
        color: #4a6b76;
    }
    Screen.day #status {
        color: #0b7a55;
    }
    Screen.day #simulate {
        background: #e8f7fd;
        color: #0b6e4f;
        border: round #38a3c7;
    }
    Screen.day #simulate:hover, Screen.day #simulate:focus {
        background: #d7f0fa;
    }
    Screen.day #search {
        background: #e8f7fd;
        border: solid #38a3c7;
        color: #12303a;
    }
    Screen.day #keys {
        color: #4a6b76;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("l", "simulate", "Simulate load"),
        ("left", "select_previous", "Previous building"),
        ("right", "select_next", "Next building"),
        ("d", "toggle_day", "Day / night"),
        ("s", "toggle_sort", "Sort memory / CPU"),
        ("slash", "search", "Search apps"),
        ("enter", "open_selected", "Open selected app"),
        ("escape", "close_search", "Close search"),
    ]

    def __init__(self, simulated=False):
        super().__init__()
        self.simulated = simulated
        self.tick = 0
        self.data = None
        self.events = city.CityEvents()
        self.selected_name = None
        self.displayed_apps = []
        self.sort_mode = "memory"
        self.day_offset = 0
        self.is_day = False
        self.day_started_tick = None
        self.searching = False
        self.pinned_name = None
        self.notice = ""
        self.notice_until = 0

    def stat_card(self, card_id, label):
        with Vertical(classes="card", id=card_id):
            yield Static(label, classes="card-label")
            with Horizontal(classes="value-row"):
                yield Digits("0", id=card_id + "-value")
                yield Static("", id=card_id + "-unit", classes="unit")
            yield Static("", id=card_id + "-detail", classes="detail")

    def compose(self) -> ComposeResult:
        yield Static("TERMINAL capaCITY", id="title")
        yield Static("SYSTEM CITY / LIVE ENVIRONMENT", id="subtitle")
        yield Input(placeholder="Search apps... Enter selects, Esc cancels",
                    id="search")
        yield CityView(id="city")
        yield Static("Click a building to see the app details.", id="details")
        with Horizontal(id="cards"):
            yield from self.stat_card("cpu-card", "CPU")
            yield from self.stat_card("ram-card", "RAM")
            yield from self.stat_card("net-card", "NET")
        with Horizontal(id="bottom"):
            yield Static("● CITY ONLINE", id="status")
            yield Button("Simulate load", id="simulate")
        yield Static(
            "d day/night · s sort · / search · Enter open app · "
            "←/→ select · l simulate · q quit",
            id="keys",
        )

    def on_mount(self):
        self.refresh_data()
        self.set_interval(1, self.refresh_data)
        self.set_interval(0.25, self.animate)

    def animate(self):
        self.tick += 1
        self.update_screen()

    def refresh_data(self):
        if self.simulated:
            self.data = city.get_fake_data(self.tick)
        else:
            self.data = city.get_live_data()
        # cranes for new apps, outage buildings for apps that quit
        self.data["apps"] = self.events.update(self.data["apps"])
        self.update_screen()

    def update_screen(self):
        if self.data is None:
            return
        data = self.data

        city_widget = self.query_one("#city", Static)
        width = city_widget.size.width or 90
        height = city_widget.size.height or 24
        apps = self.sorted_apps(data["apps"])
        self.displayed_apps = apps[:max(3, width // 9)]
        if self.pinned_name:
            names = [app["name"] for app in self.displayed_apps]
            if self.pinned_name not in names:
                for app in apps:
                    if app["name"] == self.pinned_name:
                        self.displayed_apps = self.displayed_apps[:-1] + [app]
                        break
        # draw_city takes the first buildings, so hand it the sorted list
        data = dict(data)
        data["apps"] = self.displayed_apps

        # 140 second cycle: 70 seconds of night, 70 seconds of day
        phase = ((self.tick // 4) + self.day_offset) % 140
        is_day = phase >= 70
        if is_day != self.is_day:
            self.is_day = is_day
            self.day_started_tick = self.tick if is_day else None
            self.screen.set_class(is_day, "day")
        day_tick = 0
        if is_day and self.day_started_tick is not None:
            day_tick = self.tick - self.day_started_tick

        city_widget.update(
            city.draw_city(data, width, height, self.tick,
                           self.selected_name, day=is_day,
                           day_tick=day_tick)
        )
        details = self.query_one("#details", Static)
        details.update(self.details_text(data))
        details.set_class(self.selected_name is not None, "selected")

        if self.simulated:
            subtitle = "SYSTEM CITY / SIMULATED LIVE ENVIRONMENT"
            status = "● SIMULATED CITY"
        else:
            subtitle = "SYSTEM CITY / LIVE ENVIRONMENT"
            status = "● CITY ONLINE"
        subtitle += f"  ·  {data['weather']}  ·  {data['processes']} processes"
        subtitle += "  ·  ☀ daytime" if self.is_day else "  ·  ☾ night"
        sort_label = "CPU" if self.sort_mode == "cpu" else "memory"
        subtitle += f"  ·  sorted by {sort_label}"
        if self.events.last_event:
            status += "   " + self.events.last_event
        if self.notice and self.tick < self.notice_until:
            status += "   " + self.notice
        self.query_one("#subtitle", Static).update(subtitle)
        self.query_one("#status", Static).update(status)

        self.query_one("#cpu-card-value", Digits).update(str(round(data["cpu"])))
        self.query_one("#cpu-card-unit", Static).update("%")
        self.query_one("#cpu-card-detail", Static).update(data["weather"])

        self.query_one("#ram-card-value", Digits).update(str(round(data["ram"])))
        self.query_one("#ram-card-unit", Static).update("%")
        ram_detail = city.format_size(data["ram_used"]) + " / " + city.format_size(data["ram_total"])
        self.query_one("#ram-card-detail", Static).update(ram_detail)

        number, unit = city.format_rate(data["net_down"] + data["net_up"])
        self.query_one("#net-card-value", Digits).update(number)
        self.query_one("#net-card-unit", Static).update(unit)
        net_detail = "down " + city.format_size(data["net_down"]) + "/s"
        net_detail += "  up " + city.format_size(data["net_up"]) + "/s"
        self.query_one("#net-card-detail", Static).update(net_detail)

    def sorted_apps(self, apps):
        # biggest first either way, the other number breaks ties
        if self.sort_mode == "cpu":
            return sorted(apps, key=lambda app: (app["cpu"], app["memory"]),
                          reverse=True)
        return sorted(apps, key=lambda app: (app["memory"], app["cpu"]),
                      reverse=True)

    def select_building(self, x, y):
        # buildings are 7 wide with a 2 wide gap, so each one
        # owns a 9 wide column. Click anywhere in the column.
        index = x // 9
        if index < len(self.displayed_apps):
            name = self.displayed_apps[index]["name"]
            if name != self.pinned_name:
                self.pinned_name = None
            self.selected_name = name
            self.update_screen()

    def move_selection(self, step):
        if self.searching or not self.displayed_apps:
            return
        names = [app["name"] for app in self.displayed_apps]
        if self.selected_name in names:
            index = (names.index(self.selected_name) + step) % len(names)
        else:
            index = 0 if step > 0 else len(names) - 1
        if names[index] != self.pinned_name:
            self.pinned_name = None
        self.selected_name = names[index]
        self.update_screen()

    def action_select_previous(self):
        self.move_selection(-1)

    def action_select_next(self):
        self.move_selection(1)

    def details_text(self, data):
        if not self.selected_name:
            return "Click a building to see the app details."
        app = None
        for item in data["apps"]:
            if item["name"] == self.selected_name:
                app = item
                break
        if app is None:
            # it quit and the outage building is gone too
            self.selected_name = None
            return "Click a building to see the app details."

        state = app.get("state", "normal")
        if state == "construction":
            state_text = "under construction"
        elif state == "outage":
            state_text = "power outage"
        else:
            state_text = "running"

        share = app["memory"] / data["ram_total"] * 100
        name = app["name"].replace("[", "(")
        path = app.get("path", "").replace("[", "(")
        name_color = "#0b7a55" if self.is_day else "#63f2b3"
        first = f"[bold {name_color}]{name}[/]  ·  {state_text}"
        second = (
            f"Memory {city.format_size(app['memory'])} ({share:.1f}% of RAM)"
            f"  ·  CPU {app['cpu']:.0f}%"
            f"  ·  {app.get('processes', 1)} processes"
        )
        if path:
            second += f"  ·  {path}"
        return first + "\n" + second

    def action_toggle_day(self):
        if self.searching:
            return
        # jump the cycle straight to day, or back to night
        phase = ((self.tick // 4) + self.day_offset) % 140
        target = 0 if phase >= 70 else 70
        self.day_offset = (self.day_offset + target - phase) % 140
        self.update_screen()

    def action_toggle_sort(self):
        if self.searching:
            return
        self.sort_mode = "cpu" if self.sort_mode == "memory" else "memory"
        self.update_screen()

    def set_notice(self, text):
        self.notice = text
        self.notice_until = self.tick + 16  # about 4 seconds

    def action_search(self):
        if self.searching:
            return
        self.searching = True
        search = self.query_one("#search", Input)
        search.add_class("visible")
        search.focus()

    def close_search(self):
        if not self.searching:
            return
        self.searching = False
        search = self.query_one("#search", Input)
        search.remove_class("visible")
        search.value = ""
        self.set_focus(None)
        self.update_screen()

    def action_close_search(self):
        self.close_search()

    def on_input_changed(self, event):
        if event.input.id != "search" or self.data is None:
            return
        query = event.value.strip().lower()
        if not query:
            return
        for app in self.sorted_apps(self.data["apps"]):
            if query in app["name"].lower():
                self.selected_name = app["name"]
                self.pinned_name = app["name"]
                break
        self.update_screen()

    def on_input_submitted(self, event):
        if event.input.id != "search":
            return
        if self.selected_name:
            self.set_notice(f"Selected {self.selected_name}, Enter opens it")
        self.close_search()

    def action_open_selected(self):
        if self.searching:
            return
        app = None
        for item in self.displayed_apps:
            if item["name"] == self.selected_name:
                app = item
                break
        if app is None:
            self.set_notice("Select a building first, then Enter opens it")
            self.update_screen()
            return
        if self.simulated:
            self.set_notice(f"Demo mode, would open {app['name']}")
            self.update_screen()
            return
        path = app.get("path", "")
        if not path:
            self.set_notice(f"No app path for {app['name']}")
            self.update_screen()
            return
        try:
            subprocess.Popen(["open", path])
            self.set_notice(f"Opening {app['name']}...")
        except OSError:
            self.set_notice(f"Could not open {app['name']}")
        self.update_screen()

    def toggle_simulated(self):
        self.simulated = not self.simulated
        self.tick = 0
        self.events = city.CityEvents()  # fresh city, no fake cranes
        self.selected_name = None
        self.pinned_name = None
        self.notice = ""
        self.is_day = False
        self.day_started_tick = None
        button = self.query_one("#simulate", Button)
        button.label = "Use live data" if self.simulated else "Simulate load"
        self.refresh_data()

    def action_simulate(self):
        if self.searching:
            return
        self.toggle_simulated()

    def on_button_pressed(self, event):
        if event.button.id == "simulate":
            self.toggle_simulated()


if __name__ == "__main__":
    if "--version" in sys.argv:
        print("Terminal capaCITY", VERSION)
    elif "--help" in sys.argv:
        print("Terminal capaCITY", VERSION)
        print("Usage: terminal-capacity [--demo] [--version]")
        print("Click a building for app details.")
        print("Press d for day/night, s to sort, / to search,")
        print("Enter opens the selected app, q quits.")
    else:
        TerminalCapaCity(simulated="--demo" in sys.argv).run()
