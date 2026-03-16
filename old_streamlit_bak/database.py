"""
database.py — SQLite 数据库中间层
- 费率库（材料、工时、外加工）的 CRUD
- 核价历史的自动写入与查询
"""
import sqlite3
import json
import os
from contextlib import contextmanager
from datetime import datetime

# 数据库文件路径（与 app.py 同级目录的 data/ 下）
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_BASE_DIR, "data", "pricing.db")


@contextmanager
def _conn():
    """SQLite 连接上下文管理器，自动提交/回滚"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row          # 返回字典风格的行
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# ─────────────────────────────────────────────
# 建表（首次调用时执行）
# ─────────────────────────────────────────────
def init_db():
    """创建所有表（幂等，已存在则跳过）"""
    with _conn() as con:
        cur = con.cursor()
        # 材料库
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lib_materials (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL,
                spec  TEXT,
                unit  TEXT,
                price REAL DEFAULT 0
            )
        """)
        # 工时库
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lib_machining (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL,
                unit  TEXT,
                price REAL DEFAULT 0
            )
        """)
        # 外加工库
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lib_outsource (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL,
                unit  TEXT,
                price REAL DEFAULT 0
            )
        """)
        # 核价历史
        cur.execute("""
            CREATE TABLE IF NOT EXISTS pricing_history (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at        TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S','now','localtime')),
                file_name         TEXT,
                part_name         TEXT,
                material          TEXT,
                surface_treatment TEXT,
                process           TEXT,
                quantity          REAL,
                unit_price        REAL,
                total_price       REAL,
                weight            TEXT,
                machining_hours   TEXT,
                notes             TEXT,
                raw_json          TEXT    -- 存储完整结果 JSON，方便以后扩展
            )
        """)


# ─────────────────────────────────────────────
# 费率库通用操作
# ─────────────────────────────────────────────
def _table_for(lib_key: str) -> str:
    mapping = {
        "lib_materials": "lib_materials",
        "lib_machining":  "lib_machining",
        "lib_outsource":  "lib_outsource",
    }
    return mapping[lib_key]

def _columns_for(lib_key: str) -> list:
    """返回该库的字段列表（不含 id）"""
    if lib_key == "lib_materials":
        return ["name", "spec", "unit", "price"]
    elif lib_key == "lib_machining":
        return ["name", "unit", "price"]
    elif lib_key == "lib_outsource":
        return ["name", "unit", "price"]
    return []


def load_library(lib_key: str) -> list:
    """从数据库读取指定库的所有记录（返回 dict 列表）"""
    table = _table_for(lib_key)
    cols  = _columns_for(lib_key)
    with _conn() as con:
        rows = con.execute(f"SELECT id, {', '.join(cols)} FROM {table} ORDER BY id").fetchall()
        return [dict(r) for r in rows]


def insert_item(lib_key: str, item: dict) -> int:
    """向指定库插入一条记录，返回新行 id"""
    table = _table_for(lib_key)
    cols  = _columns_for(lib_key)
    vals  = [item.get(c) for c in cols]
    ph    = ", ".join(["?"] * len(cols))
    with _conn() as con:
        cur = con.execute(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({ph})", vals
        )
        return cur.lastrowid


def update_item(lib_key: str, row_id: int, item: dict):
    """按 id 更新指定库的一条记录"""
    table = _table_for(lib_key)
    cols  = _columns_for(lib_key)
    vals  = [item.get(c) for c in cols] + [row_id]
    sets  = ", ".join([f"{c}=?" for c in cols])
    with _conn() as con:
        con.execute(f"UPDATE {table} SET {sets} WHERE id=?", vals)


def delete_item(lib_key: str, row_id: int):
    """按 id 删除指定库的一条记录"""
    table = _table_for(lib_key)
    with _conn() as con:
        con.execute(f"DELETE FROM {table} WHERE id=?", [row_id])


def item_exists(lib_key: str, item: dict) -> bool:
    """检查指定库中是否已存在相同 name（材料库还会比对 spec）的记录"""
    table = _table_for(lib_key)
    name = str(item.get("name") or "").strip()
    if not name:
        return False
    with _conn() as con:
        if lib_key == "lib_materials":
            spec = str(item.get("spec") or "").strip()
            row = con.execute(
                f"SELECT 1 FROM {table} WHERE name=? AND spec=? LIMIT 1", [name, spec]
            ).fetchone()
        else:
            row = con.execute(
                f"SELECT 1 FROM {table} WHERE name=? LIMIT 1", [name]
            ).fetchone()
        return row is not None


def replace_library(lib_key: str, items: list):
    """用 items 列表完整替换指定库（先清空后批量插入）"""
    table = _table_for(lib_key)
    cols  = _columns_for(lib_key)
    ph    = ", ".join(["?"] * len(cols))
    with _conn() as con:
        con.execute(f"DELETE FROM {table}")
        for item in items:
            vals = [item.get(c) for c in cols]
            con.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({ph})", vals)


# ─────────────────────────────────────────────
# 核价历史
# ─────────────────────────────────────────────
def save_pricing_record(result: dict):
    """将一条核价结果静默写入 pricing_history"""
    try:
        qty = result.get("quantity") or 1
        unit_price  = result.get("unit_price") or 0
        total_price = result.get("total_price") or (unit_price * qty)
        # machining_hours 可能是 dict，序列化为字符串
        mach_hours = result.get("machining_hours") or result.get("_detail", {}).get("hours")
        if isinstance(mach_hours, dict):
            mach_hours = json.dumps(mach_hours, ensure_ascii=False)

        with _conn() as con:
            con.execute("""
                INSERT INTO pricing_history
                    (file_name, part_name, material, surface_treatment, process,
                     quantity, unit_price, total_price, weight, machining_hours, notes, raw_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, [
                result.get("file_name"),
                result.get("part_name"),
                result.get("material"),
                result.get("surface_treatment"),
                str(result.get("process") or ""),
                qty,
                unit_price,
                total_price,
                str(result.get("weight") or result.get("_detail", {}).get("weight") or ""),
                str(mach_hours or ""),
                result.get("notes"),
                json.dumps(result, ensure_ascii=False, default=str)
            ])
    except Exception as e:
        print(f"[DB] 记录核价历史失败: {e}")


def load_pricing_history(limit: int = 200) -> list:
    """读取最近 limit 条核价历史，最新在前"""
    with _conn() as con:
        rows = con.execute("""
            SELECT id, created_at, file_name, part_name, material,
                   surface_treatment, process, quantity, unit_price, total_price, notes
            FROM pricing_history
            ORDER BY id DESC LIMIT ?
        """, [limit]).fetchall()
        return [dict(r) for r in rows]


def clear_pricing_history():
    """清空核价历史（慎用）"""
    with _conn() as con:
        con.execute("DELETE FROM pricing_history")
