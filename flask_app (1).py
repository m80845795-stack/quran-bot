import json, os, requests, threading, io
from datetime import datetime, timedelta, timezone
from flask import Flask, request

TOKEN = "9055840127:AAF53Fl3j4D9Cn2dfz8BvjV2fTpUQEApVxA"
API = f"https://api.telegram.org/bot{TOKEN}"
DB = "/home/qurankareem4/users.json"
app = Flask(__name__)

SURAHS = "الفاتحة البقرة آل عمران النساء المائدة الأنعام الأعراف الأنفال التوبة يونس هود يوسف الرعد إبراهيم الحجر النحل الإسراء الكهف مريم طه الأنبياء الحج المؤمنون النور الفرقان الشعراء النمل القصص العنكبوت الروم لقمان السجدة الأحزاب سبأ فاطر يس الصافات ص الزمر غافر فصلت الشورى الزخرف الدخان الجاثية الأحقاف محمد الفتح الحجرات ق الذاريات الطور النجم القمر الرحمن الواقعة الحديد المجادلة الحشر الممتحنة الصف الجمعة المنافقون التغابن الطلاق التحريم الملك القلم الحاقة المعارج نوح الجن المزمل المدثر القيامة الإنسان المرسلات النبأ النازعات عبس التكوير الانفطار المطففين الانشقاق البروج الطارق الأعلى الغاشية الفجر البلد الشمس الليل الضحى الشرح التين العلق القدر البينة الزلزلة العاديات القارعة التكاثر العصر الهمزة الفيل قريش الماعون الكوثر الكافرون النصر المسد الإخلاص الفلق الناس".split()
SURAHS = SURAHS[:2] + ["آل عمران"] + SURAHS[4:]

RECITERS = [
 ("ناصر القطامي", "https://server6.mp3quran.net/qtm"),
 ("المنشاوي", "https://server10.mp3quran.net/minsh"),
 ("عبد الباسط عبد الصمد", "https://server7.mp3quran.net/basit"),
 ("محمود خليل الحصري", "https://server13.mp3quran.net/husr"),
 ("ماهر المعيقلي", "https://server12.mp3quran.net/maher"),
]

def load():
    try:
        return json.load(open(DB))
    except:
        return {}

def save(d):
    json.dump(d, open(DB, "w"))

def send(chat, text, kb=None):
    data = {"chat_id": chat, "text": text}
    if kb:
        data["reply_markup"] = json.dumps(kb)
    requests.post(API + "/sendMessage", data=data, timeout=20)

def main_kb():
    return {"keyboard": [[{"text": "السور"}], [{"text": "مواقيت الصلاة", "request_location": True}]],
            "resize_keyboard": True}

def surah_page(chat, page):
    rows = []
    for i in range(page*10, min(page*10+10, 114)):
        rows.append([{"text": f"{i+1}- {SURAHS[i]}", "callback_data": f"s:{i+1}"}])
    nav = []
    if page > 0:
        nav.append({"text": "اللي قبلها", "callback_data": f"p:{page-1}"})
    if page < 11:
        nav.append({"text": "اللي بعدها", "callback_data": f"p:{page+1}"})
    if nav:
        rows.append(nav)
    send(chat, "اختار سورة:", {"inline_keyboard": rows})

def prayer_times(lat, lon):
    r = requests.get("https://api.aladhan.com/v1/timings",
        params={"latitude": lat, "longitude": lon, "method": 5}, timeout=20)
    return r.json()["data"]["timings"]

def send_audio_smart(chat, n, name, url):
    try:
        size = int(requests.head(url, timeout=20).headers.get("Content-Length", 0))
    except Exception:
        size = 0
    if 0 < size <= 19 * 1024 * 1024:
        r = requests.post(API + "/sendAudio", data={
            "chat_id": chat, "audio": url,
            "title": f"سورة {SURAHS[n-1]}", "performer": name}, timeout=60)
        if r.ok:
            return
    send(chat, "السورة كبيرة، هنزلها وأقسمهالك أجزاء وأبعتها جزء جزء، استنى شوية...")
    data = None
    for _ in range(3):
        try:
            data = requests.get(url, timeout=300).content
            if data:
                break
        except Exception:
            data = None
    if not data:
        send(chat, "حصلت مشكلة في التنزيل، جرب تاني بعد شوية")
        return
    step = 15 * 1024 * 1024
    parts = [data[i:i+step] for i in range(0, len(data), step)]
    for idx, part in enumerate(parts, 1):
        for _ in range(3):
            try:
                r = requests.post(API + "/sendAudio",
                    data={"chat_id": chat,
                          "title": f"سورة {SURAHS[n-1]} - جزء {idx} من {len(parts)}",
                          "performer": name},
                    files={"audio": (f"{n:03d}_{idx}.mp3", io.BytesIO(part), "audio/mpeg")},
                    timeout=300)
                if r.ok:
                    break
            except Exception:
                pass
    send(chat, "خلصت، دي السورة كاملة على أجزاء ✅")

