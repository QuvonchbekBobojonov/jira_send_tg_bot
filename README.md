# Jira → Telegram bildirishnoma boti

Sizga tayinlangan Jira tasklarini kuzatib boradi va yangi yoki yangilangan
tasklar paydo bo'lganda Telegram'ga avtomatik xabar yuboradi.

## 1. Kutubxonani o'rnatish

```powershell
pip install -r requirements.txt
```

## 2. Tokenlarni olish

### Jira API token
1. Kiring: https://id.atlassian.com/manage-profile/security/api-tokens
2. **Create API token** tugmasini bosing → nom bering → tokenni nusxalang.
3. `JIRA_BASE_URL` — bu sizning Jira manzilingiz, masalan `https://kompaniya.atlassian.net`
4. `JIRA_EMAIL` — Jira'ga kiradigan email.

### Telegram bot token
1. Telegram'da [@BotFather](https://t.me/BotFather) ga yozing.
2. `/newbot` buyrug'ini yuboring → bot nomi va username bering.
3. BotFather sizga **token** beradi (masalan `123456:ABC-...`) — uni `TELEGRAM_BOT_TOKEN` ga qo'ying.

### Telegram chat ID
1. O'z botingizga Telegram'da bir marta **/start** yozing (bot sizga yoza olishi uchun shart!).
2. [@userinfobot](https://t.me/userinfobot) ga `/start` yozing — u sizning **Id** raqamingizni beradi.
3. Shu raqamni `TELEGRAM_CHAT_ID` ga qo'ying.

## 3. Sozlash

`.env.example` faylidan nusxa oling va `.env` deb nomlang:

```powershell
Copy-Item .env.example .env
```

So'ng `.env` faylini ochib, yuqorida olgan ma'lumotlaringizni to'ldiring.

## 4. Ishga tushirish

```powershell
python jira_telegram_notify.py
```

- Birinchi ishga tushganda mavjud tasklar "ko'rilgan" deb belgilanadi (spam bo'lmasligi uchun).
- Keyin har `CHECK_INTERVAL_MINUTES` daqiqada yangi/yangilangan tasklar tekshiriladi.
- To'xtatish: `Ctrl+C`.

## Docker bilan ishga tushirish (tavsiya etiladi)

Python yoki kutubxona o'rnatish shart emas — faqat Docker kerak.

**1.** `.env` faylini tayyorlang (yuqoridagi 2–3 qadamlar bo'yicha tokenlar bilan to'ldiring).

**2.** Ishga tushiring:

```powershell
docker compose up -d --build
```

**3.** Loglarni ko'rish:

```powershell
docker compose logs -f
```

**To'xtatish:**

```powershell
docker compose down
```

- `restart: unless-stopped` — kompyuter yoki Docker qayta ishga tushsa, bot avtomatik ko'tariladi.
- Ko'rilgan tasklar holati `./data` papkasida (Docker volume) saqlanadi — konteyner o'chsa ham yo'qolmaydi.
- Sozlamani o'zgartirsangiz (`.env`), `docker compose up -d --build` ni qayta ishlating.

## Serverga deploy qilish

Linux serverda 24/7 ishlatish uchun to'liq qo'llanma: [DEPLOY.md](DEPLOY.md).

## Eslatmalar
- `seen_tasks.json` — avtomatik yaratiladi, qaysi tasklar ko'rilganini saqlaydi. O'chirmang.
- Filtrni o'zgartirmoqchi bo'lsangiz, `.env` dagi `JIRA_JQL` ni tahrirlang.
