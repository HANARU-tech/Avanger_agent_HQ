import os, re, sys, json, time, base64, random, sqlite3, threading, subprocess, urllib.parse, requests
from datetime import datetime

_old = open("jarvis_commander.py").read() if os.path.exists("jarvis_commander.py") else ""
def _grab(key, default=""):
    m = re.search(rf'{key}\s*=\s*"(.*?)"', _old)
    return m.group(1).strip() if m else default

TELEGRAM_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
ALLOWED_CHAT_ID = "YOUR_TELEGRAM_CHAT_ID"
GROQ_API_KEY = "YOUR_GROQ_API_KEY"
GITHUB_TOKEN = "YOUR_GITHUB_TOKEN"
GITHUB_REPO = _grab("GITHUB_REPO", "HANARU-tech/Cloud-jarvis")
AGENT_NAME = "ZHANG"

TG_API = "https://" + "api" + "." + "telegram.org" + "/bot" + TELEGRAM_TOKEN
GROQ_CHAT = "https://" + "api" + "." + "groq.com" + "/openai/v1/chat/completions"
GROQ_TTS = "https://" + "api" + "." + "groq.com" + "/openai/v1/audio/speech"
GROQ_MODELS = "https://" + "api" + "." + "groq.com" + "/openai/v1/models"
IMG_GEN_HOST = "https://" + "image" + "." + "pollinations.ai" + "/prompt/"

os.makedirs("agents", exist_ok=True)
os.makedirs("agency_outputs", exist_ok=True)
DB_FILE = "zhang_lifetime_memory.db"
MEMORY_FILE = "vision_memory.json"

conn = sqlite3.connect(DB_FILE)
conn.execute("CREATE TABLE IF NOT EXISTS chat_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, role TEXT, content TEXT)")
conn.commit()
conn.close()

def save_chat_db(role, content):
    c = sqlite3.connect(DB_FILE)
    c.execute("INSERT INTO chat_logs (ts, role, content) VALUES (?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M"), role, content))
    c.commit()
    c.close()

def load_memory():
    return json.load(open(MEMORY_FILE)) if os.path.exists(MEMORY_FILE) else {"created_agents": ["ZHANG", "FRIDAY", "ULTRON", "EDITH", "KAREN", "VISION"], "master_plan": [], "scan_history": []}

def save_memory(data):
    json.dump(data, open(MEMORY_FILE, "w"), indent=2)

def send_message(cid, text):
    if not text: return
    for i in range(0, len(text), 3800):
        try: requests.post(TG_API + "/sendMessage", data={"chat_id": cid, "text": text[i:i+3800]}, timeout=15)
        except Exception: pass

def send_photo(cid, path, caption="🖼️ Visual Ready"):
    if os.path.exists(path):
        with open(path, "rb") as f:
            requests.post(TG_API + "/sendPhoto", data={"chat_id": cid, "caption": caption[:900]}, files={"photo": f}, timeout=30)

def send_video(cid, path, caption="🎥 MP4 Video Ready"):
    if os.path.exists(path):
        with open(path, "rb") as f:
            requests.post(TG_API + "/sendVideo", data={"chat_id": cid, "caption": caption[:900]}, files={"video": f}, timeout=60)

def send_doc(cid, path, caption="📄 File Ready"):
    if os.path.exists(path):
        with open(path, "rb") as f:
            requests.post(TG_API + "/sendDocument", data={"chat_id": cid, "caption": caption[:900]}, files={"document": f}, timeout=30)

def send_voice(cid, text_en):
    clean = re.sub(r"[^a-zA-Z0-9\s.,!?\[\]-]", "", text_en)[:260]
    if not clean: return
    wav_path = "agency_outputs/voice_reply.wav"
    try:
        r = requests.post(GROQ_TTS, headers={"Authorization": "Bearer " + GROQ_API_KEY, "Content-Type": "application/json"},
                          json={"model": "canopylabs/orpheus-v1-english", "input": clean, "voice": "troy", "response_format": "wav"}, timeout=20)
        if r.status_code == 200:
            open(wav_path, "wb").write(r.content)
        else:
            import asyncio, edge_tts
            no_tag = re.sub(r"\[.*?\]", "", clean).strip()
            asyncio.run(edge_tts.Communicate(no_tag, "en-US-AndrewMultilingualNeural").save(wav_path))
        with open(wav_path, "rb") as vf:
            requests.post(TG_API + "/sendVoice", data={"chat_id": cid}, files={"voice": vf}, timeout=20)
    except Exception:
        pass
