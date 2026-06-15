"""
数据存储模块 — SQLite 数据库，管理剪贴板记录
"""
import os
import sqlite3
from datetime import datetime, timedelta


class Storage:
    """剪贴板数据持久化管理"""

    def __init__(self, db_path):
        self._db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS clipboard_items (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    type        TEXT    NOT NULL,
                    content     TEXT,
                    image_path  TEXT,
                    hash        TEXT    NOT NULL,
                    pinned      INTEGER DEFAULT 0,
                    created_at  TEXT    NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at
                ON clipboard_items(created_at DESC)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_pinned
                ON clipboard_items(pinned)
            """)
            conn.commit()

    # ---- 增 ----

    def add_item(self, info):
        """添加一条记录，返回 id。如果哈希已存在则跳过并返回 None"""
        with sqlite3.connect(self._db_path) as conn:
            # 去重检查（同一哈希不重复存）
            existing = conn.execute(
                "SELECT id FROM clipboard_items WHERE hash = ?",
                (info["hash"],)
            ).fetchone()
            if existing:
                return None

            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor = conn.execute(
                """INSERT INTO clipboard_items (type, content, image_path, hash, pinned, created_at)
                   VALUES (?, ?, ?, ?, 0, ?)""",
                (
                    info["type"],
                    info.get("content", ""),
                    info.get("image_path", ""),
                    info["hash"],
                    created_at,
                )
            )
            conn.commit()
            return cursor.lastrowid

    # ---- 查 ----

    def get_items(self, search="", limit=500):
        """获取记录列表（时间降序，置顶优先）"""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            if search:
                rows = conn.execute(
                    """SELECT * FROM clipboard_items
                       WHERE type = 'text' AND content LIKE ?
                       ORDER BY pinned DESC, created_at DESC
                       LIMIT ?""",
                    (f"%{search}%", limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT * FROM clipboard_items
                       ORDER BY pinned DESC, created_at DESC
                       LIMIT ?""",
                    (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    def get_item_by_id(self, item_id):
        """根据 ID 获取单条记录"""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM clipboard_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_image_path(self, item_id):
        """获取图片文件路径"""
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                "SELECT image_path FROM clipboard_items WHERE id = ?", (item_id,)
            ).fetchone()
            return row[0] if row else None

    # ---- 改 ----

    def pin_item(self, item_id, pinned=True):
        """置顶/取消置顶"""
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                "UPDATE clipboard_items SET pinned = ? WHERE id = ?",
                (1 if pinned else 0, item_id)
            )
            conn.commit()

    # ---- 删 ----

    def delete_item(self, item_id):
        """删除单条记录（同时删除关联的图片文件）"""
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                "SELECT image_path FROM clipboard_items WHERE id = ?", (item_id,)
            ).fetchone()
            if row and row[0] and os.path.isfile(row[0]):
                try:
                    os.remove(row[0])
                except OSError:
                    pass
            conn.execute("DELETE FROM clipboard_items WHERE id = ?", (item_id,))
            conn.commit()

    # ---- 清理 ----

    def cleanup_expired(self, retention_days):
        """删除超过存储期限的非置顶记录。返回删除数量"""
        cutoff = (datetime.now() - timedelta(days=retention_days)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        with sqlite3.connect(self._db_path) as conn:
            # 先找出要删除的图片路径
            rows = conn.execute(
                """SELECT image_path FROM clipboard_items
                   WHERE pinned = 0 AND created_at < ?""",
                (cutoff,)
            ).fetchall()
            for (img_path,) in rows:
                if img_path and os.path.isfile(img_path):
                    try:
                        os.remove(img_path)
                    except OSError:
                        pass

            cursor = conn.execute(
                """DELETE FROM clipboard_items
                   WHERE pinned = 0 AND created_at < ?""",
                (cutoff,)
            )
            conn.commit()
            return cursor.rowcount

    def get_item_count(self):
        """获取记录总数"""
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM clipboard_items").fetchone()
            return row[0] if row else 0
