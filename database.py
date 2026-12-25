"""SQLite storage, backup and restore. All queries are parameterized.

CLI:  python database.py backup | list | restore <file>   (stop the bot before restore)
"""
import json
import logging
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

import config

log = logging.getLogger("liveprobot.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, lang TEXT, tz TEXT NOT NULL DEFAULT 'Asia/Dhaka',
  total_uses INTEGER NOT NULL DEFAULT 0, ad_opens INTEGER NOT NULL DEFAULT 0, last_ad REAL NOT NULL DEFAULT 0,
  state TEXT, created REAL NOT NULL, seen REAL NOT NULL);
CREATE TABLE IF NOT EXISTS favorites(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, tool INTEGER NOT NULL, added REAL NOT NULL,
  PRIMARY KEY(user_id, tool));
CREATE TABLE IF NOT EXISTS history(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  tool INTEGER NOT NULL, at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS history_user ON history(user_id, id);
CREATE TABLE IF NOT EXISTS items(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  tool INTEGER NOT NULL, title TEXT NOT NULL, meta TEXT NOT NULL, created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS items_user ON items(user_id, tool);
CREATE TABLE IF NOT EXISTS timers(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  due REAL NOT NULL, message TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ad_sessions(
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  target TEXT NOT NULL, created REAL NOT NULL, shown REAL, done INTEGER NOT NULL DEFAULT 0, creative TEXT);
CREATE TABLE IF NOT EXISTS ad_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL, kind TEXT NOT NULL, at REAL NOT NULL,
  UNIQUE(token, kind));
"""


class Database:
    def __init__(self, path: Path = config.DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._recover()
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.executescript(SCHEMA)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def _recover(self):
        """If the database is missing or corrupt, restore the newest good backup."""
        if self.path.exists():
            if is_healthy(self.path):
                return
            bad = self.path.with_name(f"{self.path.name}.corrupt-{int(time.time())}")
            os.replace(self.path, bad)
            for suffix in ("-wal", "-shm"):
                Path(str(self.path) + suffix).unlink(missing_ok=True)
            log.error("Corrupt database moved to %s", bad.name)
        for backup in list_backups():
            if is_healthy(backup):
                shutil.copy2(backup, self.path)
                log.warning("Database restored from %s", backup.name)
                return

    def q(self, sql: str, args=()):
        with self.db:
            return self.db.execute(sql, args)

    def one(self, sql, args=()):
        return self.db.execute(sql, args).fetchone()

    def all(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()

    def close(self):
        self.db.close()

    # ----- users -----
    def touch_user(self, uid: int, username: str, first_name: str):
        now = time.time()
        self.q("INSERT INTO users(id, username, first_name, created, seen) VALUES(?,?,?,?,?) "
               "ON CONFLICT(id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name, seen=excluded.seen",
               (uid, username or "", first_name or "", now, now))
        return self.user(uid)

    def user(self, uid):
        return self.one("SELECT * FROM users WHERE id=?", (uid,))

    def set_lang(self, uid, lang):
        self.q("UPDATE users SET lang=? WHERE id=?", (lang, uid))

    def set_tz(self, uid, tz):
        self.q("UPDATE users SET tz=? WHERE id=?", (tz, uid))

    def set_state(self, uid, state: dict | None):
        self.q("UPDATE users SET state=? WHERE id=?",
               (None if state is None else json.dumps(state, ensure_ascii=False), uid))

    def state(self, uid) -> dict | None:
        row = self.user(uid)
        return json.loads(row["state"]) if row and row["state"] else None

    def delete_user(self, uid):
        self.q("DELETE FROM users WHERE id=?", (uid,))

    # ----- favorites and history -----
    def favorites(self, uid):
        return [r["tool"] for r in self.all("SELECT tool FROM favorites WHERE user_id=? ORDER BY added", (uid,))]

    def toggle_favorite(self, uid, tool) -> str:
        if self.q("DELETE FROM favorites WHERE user_id=? AND tool=?", (uid, tool)).rowcount:
            return "removed"
        if len(self.favorites(uid)) >= config.MAX_FAVORITES:
            return "full"
        self.q("INSERT INTO favorites VALUES(?,?,?)", (uid, tool, time.time()))
        return "added"

    def record_use(self, uid, tool):
        with self.db:
            self.db.execute("INSERT INTO history(user_id, tool, at) VALUES(?,?,?)", (uid, tool, time.time()))
            self.db.execute("UPDATE users SET total_uses=total_uses+1 WHERE id=?", (uid,))
            self.db.execute("DELETE FROM history WHERE user_id=? AND id NOT IN "
                            "(SELECT id FROM history WHERE user_id=? ORDER BY id DESC LIMIT 200)", (uid, uid))

    def recent(self, uid, limit=config.RECENT_LIMIT):
        return [r["tool"] for r in self.all(
            "SELECT tool FROM history WHERE user_id=? GROUP BY tool ORDER BY MAX(id) DESC LIMIT ?", (uid, limit))]

    # ----- saved items (todo, notes, ...) -----
    def add_item(self, uid, tool, title, meta) -> bool:
        if self.one("SELECT COUNT(*) c FROM items WHERE user_id=? AND tool=?", (uid, tool))["c"] >= config.MAX_ITEMS:
            return False
        self.q("INSERT INTO items(user_id, tool, title, meta, created) VALUES(?,?,?,?,?)",
               (uid, tool, title, json.dumps(meta, ensure_ascii=False), time.time()))
        return True

    def items(self, uid, tool):
        rows = self.all("SELECT * FROM items WHERE user_id=? AND tool=? ORDER BY id", (uid, tool))
        return [{"id": r["id"], "title": r["title"], "meta": json.loads(r["meta"])} for r in rows]

    def item(self, uid, item_id):
        r = self.one("SELECT * FROM items WHERE id=? AND user_id=?", (item_id, uid))
        return r and {"id": r["id"], "tool": r["tool"], "title": r["title"], "meta": json.loads(r["meta"])}

    def update_item(self, uid, item_id, meta):
        self.q("UPDATE items SET meta=? WHERE id=? AND user_id=?",
               (json.dumps(meta, ensure_ascii=False), item_id, uid))

    def delete_item(self, uid, item_id):
        self.q("DELETE FROM items WHERE id=? AND user_id=?", (item_id, uid))

    # ----- timers -----
    def set_timers(self, uid, plan):
        now = time.time()
        with self.db:
            self.db.execute("DELETE FROM timers WHERE user_id=?", (uid,))
            self.db.executemany("INSERT INTO timers(user_id, due, message) VALUES(?,?,?)",
                                [(uid, now + secs, msg) for secs, msg in plan])

    def cancel_timers(self, uid) -> int:
        return self.q("DELETE FROM timers WHERE user_id=?", (uid,)).rowcount

    def due_timers(self, now=None):
        return self.all("SELECT * FROM timers WHERE due<=? ORDER BY due LIMIT 100", (now or time.time(),))

    def delete_timer(self, timer_id):
        self.q("DELETE FROM timers WHERE id=?", (timer_id,))

    # ----- ads -----
    def ad_due(self, uid, every, min_interval) -> bool:
        """Count one open; True when both the frequency and time thresholds are met."""
        self.q("UPDATE users SET ad_opens=ad_opens+1 WHERE id=?", (uid,))
        u = self.user(uid)
        return u["ad_opens"] >= every and time.time() - u["last_ad"] >= min_interval

    def create_ad_session(self, uid, token, target):
        now = time.time()
        self.q("DELETE FROM ad_sessions WHERE created<?", (now - 86400,))
        self.q("INSERT INTO ad_sessions(token, user_id, target, created) VALUES(?,?,?,?)", (token, uid, target, now))
        self.q("UPDATE users SET ad_opens=0, last_ad=? WHERE id=?", (now, uid))

    def ad_session(self, token):
        return self.one("SELECT * FROM ad_sessions WHERE token=?", (token,))

    def mark_ad_shown(self, token, creative: str | None = None):
        self.q("UPDATE ad_sessions SET shown=COALESCE(shown, ?), creative=COALESCE(?, creative) WHERE token=?",
               (time.time(), creative, token))

    def finish_ad(self, token) -> bool:
        return self.q("UPDATE ad_sessions SET done=1 WHERE token=? AND done=0", (token,)).rowcount == 1

    def ad_event(self, token, kind) -> bool:
        """Store each impression/click at most once per session."""
        return self.q("INSERT OR IGNORE INTO ad_events(token, kind, at) VALUES(?,?,?)",
                      (token, kind, time.time())).rowcount == 1

    # ----- backup -----
    def backup(self, keep=config.BACKUP_KEEP) -> Path:
        config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        target = config.BACKUP_DIR / f"liveprobot-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
        tmp = target.with_suffix(".tmp")
        dst = sqlite3.connect(tmp)
        try:
            self.db.backup(dst)
        finally:
            dst.close()
        os.replace(tmp, target)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
        for old in list_backups()[keep:]:
            old.unlink(missing_ok=True)
        return target


def list_backups() -> list[Path]:
    return sorted(config.BACKUP_DIR.glob("liveprobot-*.db"), reverse=True)


def is_healthy(path: Path) -> bool:
    try:
        con = sqlite3.connect(path)
        try:
            return con.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        finally:
            con.close()
    except sqlite3.DatabaseError:
        return False


def restore(source: Path, target: Path = config.DB_PATH):
    source = Path(source)
    if not source.is_file() or not is_healthy(source):
        raise ValueError(f"Not a healthy backup: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("-wal", "-shm"):
        Path(str(target) + suffix).unlink(missing_ok=True)
    shutil.copy2(source, target)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "backup":
        print(Database().backup())
    elif cmd == "list":
        print("\n".join(map(str, list_backups())))
    elif cmd == "restore" and len(sys.argv) == 3:
        restore(Path(sys.argv[2]))
        print("Restored.")
    else:
        print(__doc__)
