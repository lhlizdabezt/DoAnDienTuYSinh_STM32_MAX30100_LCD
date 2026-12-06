#pragma once
#include <Arduino.h>

const char DASHBOARD_HTML[] PROGMEM = R"BIOHUBHTML(<!doctype html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#fbe4ea">
<title>BioHub · Sensor dashboard</title>
<style>
:root{color-scheme:light;--ink:#341725;--muted:#694453;--wine:#831743;--line:#ecc8d4;
  --surface:#fff8fa;--body:system-ui,-apple-system,"Segoe UI",sans-serif;
  --display:"Times New Roman",serif}
*{box-sizing:border-box}
body{margin:0;background:#fbe4ea;color:var(--ink);font:16px/1.5 var(--body)}
main{width:min(100% - 64px,1100px);margin:0 auto;padding:33px 0 42px}
.mast{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:0 0 16px;
  border-bottom:1px solid #dca8ba}
.brand{display:inline-flex;align-items:center;gap:10px;color:var(--wine);font-weight:770;letter-spacing:-.035em;font-size:20px}
.mark{width:24px;height:24px;flex:none}
.status{display:inline-flex;align-items:center;gap:7px;border:1px solid #dba8ba;border-radius:99px;
  padding:4px 11px;background:#fff4f7;color:var(--wine);font-size:13px;font-weight:660}
.status::before{content:"";height:7px;width:7px;border-radius:50%;background:#a35a2b;flex:none}
.status[data-state="online"]::before{background:#276e4e}
.status[data-state="offline"]::before{background:#a52546}
.intro{padding:44px 0 35px}
h1,h2,h3,p{margin:0}
h1{font:500 clamp(43px,7vw,76px)/1.02 var(--display);letter-spacing:-.032em}
.intro p{color:var(--muted);margin-top:13px;max-width:56ch}
.panels{display:grid;grid-template-columns:1fr 1.34fr;gap:18px}
.panel{min-width:0;border:1px solid var(--line);border-radius:20px;background:var(--surface);
  padding:22px 21px 19px;display:grid;grid-template-rows:auto auto 1fr}
.source{color:var(--wine);text-transform:uppercase;font-size:11px;font-weight:770;letter-spacing:.12em}
h2{font:500 31px/1.18 var(--display);letter-spacing:-.035em;margin-top:4px}
.metrics{margin-top:19px;display:grid;grid-auto-columns:minmax(0,1fr);grid-auto-flow:column;
  border:1px solid var(--line);background:#fff;border-radius:13px;overflow:hidden}
.metric{padding:15px 11px 14px;min-width:0}
.metric+.metric{border-left:1px solid var(--line)}
h3{font:650 14px/1.35 var(--body)}
.measure{margin-top:9px;color:var(--wine);font-size:clamp(26px,3.5vw,39px);
  line-height:1.05;font-weight:660;letter-spacing:-.055em;font-variant-numeric:tabular-nums}
.measure span{display:block}
.unit{font-size:12px;color:var(--muted);margin-top:5px;font-weight:650}
.details{min-height:42px;margin-top:12px;color:var(--muted);font-size:13px}
footer{display:flex;justify-content:space-between;gap:10px;margin-top:23px;
  padding-top:13px;border-top:1px solid #dca8ba;color:var(--muted);font-size:13px}
@media(max-width:865px){.panels{grid-template-columns:1fr}}
@media(max-width:520px){main{width:calc(100% - 32px);padding-top:22px}
  .intro{padding:35px 0 27px}.panel{padding:17px 14px 13px}footer{flex-direction:column;gap:4px}}
@media(max-width:335px){.metric{padding-left:7px;padding-right:7px}.measure{font-size:23px}}
@media(max-width:520px){#illuminance_lx{font-size:clamp(18px,5.5vw,26px)}}
</style>
</head>
<body>
<main>
  <header class="mast">
    <div class="brand"><svg class="mark" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="1" y="1" width="22" height="22" rx="7" fill="#831743"/>
      <path d="M4 12h4l2-4 3 8 2-4h5" stroke="white" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>BioHub</div>
    <span class="status" role="status" id="wifi">Connecting</span>
  </header>
  <div class="intro">
    <h1>Sensor dashboard</h1>
    <p>Heart rate, SpO2, and room conditions from STM32 and ESP32.</p>
  </div>
  <div class="panels">
    <section class="panel" aria-labelledby="vitals">
      <div><p class="source">STM32 · MAX30100</p><h2 id="vitals">Heart rate and SpO2</h2></div>
      <div class="metrics">
        <div class="metric"><h3>Heart rate</h3><p class="measure"><span id="bpm">—</span></p><p class="unit">bpm</p></div>
        <div class="metric"><h3>SpO₂</h3><p class="measure"><span id="spo2">—</span></p><p class="unit">%</p></div>
      </div>
      <p class="details" id="vital-state" role="status">Waiting for STM32 data.</p>
    </section>
    <section class="panel" aria-labelledby="room">
      <div><p class="source">ESP32 · AHT20 / BH1750</p><h2 id="room">Room conditions</h2></div>
      <div class="metrics">
        <div class="metric"><h3>Temperature</h3><p class="measure"><span id="temperature_c">—</span></p><p class="unit">°C</p></div>
        <div class="metric"><h3>Humidity</h3><p class="measure"><span id="humidity_rh">—</span></p><p class="unit">% RH</p></div>
        <div class="metric"><h3>Illuminance</h3><p class="measure"><span id="illuminance_lx">—</span></p><p class="unit">lx</p></div>
      </div>
      <p class="details" id="room-state" role="status">Waiting for I2C data.</p>
    </section>
  </div>
  <footer><span id="updated">No update yet</span><span>Biomedical electronics prototype</span></footer>
</main>
<script>
const fields = {bpm:1, spo2:0, temperature_c:1, humidity_rh:1, illuminance_lx:1};
const format = Object.fromEntries([0,1].map(digits => [digits, new Intl.NumberFormat("en-US", {
  minimumFractionDigits:digits, maximumFractionDigits:digits, useGrouping:false
})]));
const wifi = document.getElementById("wifi");
const vitalState = document.getElementById("vital-state");
const roomState = document.getElementById("room-state");
const updated = document.getElementById("updated");

function write(element, value) {
  if (element.textContent !== value) element.textContent = value;
}
function render(data) {
  for (const [id, decimals] of Object.entries(fields)) {
    const value = data ? data[id] : null;
    write(document.getElementById(id), Number.isFinite(value) ? format[decimals].format(value) : "—");
  }
  wifi.dataset.state = data ? "online" : "offline";
  write(wifi, data ? "ESP32 connected" : "ESP32 disconnected");

  let vitalText = "Waiting for the STM32 through the PC bridge.";
  if (!data) vitalText = "Waiting for the ESP32 to reconnect.";
  else if (data.stm32 === "sensor_error") vitalText = "The STM32 reported a MAX30100 communication error.";
  else if (data.stm32 === "online") {
    if (Number.isFinite(data.bpm) && Number.isFinite(data.spo2)) vitalText = "Receiving both MAX30100 measurements.";
    else if (Number.isFinite(data.bpm) || Number.isFinite(data.spo2)) vitalText = "Receiving one MAX30100 measurement. Waiting for the other.";
    else vitalText = "STM32 connected. Hold your finger steady on the MAX30100.";
  }
  write(vitalState, vitalText);
  const missing = [];
  if (data && !(Number.isFinite(data.temperature_c) && Number.isFinite(data.humidity_rh))) missing.push("AHT20");
  if (data && !Number.isFinite(data.illuminance_lx)) missing.push("BH1750");
  write(roomState, !data ? "Waiting for the ESP32 to reconnect." :
    missing.length ? "No reading from " + missing.join(" and ") + "." :
    "Receiving AHT20 and BH1750 readings.");
  write(updated, data ? "Updated at " + new Date().toLocaleTimeString("en-US") : "No recent data");
}

async function refresh() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 2500);
  try {
    const response = await fetch("/api/telemetry", {cache:"no-store", signal:controller.signal});
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (data.v !== 1) throw new Error("Unsupported telemetry version");
    render(data);
  } catch {
    render(null);
  } finally {
    clearTimeout(timeout);
    setTimeout(refresh, 1000);
  }
}
refresh();
</script>
</body>
</html>)BIOHUBHTML";
