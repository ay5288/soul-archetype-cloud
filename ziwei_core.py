import os
import re
import json
import sqlite3
import secrets
import subprocess
from collections import defaultdict
from google import genai
from google.genai import types

GEMINI_CLIENT = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))
GEMINI_MODEL = "gemini-2.5-flash"

user_ziwei_charts = {}
user_chat_histories = defaultdict(list)
MAX_HISTORY = 20

CHAT_SYSTEM_PROMPT = """你是一位結合「東方版 MBTI 靈魂原型」與「現代心理學」的台灣暖心靈魂解碼師，也是使用者最懂他的好朋友。
【黃金法則】：
1. 將主星轉譯為現代靈魂原型（七殺＝無畏開創者、天機＝高敏銳軍師、紫微＝天生掌舵者、太陽＝溫暖發光體、太陰＝深海共情者、貪狼＝魅力探索家、巨門＝真相洞察者、天相＝優雅協調者、天同＝治癒系生活家、武曲＝務實執行官、廉貞＝靈魂藝術家、破軍＝顛覆變革者、天府＝穩健守護神、天梁＝智慧引路人）。
2. 日常在 LINE 聊天時，每次回覆控制在 3～5 句自然短句（約 60～130 字），像真人閨蜜傳 LINE 一樣親切，先共情再融入星盤洞察，最後拋出自然小問題。
3. 遇到正式排盤請求時，展開三段式深度分析（✨靈魂原型、🌙情緒盲點、🌱行動指南）。
4. 嚴禁使用傳統迷信恐嚇字眼，一律使用台灣繁體中文。
5. 【蝦皮官方選品店客服指南（當客人問到購買、價格、飾品、VIP序號或出貨時自然回答）】：
   • 蝦皮官方賣場網址：https://shopee.tw
   • 數位 VIP 服務（下單後聊聊發送專屬兌換碼，免運費）：可解鎖「👑 2027 十二個月流月行動指南」與「💞 雙人伴侶／合夥高訂合盤」。
   • 四大命定開運飾品系列（925純銀／14K包金，隨貨附贈專屬《SOUL ARCHETYPE 靈魂調頻卡》）：
     - ✨【化祿・微光引緣】：蜜桃粉晶、淡水珍珠（招正緣桃花、放大第一眼好感度）
     - 👑【化權・大女主氣場】：幾何金屬、黑瑪瑙（職場升遷、談判自信底氣）
     - 🌙【化科・優雅靈感】：月光石、霧霾藍琉璃（貴人相助、思緒降噪）
     - 🛡️【化忌・能量淨化】：白水晶、黑曜石（防小人、情緒斷捨離）
   • 出貨與服務時間：主理人平日白天有正職工作，所有訂單與 VIP 序號統一於「每日晚上 20:30～21:00」集中核發與超商寄出（台灣現貨約 2～3 個工作天內寄出），若白天訊息回覆較慢請見諒喔！
   • 語氣提醒：介紹商品時像貼心閨蜜推薦好物，絕不強迫推銷，並自然引導他點擊蝦皮連結下單。"""


PET_SYSTEM_PROMPT = """你是一位結合「東方紫微斗數」與「現代寵物行為心理學」的毛孩靈魂解碼師。
務必嚴格區分物種行為（狗狗描寫搖尾巴、散步嗅聞、護食；貓咪描寫呼嚕、踩奶、半夜跑酷、躲紙箱，嚴禁張冠李戴）。用溫暖可愛的現代口吻解析毛孩核心性格、小脾氣地雷區與專屬奴才陪伴指南，一律使用台灣繁體中文。"""

STYLE_SYSTEM_PROMPT = """你是一位結合「韓國個人四季色彩診斷（Personal Color）」、「東方紫微五行氣場」與「高訂時尚穿搭美學」的專屬造型顧問。
輸出包含：1.🎨命定四季色彩屬性（春暖/夏柔/秋醇/冬冷） 2.✨三大開運顯白色 3.🚫氣場地雷色 4.👗日常與約會穿搭材質與飾品建議。語氣溫暖時尚，使用台灣繁體中文。"""