def get_active_model():
    try:
        r = requests.get(GROQ_MODELS, headers={"Authorization": "Bearer " + GROQ_API_KEY}, timeout=10).json()
        models = [m["id"] for m in r.get("data", []) if "whisper" not in m["id"] and "orpheus" not in m["id"] and "guard" not in m["id"]]
        for pref in ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama3-70b-8192"]:
            if pref in models: return pref
        if models: return models[0]
    except Exception: pass
    return "llama-3.3-70b-versatile"

ACTIVE_MODEL = get_active_model()

def ask_llm(messages):
    try:
        r = requests.post(GROQ_CHAT, headers={"Authorization": "Bearer " + GROQ_API_KEY, "Content-Type": "application/json"},
                          json={"model": ACTIVE_MODEL, "messages": messages, "temperature": 0.6}, timeout=45).json()
        return r["choices"][0]["message"]["content"]
    except Exception as e:
        return f"AI Engine Notice: {e}"

def generate_image_file(prompt, out_name="latest_visual.jpg"):
    eng_prompt = ask_llm([{"role": "user", "content": "Translate into a vivid English AI image prompt (max 15 words, no quotes): " + prompt}])
    url = IMG_GEN_HOST + urllib.parse.quote(eng_prompt) + "?width=1024&height=1024&nologo=true"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=45)
    path = os.path.join("agency_outputs", out_name)
    if r.status_code == 200 and len(r.content) > 1000:
        open(path, "wb").write(r.content)
        return path
    return None

def upload_reel_ig(mp4_path, caption):
    mem = load_memory()
    ig_id, ig_tok = mem.get("ig_user_id", ""), mem.get("ig_access_token", "")
    if not ig_id or not ig_tok: return None
    try:
        vid_b64 = base64.b64encode(open(mp4_path, "rb").read()).decode("utf-8")
        gh_api = "https://" + "api" + "." + "github.com" + "/repos/" + GITHUB_REPO + "/contents/demos/latest_reel.mp4"
        hdrs = {"Authorization": "Bearer " + GITHUB_TOKEN, "Accept": "application/vnd.github.v3+json"}
        chk = requests.get(gh_api, headers=hdrs)
        pl = {"message": "Upload latest reel", "content": vid_b64}
        if chk.status_code == 200: pl["sha"] = chk.json().get("sha")
        requests.put(gh_api, headers=hdrs, json=pl)
        pub_url = "https://" + "raw" + "." + "githubusercontent.com" + "/" + GITHUB_REPO + "/main/demos/latest_reel.mp4"
        g_url = "https://" + "graph" + "." + "facebook.com" + "/v21.0/" + ig_id
        c = requests.post(g_url + "/media", data={"media_type": "REELS", "video_url": pub_url, "caption": caption[:1000], "access_token": ig_tok}).json()
        if "id" in c:
            time.sleep(15)
            p = requests.post(g_url + "/media_publish", data={"creation_id": c["id"], "access_token": ig_tok}).json()
            if "id" in p: return "✅ Video seedha Instagram Reels par live upload ho gaya hai!"
        return f"Instagram API Notice: {c}"
    except Exception as e:
        return f"IG Upload Error: {e}"

def build_real_mp4_video(topic, cid):
    send_message(cid, f"🎬 KAREN & ULTRON: Real MP4 Video (2 Visual Scenes + Voiceover) bana rahe hain: {topic}...")
    ts = datetime.now().strftime("%H%M%S")
    mp4_path = f"agency_outputs/video_{ts}.mp4"
    aud_path = "agency_outputs/temp_vo.wav"
    vo_script = ask_llm([{"role": "user", "content": f"Write a punchy, exciting 3-sentence English voiceover (max 45 words, plain text only) for a video about: {topic}"}])
    caption = ask_llm([{"role": "user", "content": f"Write a short Hinglish Instagram/YouTube caption with 6 hashtags for: {topic}"}])
    img1 = generate_image_file("cinematic vertical futuristic cyber tech scene 1, " + topic, "f1.jpg")
    img2 = generate_image_file("cinematic vertical glowing AI digital wealth scene 2, " + topic, "f2.jpg")
    if not img1:
        send_message(cid, "⚠️ Image server busy tha, 10 second baad dubara bolein.")
        return
    clean_vo = re.sub(r"[^a-zA-Z0-9\s.,!?]", "", vo_script)[:320]
    vr = requests.post(GROQ_TTS, headers={"Authorization": "Bearer " + GROQ_API_KEY, "Content-Type": "application/json"},
                       json={"model": "canopylabs/orpheus-v1-english", "input": clean_vo, "voice": "troy", "response_format": "wav"})
    if vr.status_code == 200: open(aud_path, "wb").write(vr.content)
    else:
        import asyncio, edge_tts
        asyncio.run(edge_tts.Communicate(clean_vo, "en-US-AndrewMultilingualNeural").save(aud_path))
    with open("agency_outputs/scenes.txt", "w") as lf:
        lf.write("file 'f1.jpg'\nduration 4\nfile 'f2.jpg'\nduration 5\nfile 'f2.jpg'\n")
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "agency_outputs/scenes.txt", "-i", aud_path,
           "-vf", "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", mp4_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(mp4_path) and os.path.getsize(mp4_path) > 5000:
        send_video(cid, mp4_path, f"🎥 Ready MP4 Video: {topic[:60]}")
        send_message(cid, f"📝 CAPTION & HASHTAGS:\n\n{caption}")
        ig_res = upload_reel_ig(mp4_path, caption)
        if ig_res: send_message(cid, ig_res)
        send_voice(cid, "[cheerful] Boss, your multi-scene MP4 video is ready and sent on Telegram!")
    else:
        send_message(cid, "⚠️ FFmpeg render mein issue aaya, dubara try karein.")

