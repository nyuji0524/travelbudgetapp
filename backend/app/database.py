from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# docker-compose.yml で設定したDBのURLを取得
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/flight_db")

# エンジン作成（ここが接続の核心）
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# セッション作成（DBとの会話を管理するもの）
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# モデルの親クラス
Base = declarative_base()

# DBセッションを取得する便利な関数（あとで使います）
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
