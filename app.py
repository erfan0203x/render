import os
import json
import logging
from rubka.asynco import Robot
from rubka.context import Message
import asyncio

# --- تنظیمات لاگ‌ها ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- توکن ربات ---
# اگر توی رندر متغیر RUBIKA_TOKEN رو تنظیم کردی، خودش از اونجا می‌خونه.
# اگر نه، می‌تونی توکن رو جایگزین کنی.
TOKEN = os.environ.get("RUBIKA_TOKEN", "TOKEN_ROBOTETO_INJA_BEZAR")

# --- تنظیمات ---
DATA_FILE = "replies.json"
ADMIN_PASSWORD = "0203"

bot = Robot(token=TOKEN)

# --- توابع ذخیره‌سازی ---
def load_replies():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_replies(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logger.error(f"Error saving: {e}")

authorized_users = set()

# --- هندلر اصلی ---
@bot.on_message()
async def handle_message(bot: Robot, message: Message):
    try:
        text = message.text
        user_id = message.sender_id

        if not text:
            return

        is_private = (message.chat_type == "User" or message.chat_type == "Private")

        # 1. بررسی رمز عبور (فقط در پیوی)
        if text.strip() == ADMIN_PASSWORD:
            if is_private:
                authorized_users.add(user_id)
                await message.reply("✅ دسترسی مدیریت فعال شد! حالا می‌توانید با فرمت `{کلمه:پاسخ}` پاسخ‌های جدید تعریف کنید.")
                logger.info(f"User {user_id} authorized in PV.")
            return

        # 2. تعریف پاسخ جدید (فقط در پیوی و برای ادمین)
        if user_id in authorized_users and text.startswith("{") and text.endswith("}"):
            if is_private:
                try:
                    content = text[1:-1]
                    if ':' in content:
                        keyword, reply_text = content.split(":", 1)
                        keyword = keyword.strip()
                        reply_text = reply_text.strip()

                        if keyword and reply_text:
                            replies = load_replies()
                            replies[keyword] = reply_text
                            save_replies(replies)
                            await message.reply(f"✅ پاسخ برای کلمه «{keyword}» ذخیره شد.")
                    else:
                        await message.reply("❌ فرمت صحیح نیست. لطفاً به شکل `{کلمه:پاسخ}` ارسال کنید.")
                except Exception as e:
                    await message.reply("❌ خطایی در پردازش فرمت رخ داد.")
            return

        # 3. پاسخ خودکار هوشمند (پیدا کردن اولین کلمه کلیدی در متن)
        replies = load_replies()
        
        found_keyword = None
        min_index = len(text) + 1  # یه عدد بزرگتر از طول متن

        for keyword in replies.keys():
            idx = text.find(keyword)
            
            # اگر کلمه پیدا شد و از کلمه‌های قبلی زودتر اومده بود
            # (شرط دوم برای وقتیه که دو کلمه دقیقاً از یک نقطه شروع بشن، اونوقت کلمه طولانی‌تر رو انتخاب میکنه)
            if idx != -1 and (idx < min_index or (idx == min_index and len(keyword) > len(found_keyword or ""))):
                min_index = idx
                found_keyword = keyword

        if found_keyword:
            await message.reply(replies[found_keyword])
            logger.info(f"Auto-reply sent for '{found_keyword}' in {message.chat_type}.")

    except Exception as e:
        logger.error(f"Unexpected error: {e}")

# --- شروع ربات ---
async def main():
    logger.info("Starting Rubika bot...")
    try:
        await bot.run()
    except Exception as e:
        logger.critical(f"Bot crashed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
