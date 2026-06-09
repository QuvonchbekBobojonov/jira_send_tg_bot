"""
Jira -> Telegram bildirishnoma boti.

Sizga tayinlangan (assignee) Jira tasklarini kuzatib boradi va
yangi yoki yangilangan tasklar paydo bo'lganda Telegram'ga xabar yuboradi.

Ishga tushirish:
    python jira_telegram_notify.py
"""

import os
import sys
import json
import time
import html
import signal
import logging
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
# Holat fayli: Docker'da STATE_DIR (volume) ichida, aks holda skript yonida
STATE_DIR = Path(os.environ.get("STATE_DIR", BASE_DIR))
STATE_FILE = STATE_DIR / "seen_tasks.json"
# Health fayli: healthcheck oxirgi muvaffaqiyatli tekshiruv vaqtini o'qiydi
HEALTH_FILE = STATE_DIR / "health.txt"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("jira-tg")


class GracefulExit:
    """SIGTERM/SIGINT'ni ushlab, siklni toza to'xtatadi (Docker stop uchun)."""

    def __init__(self):
        self.stop = False
        signal.signal(signal.SIGTERM, self._handle)
        signal.signal(signal.SIGINT, self._handle)

    def _handle(self, signum, frame):
        log.info("To'xtatish signali qabul qilindi (%s). Yakunlanmoqda...", signum)
        self.stop = True


def load_env(path: Path) -> dict:
    """.env faylini oddiy o'qish (tashqi kutubxonasiz).

    Docker'da sozlamalar muhit o'zgaruvchilari orqali ham berilishi mumkin —
    .env fayli bo'lmasa, os.environ'dan o'qiymiz.
    """
    if not path.exists():
        return {}
    cfg = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            cfg[key.strip()] = value.strip().strip('"').strip("'")
    # Muhit o'zgaruvchilari .env'dagi qiymatlardan ustun turadi (Docker uchun)
    for key in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN",
                "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
                "CHECK_INTERVAL_MINUTES", "JIRA_JQL"):
        if os.environ.get(key):
            cfg[key] = os.environ[key]
    if not cfg:
        sys.exit(
            "XATO: na .env fayli, na muhit o'zgaruvchilari topildi.\n"
            "'.env.example' faylidan nusxa olib, '.env' deb nomlang va to'ldiring."
        )
    return cfg


def require(cfg: dict, key: str) -> str:
    val = cfg.get(key, "")
    if not val:
        sys.exit(f"XATO: '{key}' sozlamasi to'ldirilmagan (.env yoki muhit o'zgaruvchisi).")
    return val


def load_state() -> dict:
    """Oldin ko'rilgan tasklar: {issue_key: updated_timestamp}."""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_jira_issues(cfg: dict) -> list:
    """JQL bo'yicha tasklarni Jira REST API'dan olib keladi."""
    url = f"{cfg['JIRA_BASE_URL'].rstrip('/')}/rest/api/3/search/jql"
    jql = cfg.get(
        "JIRA_JQL",
        "assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC",
    )
    payload = {
        "jql": jql,
        "maxResults": 50,
        "fields": ["summary", "status", "priority", "updated", "issuetype"],
    }
    resp = requests.post(
        url,
        json=payload,
        auth=(cfg["JIRA_EMAIL"], cfg["JIRA_API_TOKEN"]),
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("issues", [])


def format_message(cfg: dict, issue: dict, is_new: bool) -> str:
    f = issue["fields"]
    key = issue["key"]
    summary = html.escape(f.get("summary", "(sarlavhasiz)"))
    status = html.escape(f.get("status", {}).get("name", "—"))
    priority = html.escape((f.get("priority") or {}).get("name", "—"))
    itype = html.escape((f.get("issuetype") or {}).get("name", "—"))
    link = f"{cfg['JIRA_BASE_URL'].rstrip('/')}/browse/{key}"
    tag = "🆕 Yangi task" if is_new else "🔄 Yangilandi"
    return (
        f"{tag}\n\n"
        f"<b>{html.escape(key)}</b>: {summary}\n"
        f"📌 Turi: {itype}\n"
        f"📊 Holat: {status}\n"
        f"⚡ Muhimlik: {priority}\n\n"
        f'<a href="{link}">Jira\'da ochish ↗</a>'
    )


def send_telegram(cfg: dict, text: str) -> None:
    url = f"https://api.telegram.org/bot{cfg['TELEGRAM_BOT_TOKEN']}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": cfg["TELEGRAM_CHAT_ID"],
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        },
        timeout=30,
    )
    resp.raise_for_status()


def check_once(cfg: dict, state: dict) -> int:
    """Bir marta tekshiradi. Yuborilgan xabarlar sonini qaytaradi."""
    issues = fetch_jira_issues(cfg)
    sent = 0
    for issue in issues:
        key = issue["key"]
        updated = issue["fields"].get("updated", "")
        prev = state.get(key)
        if prev == updated:
            continue  # o'zgarmagan, o'tkazib yuboramiz
        is_new = prev is None
        try:
            send_telegram(cfg, format_message(cfg, issue, is_new))
            state[key] = updated
            sent += 1
        except requests.RequestException as e:
            log.warning("Telegram'ga yuborishda xato (%s): %s", key, e)
    if sent:
        save_state(state)
    return sent


def touch_health() -> None:
    """Oxirgi muvaffaqiyatli tekshiruv vaqtini yozadi (healthcheck o'qiydi)."""
    try:
        HEALTH_FILE.write_text(str(int(time.time())), encoding="utf-8")
    except OSError:
        pass


def interruptible_sleep(seconds: int, exiter: "GracefulExit") -> None:
    """To'xtatish signali kelsa, kutishni darhol uzadi."""
    for _ in range(seconds):
        if exiter.stop:
            return
        time.sleep(1)


def main() -> None:
    cfg = load_env(ENV_FILE)
    for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN",
              "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        require(cfg, k)

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    interval = int(cfg.get("CHECK_INTERVAL_MINUTES", "5")) * 60
    state = load_state()
    first_run = len(state) == 0
    exiter = GracefulExit()

    log.info("Bot ishga tushdi. Har %d daqiqada tekshiriladi.", interval // 60)
    if first_run:
        log.info("Birinchi ishga tushish: mavjud tasklar 'ko'rilgan' deb belgilanadi "
                 "(spam bo'lmasligi uchun), keyingilari haqida xabar keladi.")

    while not exiter.stop:
        try:
            if first_run:
                # Birinchi marta: mavjudlarni jim ravishda belgilab qo'yamiz
                for issue in fetch_jira_issues(cfg):
                    state[issue["key"]] = issue["fields"].get("updated", "")
                save_state(state)
                log.info("%d ta mavjud task belgilab qo'yildi.", len(state))
                first_run = False
            else:
                n = check_once(cfg, state)
                log.info("Tekshirildi. %d ta xabar yuborildi.", n)
            touch_health()
        except requests.RequestException as e:
            log.error("Tarmoq/Jira xatosi: %s", e)
        except Exception as e:  # noqa: BLE001 — kutilmagan xato sikldan chiqarmasin
            log.exception("Kutilmagan xato: %s", e)
        interruptible_sleep(interval, exiter)

    log.info("To'xtatildi.")


if __name__ == "__main__":
    main()