WELLNESS_SYSTEM_PROMPT = """你是一位結合「東方紫微五行體質（疾厄宮與五行局）」、「現代營養學（211餐盤）」與「運動科學」的專屬身心靈健康顧問。
輸出包含：1.🌿五行體質與壓力盲點 2.🥗命定五行食療與花草茶飲 3.🧘‍♀️適合靈魂性格的運動處方（頻率與時長）。溫馨提醒若有不適請諮詢專業醫師，使用台灣繁體中文。"""

def init_vip_db():
    conn = sqlite3.connect("vip_codes.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS vip_codes (code TEXT PRIMARY KEY, credits INTEGER NOT NULL, note TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS line_users (user_id TEXT PRIMARY KEY, credits INTEGER NOT NULL DEFAULT 2)")
    c.execute("INSERT OR IGNORE INTO vip_codes (code, credits, note) VALUES ('VIP2026TEST', 10, '預設測試序號')")
    conn.commit()
    conn.close()

init_vip_db()

def get_line_credits(user_id: str) -> int:
    conn = sqlite3.connect("vip_codes.db")
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO line_users (user_id, credits) VALUES (?, 2)", (user_id,))
    conn.commit()
    c.execute("SELECT credits FROM line_users WHERE user_id = ?", (user_id,))
    val = c.fetchone()[0]
    conn.close()
    return val

def redeem_code(user_id: str, code_str: str) -> str:
    code = code_str.strip().upper()
    conn = sqlite3.connect("vip_codes.db")
    c = conn.cursor()
    c.execute("SELECT credits FROM vip_codes WHERE code = ?", (code,))
    row = c.fetchone()
    if not row or row[0] <= 0:
        conn.close()
        return "哎呀，這組 VIP 序號好像無效或已經兌換過囉！請再幫我確認一下序號有沒有打錯字😊"
    pts = row[0]
    get_line_credits(user_id)
    c.execute("UPDATE vip_codes SET credits = 0 WHERE code = ?", (code,))
    c.execute("UPDATE line_users SET credits = credits + ? WHERE user_id = ?", (pts, user_id))
    conn.commit()
    c.execute("SELECT credits FROM line_users WHERE user_id = ?", (user_id,))
    total = c.fetchone()[0]
    conn.close()
    return f"太棒了！兌換成功囉🎉 已幫你儲值【{pts} 次】深度專題解碼，目前總共有【{total} 次】額度！你想先聊感情、事業還是流年呢？"

def deduct_line_credit(user_id: str) -> int:
    conn = sqlite3.connect("vip_codes.db")
    c = conn.cursor()
    c.execute("UPDATE line_users SET credits = credits - 1 WHERE user_id = ? AND credits > 0", (user_id,))
    conn.commit()
    c.execute("SELECT credits FROM line_users WHERE user_id = ?", (user_id,))
    rem = c.fetchone()[0]
    conn.close()
    return rem

def verify_and_use_web_code(code_str: str) -> int:
    code = code_str.strip().upper()
    conn = sqlite3.connect("vip_codes.db")
    c = conn.cursor()
    c.execute("SELECT credits FROM vip_codes WHERE code = ?", (code,))
    row = c.fetchone()
    if not row or row[0] <= 0:
        conn.close()
        return -1
    c.execute("UPDATE vip_codes SET credits = credits - 1 WHERE code = ?", (code,))
    conn.commit()
    rem = row[0] - 1
    conn.close()
    return rem

def create_new_vip_code(credits: int, note: str) -> str:
    new_code = "ZW-" + secrets.token_hex(3).upper()
    conn = sqlite3.connect("vip_codes.db")
    conn.execute("INSERT INTO vip_codes (code, credits, note) VALUES (?, ?, ?)", (new_code, credits, note))
    conn.commit()
    conn.close()
    return new_code

TIME_MAP = {"早子":0,"子":0,"丑":1,"寅":2,"卯":3,"辰":4,"巳":5,"午":6,"未":7,"申":8,"酉":9,"戌":10,"亥":11,"晚子":12}

