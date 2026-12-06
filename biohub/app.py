"""Windows desktop app for the BioHub USB bridge."""

import argparse
import os
import tkinter as tk
from tkinter import ttk
import webbrowser

from serial.tools import list_ports

from bridge import AP_URL, DATA_DIRECTORY, Bridge, View


PINK = "#fbe4ea"
INK = "#341725"
WINE = "#831743"
MUTED = "#694453"
WHITE = "#fff8fa"
UNITS = {"bpm": "bpm", "spo2": "%", "temperature_c": "°C", "humidity_rh": "% RH", "illuminance_lx": "lx"}
STM_USB_IDS = {(0x1EAF, 0x0004), (0x0483, 0x5740)}
ESP_USB_IDS = {(0x1A86, 0x7523), (0x10C4, 0xEA60)}


class BioHub:
    def __init__(self, root, args):
        self.root = root
        self.args = args
        self.bridge = None
        self.closing = False
        self.stm_port = tk.StringVar(value=args.stm or "")
        self.esp_port = tk.StringVar(value=args.esp or "")
        self.record = tk.BooleanVar(value=not args.no_csv)
        self.metrics = {key: tk.StringVar(value="—") for key in UNITS}
        self.stm_text = tk.StringVar(value="STM32 waiting for connection")
        self.esp_text = tk.StringVar(value="ESP32 waiting for connection")
        self.ap_text = tk.StringVar(value="Wi-Fi details appear after the ESP32 connects.")
        self.csv_text = tk.StringVar(value="BioHub saves a separate CSV file for each session.")
        self.ap_password = ""

        root.title("BioHub | STM32 and ESP32 bridge")
        root.configure(background=PINK)
        root.minsize(680, 555)
        root.geometry("800x625")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.build()
        self.refresh_ports()
        self.update_view()
        if args.connect:
            root.after(0, self.connect)

    def build(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=PINK)
        style.configure("TCheckbutton", background=PINK, foreground=INK)
        style.configure("TButton", padding=(11, 6), foreground=INK)
        style.configure("Accent.TButton", background=WINE, foreground="#ffffff", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("disabled", "#e6b9c8"), ("active", "#682038")],
                  foreground=[("disabled", INK)])
        style.configure("TCombobox", padding=4)

        body = ttk.Frame(self.root, padding=(26, 19, 26, 15))
        body.pack(fill="both", expand=True)
        self.label(body, "BioHub", color=WINE, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.label(body, "Sensor connections", font=("Times New Roman", 29)).pack(anchor="w")
        self.label(body, "USB · STM32 → Python → ESP32", color=MUTED).pack(anchor="w", pady=(4, 17))

        form = ttk.Frame(body)
        form.pack(fill="x", pady=(0, 13))
        form.columnconfigure((0, 1), weight=1, uniform="ports")
        self.label(form, "STM32 · MAX30100").grid(row=0, column=0, sticky="w")
        self.label(form, "ESP32 · AHT20 / BH1750").grid(row=0, column=1, sticky="w")
        self.stm_select = ttk.Combobox(form, textvariable=self.stm_port, state="readonly")
        self.esp_select = ttk.Combobox(form, textvariable=self.esp_port, state="readonly")
        self.stm_select.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(4, 0))
        self.esp_select.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(4, 0))
        self.refresh_button = ttk.Button(form, text="Refresh ports", command=self.refresh_ports)
        self.refresh_button.grid(row=1, column=2, sticky="s")

        actions = ttk.Frame(body)
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="Connect", style="Accent.TButton", command=self.connect)
        self.start_button.pack(side="left", padx=(0, 6))
        self.stop_button = ttk.Button(actions, text="Disconnect", command=self.disconnect, state="disabled")
        self.stop_button.pack(side="left", padx=(0, 12))
        self.record_button = ttk.Checkbutton(actions, text="Record CSV on PC", variable=self.record)
        self.record_button.pack(side="left")

        values = (
            ("Heart rate", "bpm"), ("SpO₂", "spo2"), ("Temperature", "temperature_c"),
            ("Humidity", "humidity_rh"), ("Illuminance", "illuminance_lx"),
        )
        cards = ttk.Frame(body)
        cards.pack(fill="x", pady=(16, 9))
        for index, (title, key) in enumerate(values):
            cards.columnconfigure(index, weight=1, uniform="metrics")
            card = tk.Frame(cards, background=WHITE, highlightbackground="#ecc8d4", highlightthickness=1)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 5) if index < 4 else 0)
            self.label(card, title, background=WHITE).pack(pady=(10, 0))
            self.label(card, variable=self.metrics[key], color=WINE, background=WHITE,
                       font=("Segoe UI", 20, "bold")).pack()
            self.label(card, UNITS[key], color=MUTED, background=WHITE).pack(pady=(0, 9))

        for variable in (self.stm_text, self.esp_text, self.ap_text, self.csv_text):
            self.label(body, variable=variable, color=MUTED, wraplength=615).pack(anchor="w", pady=(2, 0))
        links = ttk.Frame(body)
        links.pack(fill="x", pady=(10, 0))
        self.web_button = ttk.Button(links, text="Open dashboard", state="disabled",
                                     command=lambda: webbrowser.open(AP_URL))
        self.web_button.pack(side="left", padx=(0, 6))
        self.copy_button = ttk.Button(links, text="Copy Wi-Fi password", state="disabled",
                                      command=self.copy_password)
        self.copy_button.pack(side="left", padx=(0, 6))
        self.csv_button = ttk.Button(links, text="Open CSV folder", state="disabled",
                                     command=lambda: os.startfile(DATA_DIRECTORY))
        self.csv_button.pack(side="left")

    @staticmethod
    def label(parent, text="", *, variable=None, color=INK, background=PINK, font=("Segoe UI", 10), **kwargs):
        return tk.Label(parent, text=text, textvariable=variable, background=background,
                        foreground=color, font=font, justify="left", **kwargs)

    def refresh_ports(self):
        ports = sorted(list_ports.comports())
        names = [port.device for port in ports]
        self.stm_select.configure(values=names)
        self.esp_select.configure(values=names)
        for field, usb_ids in (
            (self.stm_port, STM_USB_IDS),
            (self.esp_port, ESP_USB_IDS),
        ):
            if field.get() not in names:
                matches = [port.device for port in ports if (port.vid, port.pid) in usb_ids]
                field.set(matches[0] if len(matches) == 1 else "")

    def connect(self):
        try:
            self.bridge = Bridge(self.stm_port.get(), self.esp_port.get(), record=self.record.get())
        except ValueError as error:
            self.stm_text.set(str(error))
            return
        self.bridge.start()
        self.set_controls(True)

    def disconnect(self):
        if self.bridge is not None:
            self.bridge.stop()
            self.stop_button.configure(state="disabled")

    def set_controls(self, active):
        select = "disabled" if active else "readonly"
        enabled = "disabled" if active else "normal"
        self.stm_select.configure(state=select)
        self.esp_select.configure(state=select)
        for control in (self.start_button, self.refresh_button, self.record_button):
            control.configure(state=enabled)
        self.stop_button.configure(state="normal" if active else "disabled")

    def render(self, view):
        vitals = view.vitals
        environment = view.environment or {}
        sample = {"bpm": vitals.bpm if vitals else None, "spo2": vitals.spo2 if vitals else None, **environment}
        for key, variable in self.metrics.items():
            value = sample.get(key)
            decimals = 0 if key == "spo2" else 1
            variable.set("—" if value is None else f"{value:.{decimals}f}")

        stm_statuses = {
            "wait_finger": "connected, waiting for sensor contact",
            "sensor_error": "MAX30100 sensor error",
            "reading": "receiving readings",
        }
        stm_status = stm_statuses[vitals.state] if vitals else (
            "serial port open, waiting for frames" if view.stm_connected else
            "port closed, check the cable or close Serial Monitor" if view.stm_error else "waiting for connection"
        )
        esp_status = "Wi-Fi startup failed" if view.wifi_failed else (
            "receiving readings" if view.environment is not None else
            "serial port open, waiting for BioHub firmware" if view.esp_connected else
            "port closed, check the cable or close Serial Monitor" if view.esp_error else "waiting for connection"
        )
        self.stm_text.set(f"STM32 {stm_status}")
        self.esp_text.set(f"ESP32 {esp_status}")

        self.ap_password = view.ap[1] if view.ap else ""
        self.ap_text.set(
            f"Wi-Fi {view.ap[0]}   ·   Password {view.ap[1]}   ·   {AP_URL}" if view.ap else
            "Wi-Fi details appear when the ESP32 starts its access point."
        )
        for control in (self.web_button, self.copy_button):
            control.configure(state="normal" if view.ap else "disabled")
        self.csv_button.configure(state="normal" if DATA_DIRECTORY.is_dir() else "disabled")
        self.csv_text.set(
            f"CSV error: {view.csv_error}" if view.csv_error else
            f"Recording CSV: {view.csv_path.name}" if view.csv_path else
            "BioHub saves a separate CSV file for each session." if self.record.get() else "CSV logging is off."
        )

    def update_view(self):
        if self.bridge is not None and not self.bridge.is_alive():
            self.bridge = None
            self.set_controls(False)
        if self.closing and self.bridge is None:
            self.root.destroy()
            return
        self.render(self.bridge.view if self.bridge else View())
        self.root.after(200, self.update_view)

    def copy_password(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.ap_password)

    def close(self):
        self.closing = True
        self.disconnect()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stm", help="STM32 serial port")
    parser.add_argument("--esp", help="ESP32 serial port")
    parser.add_argument("--connect", action="store_true", help="Connect when the window opens")
    parser.add_argument("--no-csv", action="store_true", help="Start with CSV logging disabled")
    args = parser.parse_args()
    root = tk.Tk()
    BioHub(root, args)
    root.mainloop()


if __name__ == "__main__":
    main()
