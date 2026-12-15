"""
数据层：SQLite 数据库的建表、初始化、增删改查。

这个文件不依赖 streamlit，可以单独运行 / 单独测试。
"""

import os
import sqlite3

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "fitness.db")

# 预设食物：每 100g 的营养成分 (名称, 热量, 碳水, 蛋白质, 脂肪)
PRESET_FOODS = [
    ("鸡蛋", 144.0, 2.8, 13.3, 8.8),
    ("鸡胸肉", 133.0, 2.5, 19.4, 5.0),
    ("瘦牛肉", 106.0, 2.0, 20.2, 2.3),
    ("三文鱼", 139.0, 0.0, 17.2, 7.8),
    ("虾仁", 93.0, 2.4, 16.4, 0.8),
    ("巴沙鱼", 89.0, 0.0, 15.0, 3.0),
    ("鲈鱼", 105.0, 0.0, 18.6, 3.4),
    ("鸡腿肉（去皮）", 146.0, 0.0, 20.0, 7.2),
    ("瘦猪肉", 143.0, 1.5, 20.3, 6.2),
    ("豆腐", 82.0, 4.2, 8.1, 3.7),
    ("嫩豆腐", 57.0, 3.4, 6.2, 2.5),
    ("老豆腐", 98.0, 4.8, 9.2, 4.8),
    ("豆浆", 31.0, 1.8, 3.0, 1.6),
    ("无糖酸奶", 72.0, 4.0, 3.5, 4.0),
    ("牛奶", 54.0, 3.4, 3.0, 3.2),
    ("糙米", 348.0, 75.0, 7.7, 2.7),
    ("燕麦", 367.0, 61.0, 15.0, 6.7),
    ("玉米", 112.0, 22.8, 4.0, 1.2),
    ("红薯", 106.0, 24.7, 1.1, 0.2),
    ("紫薯", 82.0, 18.0, 1.3, 0.2),
    ("山药", 57.0, 12.4, 1.9, 0.2),
    ("南瓜", 23.0, 5.3, 0.7, 0.1),
    ("大米", 346.0, 77.9, 7.4, 0.8),
    ("荞麦面", 337.0, 70.2, 11.3, 2.3),
    ("西兰花", 36.0, 4.3, 4.1, 0.6),
    ("菠菜", 28.0, 4.5, 2.6, 0.3),
    ("生菜", 15.0, 2.0, 1.3, 0.3),
    ("黄瓜", 16.0, 2.9, 0.8, 0.2),
    ("番茄", 20.0, 4.0, 0.9, 0.2),
    ("胡萝卜", 39.0, 8.8, 1.0, 0.2),
    ("菌菇", 26.0, 4.6, 2.7, 0.2),
    ("苹果", 54.0, 13.5, 0.2, 0.2),
    ("香蕉", 93.0, 22.0, 1.4, 0.2),
    ("蓝莓", 57.0, 14.5, 0.7, 0.3),
    ("橙子", 48.0, 11.1, 0.8, 0.2),
]

