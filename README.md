# LiveProBot

**All Your Daily Tools in One Place.** — ১২০টি টুল, বাংলা ও English, SQLite, কোনো Admin Panel বা Firebase নেই।

## ১. Bot Token

1. Telegram-এ [@BotFather](https://t.me/BotFather) খুলে `/newbot` দিন।
2. নাম দিন `LiveProBot`, তারপর `bot` দিয়ে শেষ হয় এমন username।
3. `.env.example` কপি করে `.env` বানান এবং `BOT_TOKEN=` এর পরে টোকেন বসান।

`.env` ফাইল কখনো GitHub-এ দেবেন না। টোকেন ফাঁস হলে BotFather-এ `/revoke` করুন।

## ২. চালু করা (Python 3.10+)

```bash
cd LiveProBot
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # তারপর .env পূরণ করুন
python -m unittest discover -s tests
python bot.py
```

বিজ্ঞাপন ছাড়া চালাতে শুধু `BOT_TOKEN` লাগে।

## ৩. বিজ্ঞাপন যুক্ত করা

### আগে জেনে নিন

- [AdsGram moderation rules](https://docs.adsgram.ai/publisher/moderation) অনুযায়ী প্রতিটি কাজের আগে বাধ্যতামূলক বিজ্ঞাপন, প্রতি ক্লিকে বিজ্ঞাপন, বা বিজ্ঞাপন ছাড়া মূল ফিচার বন্ধ রাখা নিষেধ।
- তাই ডিফল্টে প্রতি ৫টি টুল/ক্যাটাগরি খোলায়, কমপক্ষে ৫ মিনিট বিরতিতে বিজ্ঞাপনের প্রস্তাব আসে এবং **"বিজ্ঞাপন ছাড়া চালিয়ে যান"** বোতাম থাকে। `config.json` → `ads` থেকে সংখ্যা বদলানো যায়।
- `AD_REQUIRED=true` করলে skip বোতাম চলে যায়। AdsGram-এর সাথে এটি ব্যবহার করলে আবেদন বাতিল বা অ্যাকাউন্ট বন্ধ হতে পারে।
- Back, Home, Cancel, Restart বোতামে বিজ্ঞাপন আসে না।
- এই ডিফল্ট সেটিংস দিলেই অনুমোদন নিশ্চিত হয় না; সিদ্ধান্ত provider-এর।

### HTTPS লাগবে

Mini App শুধু HTTPS-এ খোলে। নিজের ডোমেইন থাকলে [Caddy](https://caddyserver.com) সবচেয়ে সহজ (`/etc/caddy/Caddyfile`):

```
bot.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

`.env`-এ: `MINIAPP_URL=https://bot.example.com`

### বিকল্প ক: AdsGram

1. AdsGram publisher অ্যাকাউন্টে আপনার বট/Mini App যোগ করুন, URL হিসেবে `MINIAPP_URL` দিন।
2. **Interstitial** ব্লক বানান; ID দেখতে `int-12345` এর মতো।
3. `.env`-এ `AD_PROVIDER=adsgram` এবং `AD_BLOCK_ID=int-12345`।

SDK ব্যবহারে কোনো গোপন API key লাগে না। AdsGram নিজের ফুল-স্ক্রিন বিজ্ঞাপন নিজের close/skip নিয়মে দেখায় এবং Impression/Click নিজেই গোনে। আমাদের ১০ সেকেন্ডের countdown ও disabled Close বোতাম তার নিচের স্ক্রিনে চলে; AdsGram-এর বিজ্ঞাপনের ভেতরের বোতাম আমরা নিয়ন্ত্রণ করি না।

### বিকল্প খ: Direct JSON API

যে অনুমোদিত provider (বা সরাসরি স্পনসর) নিচের contract মানে, তার জন্য। এখানে পুরো স্ক্রিন ও ১০ সেকেন্ডের নিয়ম আমাদের নিয়ন্ত্রণে।

```
GET {AD_API_URL}?user_id=123&language=bn
Authorization: Bearer {AD_API_KEY}
```
```json
{"title":"...","text":"...","image_url":"https://...","button_text":"...",
 "click_url":"https://...","impression_url":"https://..."}
```

`AD_PROVIDER=direct`, `AD_API_URL`, `AD_API_KEY` সেট করুন। অন্য ফরম্যাটের API হলে `advertisements.py`-র `fetch_creative` বদলাতে হবে। বিজ্ঞাপন দেখা গেলে `impression_url` একবার ডাকা হয়; click গোনে provider-এর `click_url`। আপনার provider-এ `user_id` পাঠানোর কথা ব্যবহারকারীদের জানান।

বিজ্ঞাপন না পাওয়া গেলে ব্যবহারকারী **Retry** বা **Continue** পান। কোনো কৃত্রিম view তৈরি হয় না। নিজের বিজ্ঞাপনে নিজে বারবার ক্লিক করবেন না।

## ৪. Hosting

Long polling ব্যবহার হয়। লাগবে: সবসময় চালু থাকা সার্ভার, **persistent disk**, আর বিজ্ঞাপনের জন্য HTTPS। একই টোকেনে একটির বেশি instance চালাবেন না। যেসব free hosting ঘুমিয়ে পড়ে বা restart-এ ফাইল মুছে দেয়, সেগুলো উপযোগী নয়।

### VPS + systemd (স্বয়ংক্রিয় restart)

```bash
sudo useradd -r -m liveprobot
sudo cp -r LiveProBot /opt/
cd /opt/LiveProBot
sudo python3 -m venv venv
sudo venv/bin/pip install -r requirements.txt
sudo cp .env.example .env && sudo nano .env
sudo chown -R liveprobot: /opt/LiveProBot
sudo chmod 600 .env
sudo cp liveprobot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now liveprobot
journalctl -u liveprobot -f
```

### Docker

```bash
docker build -t liveprobot .
docker run -d --name liveprobot --restart unless-stopped \
  --env-file .env -e DATA_DIR=/data/db -e BACKUP_DIR=/data/backups -e LOG_DIR=/data/logs -e WEB_HOST=0.0.0.0 \
  -v liveprobot-data:/data -p 127.0.0.1:8080:8080 liveprobot
```

## ৫. Backup ও Restore

- চালু হওয়ার সময় এবং প্রতি ৬ ঘণ্টায় backup হয়; সর্বশেষ ২৮টি থাকে (প্রায় ৭ দিন)।
- ডাটাবেজ হারালে বা নষ্ট হলে চালুর সময় সর্বশেষ ভালো backup থেকে নিজে restore হয়।
- হাতে করতে: `python database.py backup` / `list` / `restore <file>` (restore-এর আগে বট বন্ধ করুন)।
- **Backup একই ডিস্কে থাকলে ডিস্ক নষ্ট হলে সব হারাবে।** `backups/` ফোল্ডার নিয়মিত অন্য জায়গায় কপি করুন (cron + rsync/rclone)।

## ৬. নিরাপত্তা

- Secret শুধু environment-এ; SQL সব parameterized।
- ক্যালকুলেটর `eval()` ব্যবহার করে না।
- আপলোড ১ MB পর্যন্ত UTF-8, মেমরিতে প্রসেস হয়, ডিস্কে রাখা হয় না। XML-এ DOCTYPE/ENTITY ও YAML alias বন্ধ।
- ব্যবহারকারী প্রতি ১০ সেকেন্ডে সর্বোচ্চ ২০টি অনুরোধ।
- Mini App অনুরোধ Telegram signature দিয়ে যাচাই হয়; ১০ সেকেন্ড সার্ভারেও পরীক্ষা হয়। (বিজ্ঞাপন না থাকার "Continue" ক্লায়েন্টের রিপোর্টের উপর নির্ভর করে, তাই দক্ষ ব্যবহারকারী এড়াতে পারে।)
- শুধু private chat-এ কাজ করে। Settings থেকে ব্যবহারকারী নিজের ডেটা মুছতে পারেন।
- ডাটাবেজ এনক্রিপ্ট করা নয়; সার্ভারের access সীমিত রাখুন।

## ৭. লঞ্চের আগে হাতে পরীক্ষা

- [ ] `/start` → ভাষা → Main Menu
- [ ] প্রতিটি ক্যাটাগরি, Next/Previous/Back/Home
- [ ] কয়েকটি টুল, বিশেষ করে ফাইল আপলোড (CSV to JSON), QR Code, রঙের ছবি
- [ ] Search: `বয়স`, `JSON`
- [ ] Favorite/Remove, Recently Used, Profile
- [ ] ১ মিনিটের Study Timer; চলাকালে বট restart
- [ ] বিজ্ঞাপন: ১০ সেকেন্ড, Close, Retry/Continue (আসল ফোনে)

## ফাইল

| ফাইল | কাজ |
|---|---|
| `bot.py` | চালু করা, timer, backup |
| `handlers.py` | Telegram update, rate limit |
| `engine.py` | মেনু ও টুলের flow |
| `tool_registry.py` | ১২০ টুলের তালিকা |
| `tools/` | টুলের Python function |
| `keyboards.py`, `translations.py` | বোতাম ও ভাষা |
| `database.py` | SQLite, backup, restore |
| `advertisements.py`, `miniapp/` | বিজ্ঞাপন |
| `config.py`, `config.json` | সেটিংস |

## জানা সীমাবদ্ধতা

- Electricity Bill-এ রেট আপনি দেন; কোনো সরকারি ট্যারিফ বসানো নেই।
- World Clock ও Timezone অফলাইন `tzdata` থেকে চলে।
- XML Validator শুধু well-formed কি না দেখে, schema নয়।
- BMI রোগনির্ণয় নয়।