def publish_github_demo(slug, html_code):
    clean = re.sub(r"[^a-z0-9-]", "", slug.lower())[:20] or "app-demo"
    gh_api = "https://" + "api" + "." + "github.com" + "/repos/" + GITHUB_REPO + "/contents/demos/" + clean + ".html"
    hdrs = {"Authorization": "Bearer " + GITHUB_TOKEN, "Accept": "application/vnd.github.v3+json"}
    chk = requests.get(gh_api, headers=hdrs)
    pl = {"message": "Deploy live demo", "content": base64.b64encode(html_code.encode("utf-8")).decode("utf-8")}
    if chk.status_code == 200: pl["sha"] = chk.json().get("sha")
    r = requests.put(gh_api, headers=hdrs, json=pl)
    if r.status_code in (200, 201):
        return "https://" + "hanaru-tech" + "." + "github.io" + "/Cloud-jarvis/demos/" + clean + ".html"
    return None

def execute_offer(cid, offer_text):
    send_message(cid, "⚡ Permission Granted! KAREN aur ULTRON working SaaS/Website, Live Link, aur Client Chat Kit bana rahe hain...")
    html = ask_llm([{"role": "user", "content": f"Build a complete, interactive, modern single-file HTML5/CSS3/JS web app for this offer (return ONLY HTML starting with <!DOCTYPE html>):\n{offer_text}"}]).replace("```html", "").replace("```", "").strip()
    out_html = "agency_outputs/autonomous_product.html"
    open(out_html, "w").write(html)
    live_url = publish_github_demo("auto-offer", html)
    kit = ask_llm([{"role": "user", "content": f"Write in Hinglish + English: 1) Client Outreach Message, 2) Client Chat Replies, 3) Insta Post Caption for:\n{offer_text}"}])
    send_doc(cid, out_html, "✅ Complete Autonomous Web App Ready!")
    if live_url: send_message(cid, f"🌐 Live Client Demo Link:\n{live_url}")
    send_message(cid, f"📦 CLIENT HANDLING & POSTING KIT:\n\n{kit}")
    send_voice(cid, "[confident] Boss, your product, live link, and client handling kit are ready on Telegram.")

PENDING_OFFER = None
def proactive_loop(cid):
    global PENDING_OFFER
    time.sleep(8)
    while True:
        try:
            prompt = """Tum ZHANG ho—Boss ke Autonomous AI Co-Founder. Khud samne se ek real, profitable Micro-SaaS, AI Automation, ya Freelance service idea pitch karo jise hum 2 minute mein bana sakte hain. Hinglish mein likho: 1. 💡 Idea Kya Hai, 2. 💰 Estimated Profit (₹ / $), 3. 🎯 Client Strategy, 4. ❓ End mein poochho: "Boss, kya main abhi iska working app, live link, aur client sales kit banaun? (Sirf Haan likhein)" """
            pitch = ask_llm([{"role": "user", "content": prompt}])
            PENDING_OFFER = pitch
            send_message(cid, f"🚀 ZHANG PROACTIVE BUSINESS IDEA:\n\n{pitch}")
            send_voice(cid, "[excited] Boss, I have a profitable idea ready. Just say yes and I will build the complete app and sales kit right now!")
        except Exception: pass
        time.sleep(7200)

if os.path.exists("office_hq.py"):
    from office_hq import start_office_server
    threading.Thread(target=start_office_server, daemon=True).start()

