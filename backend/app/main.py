# backend/app/main.py

from fastapi import FastAPI, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import List
import asyncio 
import os
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi.middleware.cors import CORSMiddleware

from app.analysis import analyze_price_trend, send_line_notification
from app.scraper import scrape_google_flights
from app.database import engine, get_db, Base, SessionLocal
from app.models import FlightPrice, WatchList

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 開発環境では全てのオリジンを許可
    allow_credentials=False,  # クレデンシャルなしで CORS ワイルドカード対応
    allow_methods=["*"],
    allow_headers=["*"],
)

WATCH_LIST = [
    {"origin": "HND", "destination": "PUS", "date": "2026-03-08"},
    {"origin": "HND", "destination": "PUS", "date": "2026-03-17"},
    {"origin": "HND", "destination": "PUS", "date": "2026-03-25"},
]

class FlightRequest(BaseModel):
    origin: str
    destination: str
    date: str 

# ★監視リスト登録用のデータ型
class WatchListCreate(BaseModel):
    origin: str
    destination: str
    date: str
    memo: str = None

@app.get("/")
def read_root():
    return {"message": "Flight Price Scraper API ✈️"}

# --- 単発検索用 ---
@app.post("/check-price")
async def check_price(
    request: FlightRequest, # 👈 引数名は request
    db: Session = Depends(get_db)
):
    # ★修正1: req ではなく request を使う
    print(f"🔍 Checking price for {request.destination} on {request.date}...")
    
    result = await scrape_google_flights(
        origin=request.origin,
        destination=request.destination,
        date=request.date
    )
    
    saved_data = None
    if "price" in result and isinstance(result["price"], int):
        flight_record = FlightPrice(
            origin=request.origin,
            destination=request.destination,
            date=date.fromisoformat(request.date),
            price=result["price"]
        )
        db.add(flight_record)
        db.commit()
        db.refresh(flight_record)
        
        saved_data = {
            "id": flight_record.id,
            "price": flight_record.price,
            "scraped_at": flight_record.scraped_at
        }

    return {
        "status": "completed",
        "scraped_data": result,
        "db_record": saved_data
    }

# --- まとめて検索用 (今回追加したやつ) ---
@app.post("/check-prices-bulk")
async def check_prices_bulk(
    requests: List[FlightRequest], 
    db: Session = Depends(get_db)
):
    print(f"📦 Received {len(requests)} requests for processing...")
    results = []

    line_messages = ["✈️ 本日のフライト価格分析"] # LINE通知用の原稿

    for req in requests:
        # 1. スクレイピング
        scrape_result = await scrape_google_flights(req.origin, req.destination, req.date)
        
        # 2. 保存 & 分析
        analysis_result = {}
        saved_record = None  # ★初期化
        if "price" in scrape_result and isinstance(scrape_result["price"], int):
            current_price = scrape_result["price"]
            
            # ★分析機能: 保存する「前」に、DBにある過去データと比較！
            analysis_result = analyze_price_trend(
                req.destination, 
                req.date, 
                current_price, 
                db
            )
            
            # DB保存
            flight_record = FlightPrice(
                origin=req.origin,
                destination=req.destination,
                date=date.fromisoformat(req.date),
                price=current_price
            )
            db.add(flight_record)
            db.commit()
            
            # LINE用のメッセージ作成
            line_msg = (
                f"\n【{req.date} {req.destination}行】\n"
                f"¥{current_price:,} ({analysis_result['message']})"
            )
            line_messages.append(line_msg)
            
            saved_record = {
                "id": flight_record.id,
                "price": flight_record.price,
                "date": str(flight_record.date)
            }
        
        results.append({
            "request": req.dict(),
            "result": scrape_result,
            "db_record": saved_record
        })
        
        # 連続アクセス対策
        await asyncio.sleep(2) 

    # 全リクエスト処理後に、LINE通知を送る
    if len(line_messages) > 1:  # タイトル以外に中身があれば
        final_message = "\n".join(line_messages)
        # LINE通知（user_id は環境変数から取得）
        user_id = os.getenv("LINE_USER_ID", "default_user")
        send_line_notification(user_id, final_message)

    return {"status": "batch_completed", "details": results}