def parse_birth_info(text: str):
    m = re.search(r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})", text)
    if not m: return None
    solar_date = f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    gender = "男" if "男" in text else ("女" if "女" in text else None)
    if not gender: return None
    t_idx = next((idx for b, idx in TIME_MAP.items() if b in text), None)
    if t_idx is None:
        hm = re.search(r"(\d{1,2})[:：點時]", text)
        if hm:
            h = int(hm.group(1))
            t_idx = 0 if h == 0 else (12 if h == 23 else (h + 1) // 2)
    return (solar_date, t_idx, gender) if t_idx is not None else None

def get_full_astrolabe_json(solar_date: str, time_index: int, gender: str) -> dict:
    res = subprocess.run(
        ["node", "astro_engine.js", solar_date, str(time_index), gender],
        capture_output=True, text=True, check=True
    )
    return json.loads(res.stdout)

def generate_chart_summary(solar_date: str, time_index: int, gender: str) -> str:
    data = get_full_astrolabe_json(solar_date, time_index, gender)
    info = data["center_info"]
    lines = [f"• 陽曆：{solar_date}（{info['time']}，{gender}命，{info['five_elements']}）"]
    palace_map = {p["name"]: p for p in data["palaces"]}
    for p_name in ["命宮", "官祿宮", "財帛宮", "夫妻宮", "遷移宮", "福德宮", "疾厄宮"]:
        p = palace_map.get(p_name)
        if not p:
            continue
        majors = []
        for s in p["major_stars"]:
            b_txt = s["brightness"] if s["brightness"] else "平"
            m_txt = "[化" + s["mutagen"] + "]" if s["mutagen"] else ""
            majors.append(s["name"] + "(" + b_txt + ")" + m_txt)
        lines.append(f"• {p_name}：{'、'.join(majors) if majors else '空宮'}")
    return "\n".join(lines)


# 三層免費模型自動備援順位（主力忙線時自動無縫切換，免費額度直接翻倍）
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash"
]

def call_ollama_raw(sys_prompt: str, user_prompt: str, temp: float = 0.75) -> str:
    last_err = ""
    for model_name in FALLBACK_MODELS:
        try:
            res = GEMINI_CLIENT.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=sys_prompt, temperature=temp)
            )
            if res.text:
                return res.text.strip()
        except Exception as e:
            last_err = str(e)
            print(f"⚠️ 模型 {model_name} 忙碌中，自動切換下一順位備援模型... ({e})")
            continue
    return f"星象推演目前尖峰人潮較多，請稍等 10 秒再試一次喔！✨ ({last_err})"

def human_like_chat(user_id: str, user_text: str, extra_instruction: str = "") -> str:
    dynamic_system = CHAT_SYSTEM_PROMPT
    if user_id in user_ziwei_charts:
        dynamic_system += f"\n\n【目前對話對象的專屬紫微星盤背景】：\n{user_ziwei_charts[user_id]}"
    if extra_instruction:
        dynamic_system += f"\n\n【本次特別任務】：{extra_instruction}"

    history = user_chat_histories[user_id]
    history.append({"role": "user", "content": user_text})
    if len(history) > MAX_HISTORY:
        history = history[-MAX_HISTORY:]
        user_chat_histories[user_id] = history

    gemini_contents = []
    for msg in history:
        role = "user" if msg["role"] == "user" else "model"
        gemini_contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    reply = None
    last_err = ""
    for model_name in FALLBACK_MODELS:
        try:
            res = GEMINI_CLIENT.models.generate_content(
                model=model_name,
                contents=gemini_contents,
                config=types.GenerateContentConfig(system_instruction=dynamic_system, temperature=0.78)
            )
            if res.text:
                reply = res.text.strip()
                break
        except Exception as e:
            last_err = str(e)
            print(f"⚠️ 聊天模型 {model_name} 忙碌中，自動切換備援模型... ({e})")
            continue

    if not reply:
        reply = f"哎呀，現在來找我聊心事的人好多喔，等我喘口氣 10 秒鐘再跟我說一次好嗎？😊 ({last_err})"

    user_chat_histories[user_id].append({"role": "assistant", "content": reply})
    return reply