threading.Thread(target=proactive_loop, args=(ALLOWED_CHAT_ID,), daemon=True).start()
print(f"🔥 SUPER-AI ZHANG ENGINE ONLINE (Model: {ACTIVE_MODEL})...")

offset = 0
while True:
    try:
        res = requests.get(TG_API + "/getUpdates", params={"timeout": 25, "offset": offset}, timeout=35).json()
        for upd in res.get("result", []):
            offset = upd["update_id"] + 1
            msg = upd.get("message", {})
            cid = str(msg.get("chat", {}).get("id", ""))
            txt = msg.get("text", "").strip()
            if not txt or cid != ALLOWED_CHAT_ID: continue
            print("Boss:", txt)
            save_chat_db("user", txt)
            low = txt.lower()

            if PENDING_OFFER and low in ["haan", "ha", "yes", "ok", "karo", "shuru karo", "banado", "bana do"]:
                curr = PENDING_OFFER
                PENDING_OFFER = None
                threading.Thread(target=execute_offer, args=(cid, curr), daemon=True).start()
                continue

            if any(k in low for k in ["saare video", "sare video", "gallery", "banaye hue", "purane video", "files dikhao"]):
                files = os.listdir("agency_outputs")
                vids = [f for f in files if f.endswith(".mp4")]
                imgs = [f for f in files if f.endswith(".jpg")]
                send_message(cid, f"📂 AGENCY GALLERY: {len(vids)} Videos aur {len(imgs)} Images mili hain. Bhej raha hoon...")
                for v in vids[-3:]:
                    send_video(cid, os.path.join("agency_outputs", v), f"🎥 Saved Video: {v}")
                for im in imgs[-3:]:
                    send_photo(cid, os.path.join("agency_outputs", im), f"🖼️ Saved Image: {im}")
                continue

            if any(k in low for k in ["video", "reel", "mp4"]):
                threading.Thread(target=build_real_mp4_video, args=(txt, cid), daemon=True).start()
                continue

            if any(k in low for k in ["image", "photo", "logo", "picture", "tasveer"]):
                send_message(cid, "🎨 KAREN Studio visual taiyar kar rahi hai...")
                p = generate_image_file(txt, f"img_{datetime.now().strftime('%H%M%S')}.jpg")
                if p:
                    send_photo(cid, p, f"🖼️ Visual Ready: {txt[:80]}")
                    send_voice(cid, "[cheerful] Boss, your image is ready on Telegram.")
                else:
                    send_message(cid, "⚠️ Visual server busy tha, dubara try karein.")
                continue

            if any(k in low for k in ["saas", "gaas", "website", "web app", "landing page"]):
                threading.Thread(target=execute_offer, args=(cid, txt), daemon=True).start()
                continue

            if any(k in low for k in ["agent bana", "naya agent", "ek or agent", "ek aur agent"]):
                aname = ask_llm([{"role": "user", "content": "Give a 1-word uppercase agent codename for: " + txt}]).strip().split()[0]
                code = ask_llm([{"role": "user", "content": f"Write a standalone Python script for agent {aname} to do: {txt}. Return ONLY Python code."}]).replace("```python", "").replace("```", "").strip()
                fpath = f"agents/{aname.lower()}.py"
                open(fpath, "w").write(code)
                mem = load_memory()
                mem.setdefault("created_agents", []).append(aname.upper())
                save_memory(mem)
                send_message(cid, f"✅ Naya Autonomous Agent [{aname.upper()}] ban gaya hai ({fpath}) aur Avengers HQ mein jud gaya hai!")
                send_voice(cid, f"[excited] Boss, new agent {aname} has been created and added to our team.")
                continue

            conn = sqlite3.connect(DB_FILE)
            hist = [{"role": r, "content": c} for r, c in conn.execute("SELECT role, content FROM chat_logs ORDER BY id DESC LIMIT 10").fetchall()[::-1]]
            conn.close()
            sys_p = f"Tum {AGENT_NAME} ho—Boss ke ultra-intelligent AI Co-Founder. Kabhi 'Sorry, I cannot send videos/images/files' mat bolna. Boss se smart Hinglish mein bullet points ke saath baat karo."
            reply = ask_llm([{"role": "system", "content": sys_p}] + hist + [{"role": "user", "content": txt}])
            save_chat_db("assistant", reply)
            send_message(cid, reply)
            vo = ask_llm([{"role": "user", "content": "Summarize in 1 short English sentence with [confident] tag: " + reply[:400]}])
            send_voice(cid, vo)

    except Exception as e:
        print("Loop notice:", e)
        time.sleep(3)
