#!/usr/bin/env python3
"""
Bruce Local Serial Panel
========================
A tabbed control panel for a headless Bruce ESP32, served in your PC browser
and relayed to the board over USB serial. No Wi-Fi, so it never disconnects
during Wi-Fi functions, and it is fast.

Usage:
    python bruce_panel.py            # auto-detect / default COM4, open browser
    python bruce_panel.py COM7       # pick a port
    python bruce_panel.py COM7 9000  # pick port + web port

Needs: pyserial  (pip install pyserial)
Only one program can own the serial port at a time, so close any other
serial monitor before running this.
"""
import sys, threading, time, webbrowser, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("pyserial is missing. Install it with:  python -m pip install pyserial")
    sys.exit(1)

# ---------------- config ----------------
PORT = sys.argv[1] if len(sys.argv) > 1 else None
WEB_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
BAUD = 115200
BUF_CAP = 256 * 1024  # keep last 256 KB of serial output

# ---------------- serial layer ----------------
class SerialHub:
    def __init__(self):
        self.ser = None
        self.lock = threading.Lock()
        self.buf = bytearray()
        self.base = 0          # byte offset of buf[0] in the absolute stream
        self.port = PORT
        self.connected = False
        threading.Thread(target=self._reader, daemon=True).start()

    def _pick_port(self):
        if self.port:
            return self.port
        ports = list(list_ports.comports())
        # Prefer a CH9102/CP210x/CH340-style USB serial device
        for p in ports:
            d = (p.description or "").lower()
            if any(k in d for k in ("ch9102", "cp210", "ch340", "usb serial", "uart", "silicon labs", "wch")):
                return p.device
        return ports[0].device if ports else "COM4"

    def _reader(self):
        while True:
            if self.ser is None:
                try:
                    dev = self._pick_port()
                    s = serial.Serial()
                    s.port = dev; s.baudrate = BAUD; s.timeout = 0.1
                    s.dtr = False; s.rts = False     # don't reset the board on open
                    s.open()
                    self.ser = s; self.port = dev; self.connected = True
                    self._append(f"\r\n[panel] connected to {dev} @ {BAUD}\r\n".encode())
                except Exception as e:
                    self.connected = False
                    time.sleep(1.5)
                    continue
            try:
                data = self.ser.read(4096)
                if data:
                    self._append(data)
            except Exception:
                self.connected = False
                try: self.ser.close()
                except Exception: pass
                self.ser = None
                self._append(b"\r\n[panel] serial lost, retrying...\r\n")
                time.sleep(1.0)

    def _append(self, data: bytes):
        with self.lock:
            self.buf.extend(data)
            if len(self.buf) > BUF_CAP:
                drop = len(self.buf) - BUF_CAP
                del self.buf[:drop]
                self.base += drop

    def read_since(self, cursor: int):
        with self.lock:
            end = self.base + len(self.buf)
            if cursor < self.base:
                cursor = self.base
            start = cursor - self.base
            chunk = bytes(self.buf[start:])
            return chunk.decode("utf-8", "replace"), end

    def send(self, cmd: str):
        if self.ser is None:
            return False
        try:
            self.ser.write((cmd + "\r\n").encode())
            return True
        except Exception:
            return False

hub = SerialHub()

# ---------------- web layer ----------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path.startswith("/read"):
            cur = 0
            if "?" in self.path:
                q = self.path.split("?", 1)[1]
                for kv in q.split("&"):
                    if kv.startswith("since="):
                        try: cur = int(kv[6:])
                        except ValueError: cur = 0
            text, end = hub.read_since(cur)
            self._send(200, json.dumps({"text": text, "cursor": end,
                                        "connected": hub.connected, "port": hub.port}))
        else:
            self._send(404, "{}")

    def do_POST(self):
        if self.path == "/cmd":
            n = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(n).decode("utf-8", "replace")
            try:
                cmd = json.loads(raw).get("cmd", "")
            except Exception:
                cmd = raw
            ok = hub.send(cmd)
            self._send(200 if ok else 503, json.dumps({"ok": ok}))
        else:
            self._send(404, "{}")