SAMPLE_RECIPES = [
    ("鸡胸肉沙拉", "200g", 260.0, 12.0, 35.0, 7.0),
    ("燕麦牛奶碗", "250g", 320.0, 48.0, 14.0, 6.0),
]

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS Food (
    FoodId       INTEGER PRIMARY KEY AUTOINCREMENT,
    FoodName     TEXT    NOT NULL,
    Portion      TEXT    NOT NULL DEFAULT '100g',
    Calorie      REAL    NOT NULL,
    Carbohydrate REAL    NOT NULL DEFAULT 0,
    Protein      REAL    NOT NULL DEFAULT 0,
    Fat          REAL    NOT NULL DEFAULT 0,
    IsPreset     INTEGER NOT NULL DEFAULT 0,
    CreatedAt    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def get_conn():
    """每次操作开一个新连接，避免 Streamlit 多线程下的 sqlite 线程限制。"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """首次运行时建表并写入预设数据。可重复调用。"""
    conn = get_conn()
    try:
        conn.execute(CREATE_SQL)
        conn.execute("CREATE INDEX IF NOT EXISTS IX_Food_FoodName ON Food(FoodName);")

        preset_count = conn.execute(
            "SELECT COUNT(*) FROM Food WHERE IsPreset = 1").fetchone()[0]
        if preset_count == 0:
            conn.executemany(
                "INSERT INTO Food (FoodName, Portion, Calorie, Carbohydrate,"
                " Protein, Fat, IsPreset) VALUES (?, '100g', ?, ?, ?, ?, 1)",
                PRESET_FOODS,
            )

        recipe_count = conn.execute(
            "SELECT COUNT(*) FROM Food WHERE IsPreset = 0").fetchone()[0]
        if recipe_count == 0:
            conn.executemany(
                "INSERT INTO Food (FoodName, Portion, Calorie, Carbohydrate,"
                " Protein, Fat, IsPreset) VALUES (?, ?, ?, ?, ?, ?, 0)",
                SAMPLE_RECIPES,
            )

        conn.commit()
    finally:
        conn.close()


def _rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


def list_food_names():
    """
    下拉框用：预设 + 自己加的，按名字去重。
    返回 [(显示名, 真实名称), ...]，纯自建的显示名带「（我的）」。
    """
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT FoodName, MAX(IsPreset) AS HasPreset, MIN(FoodId) AS MinId FROM Food "
            "GROUP BY FoodName ORDER BY MAX(IsPreset) DESC, MIN(FoodId)"
        ).fetchall()
    finally:
        conn.close()

    items = []
    for r in rows:
        name = r["FoodName"]
        items.append((name if r["HasPreset"] == 1 else name + "（我的）", name))
    return items


def query_by_name(food_name):
    """热量查询：同名的一起返回（预设 + 自建都在里面）。"""
    conn = get_conn()
    try:
        return _rows(conn.execute(
            "SELECT FoodId, FoodName, Portion, Calorie, Carbohydrate,"
            " Protein, Fat, IsPreset FROM Food WHERE FoodName = ? "
            "ORDER BY IsPreset DESC, FoodId",
            (food_name,),
        ))
    finally:
        conn.close()


def list_recipes():
    """我的食谱：只看 IsPreset = 0。"""
    conn = get_conn()
    try:
        return _rows(conn.execute(
            "SELECT FoodId, FoodName, Portion, Calorie, Carbohydrate,"
            " Protein, Fat, CreatedAt FROM Food WHERE IsPreset = 0 "
            "ORDER BY FoodId DESC"
        ))
    finally:
        conn.close()


def get_food(food_id):
    conn = get_conn()
    try:
        rows = _rows(conn.execute(
            "SELECT FoodId, FoodName, Portion, Calorie, Carbohydrate,"
            " Protein, Fat FROM Food WHERE FoodId = ? AND IsPreset = 0",
            (food_id,),
        ))
        return rows[0] if rows else None
    finally:
        conn.close()


def insert_food(name, portion, calorie, carb, protein, fat):
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO Food (FoodName, Portion, Calorie, Carbohydrate,"
            " Protein, Fat, IsPreset) VALUES (?, ?, ?, ?, ?, ?, 0)",
            (name, portion or "100g", calorie, carb, protein, fat),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_food(food_id, name, portion, calorie, carb, protein, fat):
    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE Food SET FoodName = ?, Portion = ?, Calorie = ?,"
            " Carbohydrate = ?, Protein = ?, Fat = ? "
            "WHERE FoodId = ? AND IsPreset = 0",
            (name, portion or "100g", calorie, carb, protein, fat, food_id),
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def delete_food(food_id):
    """只删自己的，预设记录动不了。"""
    conn = get_conn()
    try:
        cur = conn.execute(
            "DELETE FROM Food WHERE FoodId = ? AND IsPreset = 0", (food_id,))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def stats():
    conn = get_conn()
    try:
        preset = conn.execute(
            "SELECT COUNT(*) FROM Food WHERE IsPreset = 1").fetchone()[0]
        mine = conn.execute(
            "SELECT COUNT(*) FROM Food WHERE IsPreset = 0").fetchone()[0]
        return preset, mine
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    preset, mine = stats()
    print("数据库:", DB_PATH)
    print("预设食物:", preset, " 我的食谱:", mine)
    print("下拉框前 3 项:", list_food_names()[:3])
    print("查询「鸡蛋」:", query_by_name("鸡蛋"))
