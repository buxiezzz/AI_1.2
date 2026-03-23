from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.session import engine, Base, SessionLocal
from models.rate import Material, MachiningRate, OutsourceRate
from api.rates import router as rates_router
from api.pricing import router as pricing_router
from api.history import router as history_router
from api.settings import router as settings_router

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 🚀 数据库自动迁移热补丁 (为旧版 SQLite 增添 archived 字段)
def run_db_migrations():
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT archived FROM pricing_history LIMIT 1"))
    except Exception:
        try:
            print("⚠️  检测到旧版数据库，正在执行 archived 字段热补丁...")
            # SQLite 的 ALTER TABLE 必须单独 commit
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE pricing_history ADD COLUMN archived BOOLEAN DEFAULT 0"))
                conn.commit()
            print("✅ 补丁执行成功")
        except Exception as e:
            print(f"❌ 补丁执行失败: {e}")

    # 🚀 费率表 created_at 字段状态热补丁
    for table_name in ["lib_materials", "lib_machining", "lib_outsource"]:
        try:
            with engine.connect() as conn:
                conn.execute(text(f"SELECT created_at FROM {table_name} LIMIT 1"))
        except Exception:
            try:
                print(f"⚠️  正在为 {table_name} 增加 created_at 字段...")
                with engine.connect() as conn:
                    # 获取当前北京时间供存量数据填充（选做，不填默认为 NULL）
                    from datetime import datetime
                    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN created_at DATETIME DEFAULT '{now_str}'"))
                    conn.commit()
                print(f"✅ {table_name} 补丁执行成功")
            except Exception as e:
                print(f"❌ {table_name} 补丁执行失败: {e}")

run_db_migrations()

app = FastAPI(title="AI Part Pricing API")

# 跨域配置 (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由
app.include_router(pricing_router, prefix="/api/pricing", tags=["Pricing"])
app.include_router(rates_router, prefix="/api/rates", tags=["Rates"])
app.include_router(history_router, prefix="/api/history", tags=["History"])
app.include_router(settings_router, prefix="/api/settings", tags=["Settings"])

@app.get("/")
def read_root():
    return {"message": "Welcome to AI Part Pricing API"}

# 初始化默认数据
def init_default_data():
    db = SessionLocal()
    try:
        if db.query(Material).count() == 0:
            materials = [
                {"name": "45号钢",  "spec": "Q235-A",   "unit": "kg", "price": 6.0},
                {"name": "铝合金",  "spec": "6061-T6",  "unit": "kg", "price": 28.0},
                {"name": "不锈钢",  "spec": "304SS",    "unit": "kg", "price": 22.0},
                {"name": "黄铜",    "spec": "H59",      "unit": "kg", "price": 55.0},
            ]
            db.bulk_insert_mappings(Material, materials)
            
        if db.query(MachiningRate).count() == 0:
            machining = [
                {"name": "车床",     "unit": "小时", "price": 60.0},
                {"name": "铣床",     "unit": "小时", "price": 70.0},
                {"name": "数控加工", "unit": "小时", "price": 120.0},
                {"name": "线切割",   "unit": "小时", "price": 130.0},
            ]
            db.bulk_insert_mappings(MachiningRate, machining)
            
        if db.query(OutsourceRate).count() == 0:
            outsource = [
                {"name": "发黑",   "unit": "kg", "price": 3.0},
                {"name": "镀铬",   "unit": "kg", "price": 5.0},
                {"name": "热处理", "unit": "kg", "price": 12.0},
            ]
            db.bulk_insert_mappings(OutsourceRate, outsource)
            
        db.commit()
    except Exception as e:
        print(f"Error initializing default data: {e}")
        db.rollback()
    finally:
        db.close()

init_default_data()