# ==========================================
# 👇 ここから新機能：監視リスト管理API
# ==========================================

@app.post("/watch-list")
def add_watch_list(item: WatchListCreate, db: Session = Depends(get_db)):
    """
    Web画面から監視したいフライトを登録する
    """
    new_item = WatchList(
        origin=item.origin,
        destination=item.destination,
        date=date.fromisoformat(item.date),
        memo=item.memo
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return {"status": "added", "data": new_item}

@app.get("/watch-list")
def get_watch_list(db: Session = Depends(get_db)):
    """
    登録されている監視リストを全件取得
    """
    return db.query(WatchList).filter(WatchList.is_active == True).all()

@app.delete("/watch-list/{item_id}")
def delete_watch_list(item_id: int, db: Session = Depends(get_db)):
    """
    監視リストから削除（実際は無効化）
    """
    item = db.query(WatchList).filter(WatchList.id == item_id).first()
    if item:
        item.is_active = False  # 物理削除せずフラグで管理するのが安全
        db.commit()
        return {"status": "deleted"}
    return {"status": "not_found"}


# ========== 定期実行機能 ==========

def scheduled_job():
    """毎日朝9時に実行される定期タスク"""
    print(f"⏰ 自動実行開始: {datetime.now()}")
    
    # DBセッションを新しく作る
    db = SessionLocal()
    try:
        # ★修正ポイント: コード直書きではなく、DBからリストを取得！
        # SELECT * FROM watch_lists WHERE is_active = True
        watch_items = db.query(WatchList).filter(WatchList.is_active == True).all()
        
        if not watch_items:
            print("📭 監視リストが空です。スキップします。")
            return

        print(f"📦 DBから {len(watch_items)} 件の監視対象をロードしました")

        # 非同期関数を同期的に呼び出すためのイベントループ
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        line_messages = ["✈️ 定期便: 価格チェック"]
        
        for item in watch_items:
            # item.date は date型なので文字列に変換が必要
            target_date_str = str(item.date)
            
            # スクレイピング (非同期実行)
            result = loop.run_until_complete(
                scrape_google_flights(item.origin, item.destination, target_date_str)
            )
            
            if "price" in result and isinstance(result["price"], int):
                current_price = result["price"]
                
                # 分析
                analysis = analyze_price_trend(item.destination, target_date_str, current_price, db)
                
                # 価格履歴保存
                record = FlightPrice(
                    origin=item.origin, 
                    destination=item.destination, 
                    date=item.date,  # ここはdate型でOK
                    price=current_price
                )
                db.add(record)
                db.commit()
                
                # メモがあれば表示
                memo_text = f"({item.memo})" if item.memo else ""
                
                line_msg = (
                    f"\n【{target_date_str} {item.destination}行】{memo_text}\n"
                    f"¥{current_price:,} ({analysis['message']})"
                )
                line_messages.append(line_msg)
            
            # 休憩
            loop.run_until_complete(asyncio.sleep(2))
            
        # LINE送信
        if len(line_messages) > 1:
            final_message = "\n".join(line_messages)
            user_id = os.getenv("LINE_USER_ID", "default_user")
            send_line_notification(user_id, final_message)
            
    except Exception as e:
        print(f"❌ 自動実行エラー: {e}")
    finally:
        db.close()  # 必ず閉じる


# アプリ起動時にスケジューラーを開始
@app.on_event("startup")
def start_scheduler():
    """FastAPI起動時にバックグラウンドスケジューラーを開始"""
    scheduler = BackgroundScheduler()
    
    # 毎日朝9時に実行（本番モード）
    scheduler.add_job(scheduled_job, 'cron', hour=9, minute=0)
    
    scheduler.start()
    print("🚀 スケジューラーが起動しました。毎日朝9時に実行します。")