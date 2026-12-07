import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from linebot.v3.exceptions import InvalidSignatureError
import ziwei_core as core
from line_bot import handler

app = FastAPI()
app.mount("/static", StaticFiles(directory="."), name="static")

ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "ERIC8888")

class ZiweiWebReq(BaseModel):
    solar_date: str; time_index: int; gender: str; question: str = ""

class StyleWebReq(BaseModel):
    solar_date: str; time_index: int; gender: str
    skin_tone: str = "自然偏白"; occasion: str = "日常通勤與約會"

class WellnessWebReq(BaseModel):
    solar_date: str; time_index: int; gender: str
    health_goal: str = "體態雕塑與提升代謝"; activity_level: str = "久坐上班族（每週運動 1-2 次）"

class PetWebReq(BaseModel):
    pet_name: str; pet_date: str; pet_time: int = 6; pet_gender: str = "男"
    include_owner: bool = False; owner_date: str = ""; owner_time: int = 6; owner_gender: str = "女"

class SynastryReq(BaseModel):
    vip_code: str; p1_name: str; p1_date: str; p1_time: int; p1_gender: str
    p2_name: str; p2_date: str; p2_time: int; p2_gender: str; relation_type: str

@app.api_route("/", methods=["GET", "HEAD"])
@app.api_route("/ziwei", methods=["GET", "HEAD"])
async def page_ziwei():
    return FileResponse("ziwei.html")


@app.get("/synastry")
async def page_synastry():
    return FileResponse("synastry.html")

@app.post("/api/ziwei_chart")
async def api_chart(req: ZiweiWebReq):
    return core.get_full_astrolabe_json(req.solar_date, req.time_index, req.gender)

@app.post("/api/ziwei_read")
async def api_read(req: ZiweiWebReq):
    chart = core.generate_chart_summary(req.solar_date, req.time_index, req.gender)
    ans = core.call_ollama_raw(core.CHAT_SYSTEM_PROMPT, f"請展開完整三段式靈魂原型解析「{req.question}」：\n{chart}")
    return {"reading": ans}

@app.post("/api/ziwei_style")
async def api_style(req: StyleWebReq):
    chart = core.generate_chart_summary(req.solar_date, req.time_index, req.gender)
    prompt = f"請為這位女性進行『個人四季色彩與命定穿搭造型診斷』：\n• 膚色調性：{req.skin_tone}\n• 穿搭場合：{req.occasion}\n\n【專屬紫微星盤】\n{chart}"
    ans = core.call_ollama_raw(core.STYLE_SYSTEM_PROMPT, prompt, temp=0.75)
    return {"reading": ans}

@app.post("/api/ziwei_wellness")
async def api_wellness(req: WellnessWebReq):
    chart = core.generate_chart_summary(req.solar_date, req.time_index, req.gender)
    prompt = f"請為這位使用者規劃『命定五行養生飲食與健身保健處方』：\n• 健康目標：{req.health_goal}\n• 日常活動量：{req.activity_level}\n\n【專屬紫微星盤】\n{chart}"
    ans = core.call_ollama_raw(core.WELLNESS_SYSTEM_PROMPT, prompt, temp=0.72)
    return {"reading": ans}

@app.post("/api/ziwei_pet")
async def api_pet(req: PetWebReq):
    p_chart = core.generate_chart_summary(req.pet_date, req.pet_time, req.pet_gender)
    if req.include_owner and req.owner_date:
        o_chart = core.generate_chart_summary(req.owner_date, req.owner_time, req.owner_gender)
        prompt = f"請為飼主與毛孩【{req.pet_name}】做人寵前世今生靈魂合盤：\n【飼主】\n{o_chart}\n【毛孩】\n{p_chart}"
    else:
        prompt = f"請為毛孩【{req.pet_name}】解碼靈魂原型：\n{p_chart}"
    return {"reading": core.call_ollama_raw(core.PET_SYSTEM_PROMPT, prompt)}

@app.post("/api/ziwei_synastry")
async def api_synastry(req: SynastryReq):
    rem = core.verify_and_use_web_code(req.vip_code)
    if rem < 0:
        raise HTTPException(status_code=403, detail="無效或點數已用完的 VIP 兌換碼！")
    c1 = core.generate_chart_summary(req.p1_date, req.p1_time, req.p1_gender)
    c2 = core.generate_chart_summary(req.p2_date, req.p2_time, req.p2_gender)
    reading = core.call_ollama_raw(core.CHAT_SYSTEM_PROMPT, f"進行【{req.relation_type}】雙人合盤深度解析：\n【{req.p1_name}】\n{c1}\n【{req.p2_name}】\n{c2}")
    return {"p1_chart": c1, "p2_chart": c2, "reading": reading, "remaining_credits": rem}

@app.get("/admin/gen_code")
async def admin_gen(secret: str, credits: int = 2, note: str = ""):
    if secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="密碼錯誤")
    new_code = core.create_new_vip_code(credits, note)
    return {"vip_code": new_code, "credits": credits, "copy_msg": f"感謝支持！您的專屬 VIP 兌換碼：【{new_code}】（共 {credits} 次）"}

@app.post("/callback")
async def callback(request: Request):
    sig = request.headers.get("X-Line-Signature", "")
    body = await request.body()
    try:
        handler.handle(body.decode("utf-8"), sig)
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    return "OK"

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
