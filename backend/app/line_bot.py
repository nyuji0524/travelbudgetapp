# backend/app/line_bot.py

from linebot import LineBotApi
from linebot.models import TextSendMessage
import os

# .env から鍵を取り出す
CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
USER_ID = os.getenv("LINE_USER_ID")

def send_line_notification(messages: list):
    """
    リスト形式のメッセージを受け取ってLINEに送る
    """
    if not CHANNEL_ACCESS_TOKEN or not USER_ID:
        print("⚠️ LINE設定が見つかりません。通知をスキップします。")
        return

    line_bot_api = LineBotApi(CHANNEL_ACCESS_TOKEN)
    
    try:
        # 改行でつなげて1つのメッセージにする
        text_content = "\n".join(messages)
        
        line_bot_api.push_message(
            USER_ID,
            TextSendMessage(text=text_content)
        )
        print("✅ LINE通知を送信しました！")
    except Exception as e:
        print(f"❌ LINE送信エラー: {e}")