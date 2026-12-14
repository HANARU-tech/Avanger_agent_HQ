import os, json
from http.server import HTTPServer, BaseHTTPRequestHandler

MEMORY_FILE = "vision_memory.json"

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Avengers HQ - 2D Virtual Office</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', sans-serif; }
  body { background: #0a0d12; color: #e6edf3; display: flex; flex-direction: column; min-height: 100vh; }
  header { background: #141922; padding: 12px 18px; border-bottom: 1px solid #2b3340; display: flex; justify-content: space-between; align-items: center; }
  header h1 { font-size: 16px; color: #ff9f43; letter-spacing: 1px; }
  .badge { background: #1f6feb; color: #fff; padding: 4px 10px; border-radius: 12px; font-size: 11px; font-weight: bold; }
  .container { display: flex; flex-wrap: wrap; flex: 1; }
  .office-wrap { flex: 1; min-width: 320px; padding: 14px; display: flex; flex-direction: column; align-items: center; }
  
  /* 2D Game Office Map */
  .office-map {
    width: 100%; max-width: 680px; height: 420px;
    background: #1c1917;
    background-image: linear-gradient(#292524 1px, transparent 1px), linear-gradient(90deg, #292524 1px, transparent 1px);
    background-size: 28px 28px;
    border: 3px solid #44403c; border-radius: 14px;
    position: relative; overflow: hidden;
    box-shadow: 0 12px 35px rgba(0,0,0,0.75);
  }
  .zone {
    position: absolute; border: 2px dashed rgba(255,255,255,0.18); border-radius: 10px;
    padding: 6px 8px; font-size: 10px; color: #a8a29e; text-transform: uppercase; letter-spacing: 0.8px;
  }
  .z-cmd { top: 12px; left: 12px; width: 45%; height: 115px; background: rgba(217, 119, 6, 0.12); border-color: #d97706; }
  .z-radar { top: 12px; right: 12px; width: 45%; height: 115px; background: rgba(59, 130, 246, 0.12); border-color: #3b82f6; }
  .z-lounge { top: 142px; left: 22%; width: 56%; height: 125px; background: rgba(16, 185, 129, 0.10); border-color: #10b981; text-align: center; }
  .z-lab { bottom: 12px; left: 12px; width: 45%; height: 120px; background: rgba(239, 68, 68, 0.12); border-color: #ef4444; }
  .z-vault { bottom: 12px; right: 12px; width: 45%; height: 120px; background: rgba(168, 85, 247, 0.12); border-color: #a855f7; }

  .desk {
    position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%);
    background: #57534e; border: 1px solid #78716c; border-radius: 4px;
    padding: 2px 10px; font-size: 9px; color: #fafaf9;
  }

  /* Walking & Working Character Sprites */
  .char {
    position: absolute; display: flex; flex-direction: column; align-items: center;
    transition: top 2.5s ease-in-out, left 2.5s ease-in-out; z-index: 10;
  }
  .bubble {
    background: #ffffff; color: #111827; font-size: 10px; font-weight: 600;
    padding: 3px 7px; border-radius: 8px; margin-bottom: 3px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.5); white-space: nowrap; max-width: 140px;
    overflow: hidden; text-overflow: ellipsis;
  }
  .sprite { font-size: 24px; filter: drop-shadow(0 3px 3px rgba(0,0,0,0.8)); animation: bob 0.9s infinite alternate; }
  .tag { background: rgba(0,0,0,0.8); color: #fff; font-size: 9px; padding: 1px 6px; border-radius: 4px; margin-top: 2px; border: 1px solid #52525b; }
  @keyframes bob { from { transform: translateY(0px); } to { transform: translateY(-4px); } }

  /* Right Comms Panel */
  .comms { width: 100%; max-width: 360px; background: #141922; border-left: 1px solid #2b3340; padding: 15px; display: flex; flex-direction: column; }
  .comms h3 { font-size: 13px; color: #ff9f43; margin-bottom: 10px; border-bottom: 1px solid #2b3340; padding-bottom: 6px; }
  .feed { display: flex; flex-direction: column; gap: 8px; font-size: 12px; max-height: 360px; overflow-y: auto; }
  .msg { background: #0a0d12; border-left: 3px solid #3b82f6; padding: 8px; border-radius: 5px; }
  .msg b { color: #60a5fa; }
</style>
</head>
<body>
<header>
  <h1>🏢 AGENT HQ • 127.0.0.1:4747</h1>
  <span class="badge" id="topStat">6/6 ACTIVE • 0 SCANS</span>
</header>

<div class="container">
  <div class="office-wrap">
    <div class="office-map" id="map">
      <div class="zone z-cmd">Commander Suite<div class="desk">🖥️ Strategy Desk</div></div>
      <div class="zone z-radar">24/7 Cloud Radar<div class="desk">🛰️ Bounty Feed</div></div>
      <div class="zone z-lounge">☕ Central Strategy Table & Lounge<div class="desk">🎱 Team Sync Zone</div></div>
      <div class="zone z-lab">Red-Team Cyber Lab<div class="desk">🛡️ Sec & AI Scanners</div></div>
      <div class="zone z-vault">Report & Memory Vault<div class="desk">💎 VISION & KAREN</div></div>

      <!-- 6 Live Agents -->
      <div class="char" id="c-zhang" style="top:35px; left:18%;">
  <div class="bubble" id="b-zhang">At your service, Boss.</div>
  <div class="sprite">
    <svg width="44" height="52" viewBox="0 0 64 76" xmlns="http://w3.org">
      <!-- Sleek Black Hair -->
      <path d="M18 24 C16 10, 48 10, 46 24 C47 18, 42 14, 32 14 C22 14, 17 18, 18 24 Z" fill="#111827"/>
      <path d="M19 20 L25 14 L32 18 L39 13 L45 20" fill="#1f2937"/>
      <!-- Handsome Fair/White Face -->
      <path d="M20 22 Q20 40 32 43 Q44 40 44 22 Q44 15 32 15 Q20 15 20 22 Z" fill="#fff7ed" stroke="#fed7aa" stroke-width="1"/>
      <!-- Sharp Eyebrows & Glowing Cyan Robot Eyes -->
      <path d="M23 24 L29 25" stroke="#111827" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M41 24 L35 25" stroke="#111827" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="26" cy="27.5" r="2" fill="#06b6d4"/>
      <circle cx="38" cy="27.5" r="2" fill="#06b6d4"/>
      <!-- Subtle Cybernetic Cheek Line -->
      <path d="M42 30 L40 35 L37 37" stroke="#38bdf8" stroke-width="1" fill="none" opacity="0.8"/>
      <!-- Calm Smile -->
      <path d="M28 36 Q32 38.5 36 36" stroke="#fb7185" stroke-width="1.3" fill="none" stroke-linecap="round"/>
      <!-- Futuristic White & Silver Robot Suit -->
      <path d="M14 72 L18 47 Q32 52 46 47 L50 72 Z" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.5"/>
      <path d="M26 48 L32 58 L38 48" fill="none" stroke="#0284c7" stroke-width="2"/>
      <circle cx="32" cy="63" r="3" fill="#06b6d4"/>
    </svg>
  </div>
  <div class="tag" style="border-color:#06b6d4; color:#67e8f9;">ZHANG (AI Core)</div>
</div>
      <div class="char" id="c-friday" style="top:35px; left:68%;"><div class="bubble" id="b-friday">Watching HackerOne...</div><div class="sprite">👩‍💻</div><div class="tag">FRIDAY</div></div>
      <div class="char" id="c-ultron" style="top:310px; left:12%;"><div class="bubble" id="b-ultron">Headers & JS ready</div><div class="sprite">🤖</div><div class="tag">ULTRON</div></div>
      <div class="char" id="c-edith" style="top:310px; left:32%;"><div class="bubble" id="b-edith">Scanning AI bots...</div><div class="sprite">🕵️</div><div class="tag">EDITH</div></div>
      <div class="char" id="c-karen" style="top:310px; left:62%;"><div class="bubble" id="b-karen">Report template set</div><div class="sprite">👩‍🔬</div><div class="tag">KAREN</div></div>
      <div class="char" id="c-vision" style="top:310px; left:80%;"><div class="bubble" id="b-vision">Memory 100% synced</div><div class="sprite">🧙‍♂️</div><div class="tag">VISION</div></div>
    </div>
  </div>

  <div class="comms">
    <h3>📡 AGENT COMMUNICATION</h3>
    <div class="feed" id="feed"></div>
  </div>
</div>

<script>
const spots = {
  zhang:  [{t:35,l:18}, {t:165,l:42}, {t:42,l:24}],
  friday: [{t:35,l:68}, {t:165,l:55}, {t:45,l:74}],
  ultron: [{t:310,l:12}, {t:185,l:34}, {t:305,l:20}],
  edith:  [{t:310,l:32}, {t:190,l:48}, {t:315,l:25}],
  karen:  [{t:310,l:62}, {t:180,l:60}, {t:305,l:68}],
  vision: [{t:310,l:80}, {t:45,l:35},  {t:315,l:76}]
};

const chatter = {
  zhang:  ["Coordinating team...", "Checking memory...", "Ready for Boss order!"],
  friday: ["New scope detected!", "Syncing GitHub Cloud...", "Monitoring targets..."],
  ultron: ["Auditing security...", "Checking JS secrets...", "Firewall passive check"],
  edith:  ["Probing AI endpoints...", "Swagger docs clear", "OSINT recon active"],
  karen:  ["Drafting summary...", "Formatting report...", "Ready to submit!"],
  vision: ["Saving scan logs...", "Knowledge updated", "All 6 agents synced"]
};

function moveAgents() {
  Object.keys(spots).forEach(name => {
    const el = document.getElementById('c-' + name);
    const b = document.getElementById('b-' + name);
    const list = spots[name];
    const pick = list[Math.floor(Math.random() * list.length)];
    el.style.top = pick.t + 'px';
    el.style.left = pick.l + '%';
    const lines = chatter[name];
    b.innerText = lines[Math.floor(Math.random() * lines.length)];
  });
}

async function syncData() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    const scans = data.scan_history || [];
    const plans = data.master_plan || [];
    document.getElementById('topStat').innerText = `6/6 ACTIVE • ${scans.length} SCANS`;
    const feed = document.getElementById('feed');
    feed.innerHTML = '';
    plans.slice(-2).forEach(p => {
      feed.innerHTML += `<div class="msg"><b>ZHANG → VISION:</b> Saved goal: "${p.substring(0,90)}..."</div>`;
    });
    scans.slice(-5).reverse().forEach(s => {
      feed.innerHTML += `<div class="msg" style="border-color:#10b981;"><b>ULTRON & EDITH (${s.target}):</b> ${s.summary.substring(0,110)}...</div>`;
    });
    if (!feed.innerHTML) {
      feed.innerHTML = '<div class="msg"><b>ZHANG:</b> Avengers HQ online, Boss! Send any domain on Telegram to see live team action.</div>';
    }
  } catch (e) {}
}

setInterval(moveAgents, 3200);
syncData();
setInterval(syncData, 4000);
</script>
</body>
</html>
"""

class HQHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            data = json.load(open(MEMORY_FILE)) if os.path.exists(MEMORY_FILE) else {}
            self.wfile.write(json.dumps(data).encode())
        else:
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())
    def log_message(self, format, *args):
        pass

def start_office_server():
    server = HTTPServer(("127.0.0.1", 4747), HQHandler)
    print("🏢 2D Game-Style Avengers HQ Live at: http://127.0.0.1:4747")
    server.serve_forever()

if __name__ == "__main__":
    start_office_server()
