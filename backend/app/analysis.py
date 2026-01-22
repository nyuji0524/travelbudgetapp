# backend/app/analysis.py

import pandas as pd
from sqlalchemy.orm import Session
from app.models import FlightPrice
import os

def analyze_price_trend(destination: str, target_date: str, current_price: int, db: Session):
    """
    今回の価格(current_price)と、過去のデータを比較して分析結果を返す
    """
    
    # 1. データベースから、この旅程の過去データを全部取ってくる (Pandasの魔法！)
    # SQL: SELECT * FROM flight_prices WHERE destination='...' AND date='...'
    query = db.query(FlightPrice).filter(
        FlightPrice.destination == destination,
        FlightPrice.date == target_date
    )
    
    # Pandasのデータフレーム(表)に変換
    df = pd.read_sql(query.statement, db.bind)
    
    if df.empty:
        return {"diff": 0, "message": "🆕 初回のデータ取得です！"}

    # 日付で並び替え（古い順 -> 新しい順）
    df = df.sort_values("scraped_at")
    
    # 最新の保存データ（今回の1個前）を取得
    # 今回のデータはまだDBにcommitされていない前提、もしくはcommit済みなら最後から2番目を見る
    # ここではシンプルに「DBにある中で最新のもの」と比較します
    last_record = df.iloc[-1]
    last_price = int(last_record["price"])
    
    diff = current_price - last_price
    
    if diff < 0:
        msg = f"📉 値下がりしました！ ({last_price:,}円 -> {current_price:,}円)"
    elif diff > 0:
        msg = f"📈 値上がりしています... ({last_price:,}円 -> {current_price:,}円)"
    else:
        msg = f"➡️ 価格変動なし ({current_price:,}円)"

    return {
        "diff": diff,
        "last_price": last_price,
        "message": msg,
        "history_count": len(df) # これまで何回データを取ったか
    }


def send_line_notification(user_id: str, message: str):
    """
    LINE Messaging APIを使ってユーザーに通知を送る
    """
    from linebot import LineBotApi
    from linebot.models import TextSendMessage
    
    token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    
    if not token:
        print("⚠️ LINE_CHANNEL_ACCESS_TOKEN が設定されていません")
        return {"status": "error", "message": "トークンが設定されていません"}
    
    line_bot_api = LineBotApi(token)
    
    try:
        print(f"📱 LINE通知を送信中... User: {user_id}")
        line_bot_api.push_message(
            user_id,
            TextSendMessage(text=message)
        )
        print("✅ LINE通知送信成功")
        return {"status": "success", "message": "LINE通知を送信しました"}
    except Exception as e:
        print(f"❌ LINE通知送信失敗: {str(e)}")
        return {"status": "error", "message": str(e)}