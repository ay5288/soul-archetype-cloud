import os
import uuid
import asyncio
import concurrent.futures
import edge_tts
from mutagen.mp3 import MP3
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration, ApiClient, MessagingApi,
    ReplyMessageRequest, TextMessage, AudioMessage,
    ShowLoadingAnimationRequest, QuickReply, QuickReplyItem, MessageAction
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent
import ziwei_core as core

LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
PUBLIC_URL = os.environ.get("RENDER_EXTERNAL_URL", "")

configuration = Configuration(access_token=LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

def make_voice_bubble(text: str):
    if not PUBLIC_URL:
        return None
    try:
        clean = "".join(c for c in text if c.isalnum() or c in "，。！？、：；「」() \n")
        if not clean.strip():
            return None
        fname = f"voice_{uuid.uuid4().hex[:8]}.mp3"
        async def _gen():
            comm = edge_tts.Communicate(clean, "zh-TW-HsiaoChenNeural", rate="+3%")
            await comm.save(fname)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            ex.submit(asyncio.run, _gen()).result()
        dur_ms = int(MP3(fname).info.length * 1000)
        return AudioMessage(original_content_url=f"{PUBLIC_URL}/static/{fname}", duration=dur_ms)
    except Exception as e:
        print("語音生成略過:", e)
        return None

def build_pro_quick_reply():
    items = [
        QuickReplyItem(action=MessageAction(label="👗 命定色彩穿搭", text="幫我測算命定四季色彩與開運穿搭")),
        QuickReplyItem(action=MessageAction(label="🌿 養生飲食健身", text="請為我規劃命定五行養生飲食與健身處方")),
        QuickReplyItem(action=MessageAction(label="🐾 毛孩前世合盤", text="如何測毛孩靈魂與人寵合盤？")),
        QuickReplyItem(action=MessageAction(label="🔮 2027流年運勢", text="請幫我深度解析2027流年運勢")),
        QuickReplyItem(action=MessageAction(label="🎫 查詢額度", text="查詢額度")),
        QuickReplyItem(action=MessageAction(label="🔄 重新開始聊天", text="重新開始")),
        QuickReplyItem(action=MessageAction(label="🛍️ 命定開運飾品/VIP", text="請問蝦皮賣場有哪些開運飾品跟VIP方案？")),

    ]
    return QuickReply(items=items)

def split_into_bubbles(text: str) -> list:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if len(paragraphs) <= 1 or len(text) < 160:
        return [TextMessage(text=text)]
    mid = len(paragraphs) // 2
    return [TextMessage(text="\n\n".join(paragraphs[:mid])), TextMessage(text="\n\n".join(paragraphs[mid:]))]

@handler.add(MessageEvent, message=TextMessageContent)
def handle_msg(event):
    uid = event.source.user_id
    txt = event.message.text.strip()

    with ApiClient(configuration) as api_client:
        line_api = MessagingApi(api_client)
        try:
            line_api.show_loading_animation(ShowLoadingAnimationRequest(chatId=uid, loadingSeconds=10))
        except Exception:
            pass

        if txt in ["清除記憶", "重新開始"]:
            core.user_chat_histories[uid].clear()
            msgs = [TextMessage(text="好喔，我們重新開始聊吧！今天過得還好嗎？最近有沒有什麼想聊聊的心事呀😊")]
        elif any(kw in txt for kw in ["購買方案", "蝦皮", "賣場", "怎麼買", "價格"]):
         shop_msg = (
             "歡迎逛逛我們的【SOUL ARCHETYPE 官方蝦皮選品店】🛍️✨\n\n"
             "👑 數位 VIP 兌換序號（解鎖 2027 十二個月流月指南 / 雙人合盤）\n"
             "💎 四化能量純銀開運飾品（隨盒附贈專屬命盤調頻卡）\n\n"
             "👇 點擊下方連結直接前往下單（每日晚上 20:30 集中發卡與出貨）：\n"
             "https://shopee.tw"
         )
         msgs = [TextMessage(text=shop_msg)]
         v_msg = make_voice_bubble("歡迎來到我們的官方蝦皮選品店，裡面有專屬你的四化能量開運飾品，還有可以解鎖流月指南跟雙人合盤的 VIP 兌換碼，每天晚上八點半都會準時為你出貨喔！")
         if v_msg:
             msgs.append(v_msg)

        elif txt in ["查詢額度", "點數"]:
            msgs = [TextMessage(text=f"你目前還有【{core.get_line_credits(uid)} 次】深度專題解碼額度喔！隨時想聊深度運勢都可以問我✨")]
        elif "毛孩" in txt or "寵物" in txt:
            guide = "想解碼毛孩的靈魂原型跟你們的前世緣分嗎？🐾\n只要點選下方圖文選單打開網頁版，輸入毛孩生日就能一邊看星盤一邊聽語音解碼囉！✨"
            msgs = [TextMessage(text=guide)]
            v_msg = make_voice_bubble(guide)
            if v_msg: msgs.append(v_msg)
        elif txt.startswith("兌換"):
            msgs = [TextMessage(text=core.redeem_code(uid, txt.replace("兌換", "").strip()))]
        elif core.parse_birth_info(txt):
            d, t, g = core.parse_birth_info(txt)
            chart = core.generate_chart_summary(d, t, g)
            core.user_ziwei_charts[uid] = chart
            core.user_chat_histories[uid].clear()
            ans = core.human_like_chat(uid, f"這是我的出生資料（{d} {g}命），幫我看看我的靈魂原型！", "請展開完整三段式靈魂原型精華解碼（約250字），最後溫柔問他最近在意感情還是工作。")
            msgs = [TextMessage(text=f"🧬 幫你對頻好專屬星盤囉：\n{chart}"), TextMessage(text=ans)]
            v_msg = make_voice_bubble(ans)
            if v_msg: msgs.append(v_msg)
        elif any(kw in txt for kw in ["顏色", "色彩", "穿搭", "衣服", "造型", "穿什麼"]):
            if uid not in core.user_ziwei_charts:
                msgs = [TextMessage(text="想測算你的『命定四季色彩與開運穿搭』嗎？先傳你的「國曆生日＋時辰＋性別」（例如：1995-08-18 午時 女）給我，我結合你的星盤氣場幫你搭配喔！👗✨")]
            else:
                ans = core.call_ollama_raw(core.STYLE_SYSTEM_PROMPT, f"使用者詢問「{txt}」，請結合她的星盤給出時尚溫暖的色彩與穿搭建議（約220字）：\n{core.user_ziwei_charts[uid]}")
                msgs = split_into_bubbles(ans)
                v_msg = make_voice_bubble(ans)
                if v_msg: msgs.append(v_msg)
        elif any(kw in txt for kw in ["養生", "飲食", "健身", "運動", "減肥", "瘦身", "保健", "體質"]):
            if uid not in core.user_ziwei_charts:
                msgs = [TextMessage(text="想領取你的『命定五行養生飲食與健身處方』嗎？先傳你的「國曆生日＋時辰＋性別」（例如：1995-08-18 午時 女）給我，我結合你的星盤體質幫你客製菜單與運動喔！🌿✨")]
            else:
                ans = core.call_ollama_raw(core.WELLNESS_SYSTEM_PROMPT, f"使用者詢問「{txt}」，請結合她的星盤五行體質給出溫暖實用的飲食與運動處方（約240字）：\n{core.user_ziwei_charts[uid]}")
                msgs = split_into_bubbles(ans)
                v_msg = make_voice_bubble(ans)
                if v_msg: msgs.append(v_msg)
        elif any(kw in txt for kw in ["流年", "詳批", "2026", "2027", "轉職時機", "正緣何時", "深度解析"]):
            if uid not in core.user_ziwei_charts:
                msgs = [TextMessage(text="想看精準流年運勢的話，先傳你的「國曆生日＋時辰＋性別」（例如：1995-08-18 午時 女）給我，我幫你排出星盤再細看喔！✨")]
            elif core.get_line_credits(uid) <= 0:
                msgs = [TextMessage(text="哎呀，你的免費深度解碼次數剛好用完囉～想繼續深挖流年跟正緣細節，可以輸入「兌換 你的VIP序號」（測試碼：兌換 VIP2026TEST）解鎖喔！💕")]
            else:
                ans = core.human_like_chat(uid, txt, "請針對他問的流年或專題，結合命盤四化做深入且溫暖的現代分析（約300字）。")
                rem = core.deduct_line_credit(uid)
                msgs = split_into_bubbles(ans + f"\n\n（🎫 本次使用 1 次深度解碼，剩餘 {rem} 次）")
                v_msg = make_voice_bubble(ans)
                if v_msg: msgs.append(v_msg)
        else:
            ans = core.human_like_chat(uid, txt)
            msgs = split_into_bubbles(ans)
            v_msg = make_voice_bubble(ans)
            if v_msg: msgs.append(v_msg)

        if msgs:
            msgs[-1].quick_reply = build_pro_quick_reply()
        line_api.reply_message_with_http_info(ReplyMessageRequest(reply_token=event.reply_token, messages=msgs))
