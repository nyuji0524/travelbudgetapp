from sqlalchemy import Column, Integer, String, Date, DateTime
from datetime import datetime
from app.database import Base
from sqlalchemy import Boolean

class FlightPrice(Base):
    """
    航空券の価格履歴を保存するテーブル
    """
    __tablename__ = "flight_prices"

    id = Column(Integer, primary_key=True, index=True)
    scraped_at = Column(DateTime, default=datetime.now) # いつ取得したか
    
    origin = Column(String, index=True)      # 出発地 (HND)
    destination = Column(String, index=True) # 到着地 (PUS)
    date = Column(Date, index=True)          # フライト日 (2026-03-08)
    
    price = Column(Integer)                  # 価格 (43060)
    currency = Column(String, default="JPY") # 通貨

class WatchList(Base):
    """
    監視したいルートと日付を管理するテーブル
    """
    __tablename__ = "watch_lists"

    id = Column(Integer, primary_key=True, index=True)
    origin = Column(String)      # 出発地 (HND)
    destination = Column(String) # 到着地 (PUS)
    date = Column(Date)          # 日付 (2026-03-08)
    
    is_active = Column(Boolean, default=True) # 監視中かどうか
    memo = Column(String, nullable=True)      # メモ (例: 卒業旅行)