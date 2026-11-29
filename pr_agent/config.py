# pr_agent/config.py
import os
MAX_ATTEMPTS = 3
MAX_DIFF_CHARS = 40_000
DB_PATH = os.getenv("DB_PATH", "agent.db")
MODEL = os.getenv("MODEL", "gpt-4o-mini")
LINT_TIMEOUT = 20