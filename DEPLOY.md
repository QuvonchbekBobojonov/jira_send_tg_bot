# Serverga deploy qilish (Linux + Docker)

Bu qo'llanma botni Linux serverda (Ubuntu/Debian) 24/7 ishlatish uchun.

## 1. Serverda Docker o'rnatish (agar yo'q bo'lsa)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # keyin qaytadan login qiling
```

## 2. Loyihani serverga ko'chirish

Git orqali:

```bash
git clone <repozitoriya-url> jira_send_tg
cd jira_send_tg
```

Yoki to'g'ridan-to'g'ri fayllarni `scp` bilan yuklang:

```bash
scp -r ./jira_send_tg user@server:/home/user/
```

## 3. Sozlamalarni kiriting

```bash
cp .env.example .env
nano .env        # tokenlarni to'ldiring
```

> ⚠️ `.env` faylida maxfiy tokenlar bor — uni hech kimga bermang, git'ga qo'shmang
> (`.gitignore` allaqachon himoya qiladi).

## 4. Ishga tushirish

```bash
docker compose up -d --build
```

## 5. Tekshirish va boshqarish

```bash
docker compose ps            # holat (healthy/unhealthy ko'rinadi)
docker compose logs -f       # jonli loglar
docker compose restart       # qayta ishga tushirish
docker compose down          # to'xtatish va o'chirish
```

## Yangilanish (kod o'zgargach)

```bash
git pull            # yoki yangi fayllarni yuklang
docker compose up -d --build
```

Holat (`./data/seen_tasks.json`) saqlanib qoladi — yangilanishdan keyin takror xabar kelmaydi.

## Server uchun qo'shilgan imkoniyatlar

| Imkoniyat | Tafsilot |
|-----------|----------|
| **Avtomatik qayta ishga tushish** | `restart: unless-stopped` — server reboot bo'lsa ham bot ko'tariladi |
| **Healthcheck** | Bot qotib qolsa, `docker ps` da `unhealthy` ko'rinadi |
| **Graceful shutdown** | `docker stop` da SIGTERM ushlanib, holat toza saqlanadi |
| **Resurs limiti** | Maks. 0.5 CPU / 128MB RAM — boshqa xizmatlarga xalal bermaydi |
| **Log rotatsiyasi** | Loglar maks. 10MB × 3 fayl — disk to'lib ketmaydi |
| **Non-root** | Konteyner `appuser` ostida ishlaydi (xavfsizlik) |

## Avtomatik boshlanish (ixtiyoriy — systemd)

Docker `restart: unless-stopped` odatda yetarli. To'liq nazorat uchun systemd unit:

```ini
# /etc/systemd/system/jira-tg.service
[Unit]
Description=Jira Telegram Bot
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/user/jira_send_tg
ExecStart=/usr/bin/docker compose up -d --build
ExecStop=/usr/bin/docker compose down

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now jira-tg.service
```
