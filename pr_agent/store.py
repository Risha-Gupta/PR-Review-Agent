# pr_agent/store.py
import sqlite3
from .config import DB_PATH

def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.execute("CREATE TABLE IF NOT EXISTS posted_reviews(thread_id TEXT PRIMARY KEY, review_id TEXT, pr_url TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS reviews(thread_id TEXT PRIMARY KEY, pr_url TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    return c

def get_posted(c, tid):
    r = c.execute("SELECT review_id FROM posted_reviews WHERE thread_id=?", (tid,)).fetchone()
    return r[0] if r else None

def mark_posted(c, tid, rid, url):
    c.execute("INSERT OR IGNORE INTO posted_reviews VALUES (?,?,?)", (tid, rid, url)); c.commit()