# Terminal capaCITY
# Trying to match my mockup: title, skyline, three stat cards,
# CITY ONLINE and a Simulate load button.

import sys

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Digits, Static

import city

VERSION = "0.3.0"


class TerminalCapaCity(App):
    CSS = """
    Screen {
        background: #050d14;
        color: #c8f7e3;
        padding: 1 2;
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
        margin-top: 1;
    }
    #cards {
        height: 9;
    }
    .card {
        width: 1fr;
        height: 9;
        margin-right: 2;
        padding: 1 2;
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
        margin-top: 1;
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
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("l", "simulate", "Simulate load"),
    ]

    def __init__(self, simulated=False):
        super().__init__()
        self.simulated = simulated
        self.tick = 0
        self.data = None
        self.events = city.CityEvents()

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
        yield Static(id="city")
        with Horizontal(id="cards"):
            yield from self.stat_card("cpu-card", "CPU")
            yield from self.stat_card("ram-card", "RAM")
            yield from self.stat_card("net-card", "NET")
        with Horizontal(id="bottom"):
            yield Static("● CITY ONLINE", id="status")
            yield Button("Simulate load", id="simulate")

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
        city_widget.update(city.draw_city(data, width, height, self.tick))

        if self.simulated:
            subtitle = "SYSTEM CITY / SIMULATED LIVE ENVIRONMENT"
            status = "● SIMULATED CITY"
        else:
            subtitle = "SYSTEM CITY / LIVE ENVIRONMENT"
            status = "● CITY ONLINE"
        subtitle += f"  ·  {data['weather']}  ·  {data['processes']} processes"
        if self.events.last_event:
            status += "   " + self.events.last_event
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

    def toggle_simulated(self):
        self.simulated = not self.simulated
        self.tick = 0
        self.events = city.CityEvents()  # fresh city, no fake cranes
        button = self.query_one("#simulate", Button)
        button.label = "Use live data" if self.simulated else "Simulate load"
        self.refresh_data()

    def action_simulate(self):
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
        print("Press l for simulated data, q to quit.")
    else:
        TerminalCapaCity(simulated="--demo" in sys.argv).run()