# ---------------- the page ----------------
PAGE = r"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bruce Panel</title>
<style>
:root{--bg:#0a0e0a;--panel:#111811;--line:#1d2a1d;--grn:#02de02;--dim:#0a9a0a;--txt:#d7ffd7;--warn:#ffcc33;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:16px/1.5 ui-monospace,Consolas,monospace}
header{display:flex;align-items:center;gap:14px;padding:12px 16px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:5}
header h1{font-size:20px;margin:0;color:var(--grn);letter-spacing:1px}
.status{margin-left:auto;font-size:14px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#c33;margin-right:6px;vertical-align:middle}
.dot.on{background:var(--grn);box-shadow:0 0 8px var(--grn)}
.tabs{display:flex;flex-wrap:wrap;gap:6px;padding:10px 16px;border-bottom:1px solid var(--line)}
.tab{padding:9px 16px;border:1px solid var(--line);background:var(--panel);color:var(--txt);border-radius:8px;cursor:pointer;font-size:15px}
.tab.active{border-color:var(--grn);color:var(--grn);box-shadow:0 0 0 1px var(--grn) inset}
main{padding:16px;max-width:1100px;margin:0 auto}
.pane{display:none}.pane.active{display:block}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:16px}
.card h2{margin:0 0 12px;font-size:16px;color:var(--grn);font-weight:600}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px}
button.cmd{padding:11px 18px;border:1px solid var(--dim);background:#071207;color:var(--grn);border-radius:9px;cursor:pointer;font-size:15px;font-family:inherit}
button.cmd:hover{border-color:var(--grn);box-shadow:0 0 8px rgba(2,222,2,.35)}
button.danger{border-color:#833;color:#ff8a8a;background:#1a0b0b}
button.danger:hover{border-color:#f66;box-shadow:0 0 8px rgba(255,80,80,.35)}
input,select{padding:10px;background:#071207;border:1px solid var(--line);color:var(--txt);border-radius:8px;font-size:15px;font-family:inherit}
input{min-width:120px}
label{font-size:14px;color:var(--dim)}
.hint{font-size:13px;color:var(--dim);margin:4px 0 0}
.warn{color:var(--warn);font-size:13px;margin-top:8px}
#console{background:#050805;border:1px solid var(--line);border-radius:12px;padding:12px;height:42vh;overflow:auto;white-space:pre-wrap;word-break:break-word;font-size:14px;color:#bfe}
.console-bar{display:flex;gap:8px;margin-top:10px}
.console-bar input{flex:1}
.toolbtn{padding:8px 12px;font-size:13px;border:1px solid var(--line);background:var(--panel);color:var(--txt);border-radius:8px;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
</style></head><body>
<header>
  <h1>BRUCE&nbsp;PANEL</h1>
  <div class="status"><span id="dot" class="dot"></span><span id="stat">connecting…</span></div>
</header>
<div class="tabs" id="tabs"></div>
<main>
 <div id="panes"></div>
 <div class="card">
   <h2>Serial Console</h2>
   <div id="console"></div>
   <div class="console-bar">
     <input id="cin" placeholder="type any command and press Enter (e.g. help)" autocomplete="off">
     <button class="toolbtn" onclick="sendRaw()">Send</button>
     <button class="toolbtn" onclick="document.getElementById('console').textContent=''">Clear</button>
     <label style="display:flex;align-items:center;gap:4px"><input type="checkbox" id="auto" checked style="min-width:auto">autoscroll</label>
   </div>
 </div>
</main>
<script>
const TABS = [
 ["Device", [
   {t:"card",h:"Status",b:[["info","info"],["free","free"],["uptime","uptime"]]},
   {t:"card",h:"Power",b:[["reboot","reboot"],["power sleep","power sleep"],["power off","power off"]],danger:["power off"]},
   {t:"card",h:"Danger",b:[["factory_reset","factory_reset"]],danger:["factory_reset"]},
 ]],
 ["Wi-Fi", [
   {t:"warn",h:"Wi-Fi functions use the radio but your USB link here stays up — the console keeps working."},
   {t:"card",h:"Scan",b:[["scan nearby networks","wifi scan"]]},
   {t:"card",h:"Connection",b:[["wifi on","wifi on"],["wifi off","wifi off"],["webui","webui"]]},
   {t:"form",h:"Add network",fields:[["SSID","ssid"],["Password","pass"]],mk:v=>`wifi add "${v.ssid}" "${v.pass}"`,btn:"Add network"},
   {t:"card",h:"Recon",b:[["arp (host scan)","arp"],["sniffer","sniffer"],["listen (TCP)","listen"]]},
   {t:"warn",h:"The attacks below transmit. Only use on networks/devices you own or are authorized to test."},
   {t:"form",h:"Beacon spam (fake SSIDs)",fields:[["Seconds","s","20"]],mk:v=>`wifi beacon ${v.s||20}`,btn:"Start beacon spam"},
   {t:"form",h:"Deauth a network",fields:[["BSSID","b"],["Channel","ch"],["Seconds","s","20"]],mk:v=>`wifi deauth ${v.b} ${v.ch} ${v.s||20}`,btn:"Start deauth"},
   {t:"form",h:"Evil Portal (fake login page, captures input)",fields:[["Portal SSID","ss","Free WiFi"],["Channel","ch","6"],["Seconds","s","60"]],sel:[["Page","tpl",[["Generic Wi-Fi login","generic"],["Airport / public Wi-Fi","airport"],["Corporate sign-in","corporate"],["Webmail session expired","webmail"],["Router firmware update","update"]]]],mk:v=>`wifi portal "${v.ss}" ${v.ch||6} ${v.s||60} ${v.tpl||"generic"}`,btn:"Start portal"},
 ]],
 ["BLE", [
   {t:"warn",h:"BLE uses the radio. 'spam' transmits popups — only use where you are authorized."},
   {t:"form",h:"Scan BLE devices",fields:[["Seconds","s","5"]],mk:v=>`ble scan ${v.s||5}`,btn:"Scan BLE"},
   {t:"form",h:"BLE spam (Apple/Android/Samsung/Windows popups)",fields:[["Seconds","s","20"]],mk:v=>`ble spam ${v.s||20}`,btn:"Start BLE spam"},
 ]],
 ["IR", [
   {t:"form",h:"Receive IR",fields:[["Timeout s","to","10"]],mk:v=>`ir rx ${v.to||10}`,btn:"ir rx",extra:[["ir rx raw",v=>`ir rx raw ${v.to||10}`]]},
   {t:"form",h:"Transmit IR",fields:[["Protocol","p"],["Address","a"],["Value","val"]],mk:v=>`ir tx ${v.p} ${v.a} ${v.val}`,btn:"ir tx"},
   {t:"form",h:"Transmit from file",fields:[["File path","f"]],mk:v=>`ir tx_from_file ${v.f}`,btn:"Send file"},
 ]],
 ["Sub-GHz / RF", [
   {t:"form",h:"Receive RF",fields:[["Timeout s","to","10"]],mk:v=>`subghz rx ${v.to||10}`,btn:"subghz rx",extra:[["subghz rx raw",v=>`subghz rx raw ${v.to||10}`]]},
   {t:"form",h:"Transmit RF",fields:[["Value","val"],["Freq MHz","fr","433.92"],["TE","te","0"],["Count","c","1"]],mk:v=>`subghz tx ${v.val} ${v.fr} ${v.te} ${v.c}`,btn:"subghz tx"},
   {t:"form",h:"Transmit from file",fields:[["File path","f"]],mk:v=>`subghz tx_from_file ${v.f}`,btn:"Send file"},
 ]],
 ["GPIO", [
   {t:"form",h:"Set pin mode",fields:[["Pin","pin"]],sel:[["mode","m",[["output","1"],["input","0"]]]],mk:v=>`gpio mode ${v.pin} ${v.m}`,btn:"Set mode"},
   {t:"form",h:"Write pin",fields:[["Pin","pin"]],sel:[["level","l",[["high","1"],["low","0"]]]],mk:v=>`gpio set ${v.pin} ${v.l}`,btn:"Write"},
 ]],
 ["Storage", [
   {t:"card",h:"Browse",b:[["ls /","ls /"],["ls (current)","ls"]]},
   {t:"form",h:"Read file",fields:[["Path","p"]],mk:v=>`storage read ${v.p}`,btn:"Read"},
   {t:"form",h:"Make dir",fields:[["Path","p"]],mk:v=>`storage mkdir ${v.p}`,btn:"mkdir"},
   {t:"form",h:"Remove",fields:[["Path","p"]],mk:v=>`storage remove ${v.p}`,btn:"Remove",danger:true},
   {t:"form",h:"Checksum",fields:[["Path","p"]],mk:v=>`storage md5 ${v.p}`,btn:"md5",extra:[["crc32",v=>`storage crc32 ${v.p}`]]},
 ]],
 ["Audio", [
   {t:"form",h:"Tone",fields:[["Freq Hz","f","1000"],["Duration ms","d","300"]],mk:v=>`tone ${v.f} ${v.d}`,btn:"Play tone"},
   {t:"form",h:"Say (speaker needed)",fields:[["Text","txt"]],mk:v=>`say ${v.txt}`,btn:"Say"},
   {t:"form",h:"Play file",fields:[["Path","p"]],mk:v=>`music_player ${v.p}`,btn:"Play"},
 ]],
 ["Settings", [
   {t:"card",h:"View",b:[["settings (all)","settings"]]},
   {t:"form",h:"Get one setting",fields:[["Name","n"]],mk:v=>`settings ${v.n}`,btn:"Get"},
   {t:"form",h:"Set one setting",fields:[["Name","n"],["Value","val"]],mk:v=>`settings ${v.n} ${v.val}`,btn:"Set"},
   {t:"form",h:"UI colour (hex)",fields:[["RRGGBB","hex","02de02"]],mk:v=>`screen color hex ${v.hex}`,btn:"Apply"},
 ]],
];

let cursor=0;
const con=document.getElementById('console');
function esc(s){return s}
function append(txt){ if(!txt)return; con.textContent+=txt; if(document.getElementById('auto').checked) con.scrollTop=con.scrollHeight; }
async function send(cmd){
  append("\n> "+cmd+"\n");
  try{ await fetch('/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmd})}); }
  catch(e){ append("[panel] send failed\n"); }
}
function sendRaw(){ const i=document.getElementById('cin'); if(i.value.trim()){ send(i.value.trim()); i.value=''; } }
document.getElementById('cin').addEventListener('keydown',e=>{if(e.key==='Enter')sendRaw()});

async function poll(){
  try{
    const r=await fetch('/read?since='+cursor); const j=await r.json();
    cursor=j.cursor; append(j.text);
    const dot=document.getElementById('dot'), st=document.getElementById('stat');
    if(j.connected){dot.classList.add('on'); st.textContent=j.port+' · connected';}
    else{dot.classList.remove('on'); st.textContent=(j.port||'')+' waiting for board…';}
  }catch(e){
    document.getElementById('dot').classList.remove('on');
    document.getElementById('stat').textContent='panel offline';
  }
  setTimeout(poll,350);
}

// build tabs/panes
const tabsEl=document.getElementById('tabs'), panesEl=document.getElementById('panes');
TABS.forEach(([name,cards],i)=>{
  const tb=document.createElement('div'); tb.className='tab'+(i===0?' active':''); tb.textContent=name;
  tb.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
    document.querySelectorAll('.pane').forEach(x=>x.classList.remove('active'));
    tb.classList.add('active'); document.getElementById('pane'+i).classList.add('active');};
  tabsEl.appendChild(tb);
  const pane=document.createElement('div'); pane.className='pane'+(i===0?' active':''); pane.id='pane'+i;
  cards.forEach(c=>pane.appendChild(buildCard(c)));
  panesEl.appendChild(pane);
});

function buildCard(c){
  if(c.t==='warn'){const d=document.createElement('div');d.className='card';d.innerHTML='<div class="warn">⚠ '+c.h+'</div>';return d;}
  const card=document.createElement('div'); card.className='card';
  card.innerHTML='<h2>'+c.h+'</h2>';
  if(c.t==='card'){
    const g=document.createElement('div'); g.className='grid';
    c.b.forEach(([label,cmd])=>{const b=document.createElement('button');b.className='cmd'+((c.danger||[]).includes(cmd)?' danger':'');b.textContent=label;b.onclick=()=>send(cmd);g.appendChild(b);});
    card.appendChild(g);
  }else if(c.t==='form'){
    const row=document.createElement('div'); row.className='row';
    const inputs={};
    (c.fields||[]).forEach(([lab,key,def])=>{const w=document.createElement('div');w.innerHTML='<label>'+lab+'</label><br>';const inp=document.createElement('input');inp.value=def||'';inp.placeholder=lab;inputs[key]=inp;w.appendChild(inp);row.appendChild(w);});
    (c.sel||[]).forEach(([lab,key,opts])=>{const w=document.createElement('div');w.innerHTML='<label>'+lab+'</label><br>';const s=document.createElement('select');opts.forEach(([t,v])=>{const o=document.createElement('option');o.value=v;o.textContent=t;s.appendChild(o);});inputs[key]=s;w.appendChild(s);row.appendChild(w);});
    const vals=()=>{const o={};for(const k in inputs)o[k]=inputs[k].value.trim();return o;};
    const go=document.createElement('button'); go.className='cmd'+(c.danger?' danger':''); go.textContent=c.btn||'Run';
    go.style.alignSelf='flex-end'; go.onclick=()=>send(c.mk(vals())); row.appendChild(go);
    (c.extra||[]).forEach(([lab,fn])=>{const e=document.createElement('button');e.className='cmd';e.textContent=lab;e.style.alignSelf='flex-end';e.onclick=()=>send(fn(vals()));row.appendChild(e);});
    card.appendChild(row);
  }
  return card;
}
poll();
</script></body></html>"""

def main():
    srv = ThreadingHTTPServer(("127.0.0.1", WEB_PORT), Handler)
    url = f"http://127.0.0.1:{WEB_PORT}/"
    print("=" * 56)
    print(" Bruce Local Serial Panel")
    print(f"   serial port : {PORT or '(auto-detect)'} @ {BAUD}")
    print(f"   open in your browser:  {url}")
    print("   press Ctrl+C here to stop")
    print("=" * 56)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")

if __name__ == "__main__":
    main()
