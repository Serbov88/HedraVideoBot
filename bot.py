import os
import telebot
import requests
import time
import logging

# Настройка логов
logging.basicConfig(level=logging.INFO)

# ========== ТОКЕНЫ ==========
BOT_TOKEN = os.environ.get('BOT_TOKEN')
HEDRA_API_KEY = os.environ.get('HEDRA_API_KEY')

if not BOT_TOKEN or not HEDRA_API_KEY:
    raise ValueError("❌ Нет токенов! Добавь BOT_TOKEN и HEDRA_API_KEY в переменные окружения")

bot = telebot.TeleBot(BOT_TOKEN)

# ========== КОМАНДА /start ==========
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, 
        "👋 Привет! Я бот для оживления фото через Hedra!\n\n"
        "📸 Отправь мне фото — я сделаю видео!"
    )

# ========== ОБРАБОТКА ФОТО ==========
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    msg = bot.reply_to(message, "🎬 Отправляю фото в Hedra... это займёт около минуты")
    
    try:
        # 1. Скачиваем фото
        file_info = bot.get_file(message.photo[-1].file_id)
        photo = bot.download_file(file_info.file_path)
        
        # 2. Сохраняем временно
        with open('photo.jpg', 'wb') as f:
            f.write(photo)
        
        # 3. Отправляем в Hedra API
        with open('photo.jpg', 'rb') as f:
            hedra_response = requests.post(
                "https://api.hedra.com/v1/generate",  # ⚠️ ЕСЛИ НУЖНО — ЗАМЕНИ ЭНДПОИНТ
                headers={
                    "Authorization": f"Bearer {HEDRA_API_KEY}"
                },
                files={
                    "image": f
                },
                data={
                    "model": "hedra_omnia",           # или другая модель
                    "prompt": "animate this photo naturally",
                    "voice": "none"                    # без озвучки
                }
            )
        
        # 4. Удаляем временный файл
        os.remove('photo.jpg')
        
        # 5. Обрабатываем ответ
        if hedra_response.status_code == 200:
            data = hedra_response.json()
            # ⚠️ ТУТ НУЖНО ПОНЯТЬ, ГДЕ У HEDRA ССЫЛКА НА ВИДЕО
            video_url = data.get('video_url') or data.get('output') or data.get('result')
            
            if video_url:
                bot.delete_message(message.chat.id, msg.message_id)
                bot.send_message(message.chat.id, f"✅ Видео готово!\n{video_url}")
            else:
                bot.edit_message_text(
                    "❌ Не удалось получить ссылку на видео",
                    message.chat.id, msg.message_id
                )
        else:
            bot.edit_message_text(
                f"❌ Ошибка Hedra: {hedra_response.status_code}\n{hedra_response.text}",
                message.chat.id, msg.message_id
            )
            
    except Exception as e:
        bot.edit_message_text(f"❌ Ошибка: {str(e)}", message.chat.id, msg.message_id)

# ========== ОБРАБОТКА ТЕКСТА ==========
@bot.message_handler(func=lambda message: True)
def handle_text(message):
    bot.reply_to(message, "❌ Отправь фото, а не текст!")

# ========== ЗАПУСК ==========
if __name__ == "__main__":
    print("🚀 Бот с Hedra запускается...")
    while True:
        try:
            bot.infinity_polling()
        except Exception as e:
            print(f"Ошибка: {e}")
            time.sleep(5)