@app.route("/")
def home():
    return "✿ قُـرْآن كَـرِيم ✿ شغال"

@app.route("/webhook", methods=["POST"])
def webhook():
    u = request.get_json(force=True)
    users = load()
    if "callback_query" in u:
        q = u["callback_query"]
        chat = q["message"]["chat"]["id"]
        data = q["data"]
        requests.post(API + "/answerCallbackQuery",
                      data={"callback_query_id": q["id"]}, timeout=20)
        if data.startswith("p:"):
            surah_page(chat, int(data[2:]))
        elif data.startswith("s:"):
            n = int(data[2:])
            kb = {"inline_keyboard": [[
                {"text": "أقراها", "callback_data": f"r:{n}"},
                {"text": "أسمعها", "callback_data": f"l:{n}"}]]}
            send(chat, f"سورة {SURAHS[n-1]}، تقراها ولا تسمعها؟", kb)
        elif data.startswith("r:"):
            n = int(data[2:])
            try:
                r = requests.get(f"https://api.alquran.cloud/v1/surah/{n}/quran-uthmani", timeout=20)
                ayahs = r.json()["data"]["ayahs"]
                text = f"سورة {SURAHS[n-1]}\n\n" + " ".join(
                    a["text"] + f" ({a['numberInSurah']})" for a in ayahs)
                for i in range(0, len(text), 3500):
                    send(chat, text[i:i+3500])
            except Exception:
                send(chat, "حصلت مشكلة، جرب تاني بعد شوية")
        elif data.startswith("l:"):
            n = int(data[2:])
            rows = [[{"text": name, "callback_data": f"a:{n}:{i}"}]
                    for i, (name, url) in enumerate(RECITERS)]
            send(chat, "تسمعها بصوت مين؟", {"inline_keyboard": rows})
        elif data.startswith("a:"):
            _, n, i = data.split(":")
            n, i = int(n), int(i)
            name, base = RECITERS[i]
            threading.Thread(target=send_audio_smart,
                args=(chat, n, name, f"{base}/{n:03d}.mp3"),
                daemon=True).start()
        return "ok"

    msg = u.get("message", {})
    chat = msg.get("chat", {}).get("id")
    if not chat:
        return "ok"
    users.setdefault(str(chat), {})
    if "location" in msg:
        loc = msg["location"]
        users[str(chat)] = {"lat": loc["latitude"], "lon": loc["longitude"]}
        save(users)
        try:
            t = prayer_times(loc["latitude"], loc["longitude"])
            send(chat, "مواقيت الصلاة عندك النهارده:\n"
                 f"الفجر {t['Fajr']}\nالشروق {t['Sunrise']}\nالظهر {t['Dhuhr']}\n"
                 f"العصر {t['Asr']}\nالمغرب {t['Maghrib']}\nالعشاء {t['Isha']}\n\n"
                 "وهفكرك قبل كل صلاة بـ 10 دقايق إن شاء الله", main_kb())
        except Exception:
            send(chat, "حفظت موقعك، بس المواقيت مش راضية تيجي دلوقتي، جرب تاني", main_kb())
    elif msg.get("text") == "السور":
        surah_page(chat, 0)
    else:
        save(users)
        send(chat, "أهلاً بيك في ✿ قُـرْآن كَـرِيم ✿\n"
             "اختار سورة تقراها أو تسمعها، وحدد موقعك عشان نفكرك بالصلاة", main_kb())
    return "ok"

@app.route("/tick")
def tick():
    now = datetime.now(timezone(timedelta(hours=2)))
    users = load()
    for chat, info in users.items():
        if now.minute % 10 == 0 and 6 <= now.hour < 24:
            send(chat, "صلي على النبي ﷺ")
        if "lat" in info:
            try:
                t = prayer_times(info["lat"], info["lon"])
                for name, key in [("الفجر","Fajr"),("الظهر","Dhuhr"),("العصر","Asr"),
                                  ("المغرب","Maghrib"),("العشاء","Isha")]:
                    h, m = map(int, t[key][:5].split(":"))
                    target = now.replace(hour=h, minute=m) - timedelta(minutes=10)
                    if now.hour == target.hour and now.minute == target.minute:
                        send(chat, f"فاضل 10 دقايق على صلاة {name}، قوم اتوضى 🤲")
            except Exception:
                pass
    return "ok"