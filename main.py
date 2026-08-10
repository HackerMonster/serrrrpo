from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, GiftEvent
import threading
import time
import os

app = Flask(__name__)

# ===== НАСТРОЙКИ =====
USERNAME = "milana_ccc"  # ← ТВОЙ ЮЗЕРНЕЙМ В TIKTOK

# ХРАНИЛИЩЕ ДЛЯ НИКОВ И ПОДАРКОВ
STORED_NICKS = []
STORED_GIFTS = []
last_clear_time = time.time()
is_connected = False

# ===== СОЗДАЁМ КЛИЕНТ TIKTOK =====
client = TikTokLiveClient(unique_id=USERNAME)

# ========================================================
#  📝 ОБРАБОТЧИК СООБЩЕНИЙ В ЧАТЕ (НИКНЕЙМЫ)
# ========================================================
@client.on(CommentEvent)
async def on_comment(event: CommentEvent):
    """
    СРАБАТЫВАЕТ ПРИ КАЖДОМ НОВОМ СООБЩЕНИИ В ЧАТЕ.
    БЕРЁМ ТЕКСТ СООБЩЕНИЯ (ЭТО НИКНЕЙМ ИЗ ROBLOX)
    """
    global STORED_NICKS, last_clear_time
    
    # БЕРЁМ ТЕКСТ СООБЩЕНИЯ (ТО, ЧТО НАПИСАЛ ЗРИТЕЛЬ)
    nickname = event.comment  # ← ЭТО НИКНЕЙМ ИЗ ROBLOX
    nickname = nickname.strip()  # УБИРАЕМ ЛИШНИЕ ПРОБЕЛЫ
    
    # ОЧИЩАЕМ СПИСОК РАЗ В 60 СЕКУНД (ЧТОБЫ НЕ ПЕРЕПОЛНЯЛСЯ)
    if time.time() - last_clear_time > 60:
        STORED_NICKS = []
        last_clear_time = time.time()
    
    # ДОБАВЛЯЕМ НИК В СПИСОК, ЕСЛИ ОН НЕ ПУСТОЙ
    if nickname and nickname != "":
        STORED_NICKS.append(nickname)
        print(f"📝 НОВЫЙ НИК ИЗ ЧАТА: {nickname}")

# ========================================================
#  🎁 ОБРАБОТЧИК ПОДАРКОВ
# ========================================================
@client.on(GiftEvent)
async def on_gift(event: GiftEvent):
    """
    СРАБАТЫВАЕТ ПРИ ПОЛУЧЕНИИ ПОДАРКА В TIKTOK.
    """
    global STORED_GIFTS
    
    # БЕРЁМ ДАННЫЕ О ПОДАРКЕ
    nickname = event.user.unique_id      # НИК ЗРИТЕЛЯ В TIKTOK
    gift_name = event.gift.name          # НАЗВАНИЕ ПОДАРКА
    repeat_count = event.repeat_count    # КОЛИЧЕСТВО
    
    # ДОБАВЛЯЕМ В СПИСОК ПОДАРКОВ
    gift_data = {
        "nickname": nickname,            # ← ЭТОТ НИК БУДЕТ ПОКАЗАН НА ЭКРАНЕ
        "gift": gift_name,
        "count": repeat_count,
        "timestamp": time.time()
    }
    STORED_GIFTS.append(gift_data)
    
    print(f"🎁 ПОДАРОК! {nickname} отправил {gift_name} x{repeat_count}")
    print(f"📦 ВСЕГО ПОДАРКОВ В ОЧЕРЕДИ: {len(STORED_GIFTS)}")

# ========================================================
#  🔌 ПОДКЛЮЧЕНИЕ К TIKTOK
# ========================================================
def start_tiktok_client():
    """
    ЗАПУСКАЕТ ПОДКЛЮЧЕНИЕ К TIKTOK В ОТДЕЛЬНОМ ПОТОКЕ.
    ПРИ ОБРЫВЕ ПЫТАЕТСЯ ПЕРЕПОДКЛЮЧИТЬСЯ.
    """
    global is_connected
    while True:
        try:
            print(f"🔄 ПОДКЛЮЧЕНИЕ К @{USERNAME}...")
            is_connected = True
            client.run()  # ← ОСНОВНОЙ ЦИКЛ ПРОСЛУШКИ
        except Exception as e:
            print(f"❌ ОШИБКА ПОДКЛЮЧЕНИЯ: {e}")
            is_connected = False
            print("🔄 ПЕРЕПОДКЛЮЧЕНИЕ ЧЕРЕЗ 10 СЕКУНД...")
            time.sleep(10)

# ========================================================
#  🌐 API ЭНДПОИНТЫ ДЛЯ ROBLOX
# ========================================================

@app.route('/api_roblox', methods=['GET'])
def api_roblox():
    """
    ВОЗВРАЩАЕТ СПИСОК НИКОВ ИЗ ЧАТА И ОЧИЩАЕТ ЕГО.
    ROBLOX ОПРАШИВАЕТ ЭТОТ ЭНДПОИНТ КАЖДЫЕ 1-4 СЕКУНДЫ.
    """
    global STORED_NICKS
    current_queue = STORED_NICKS.copy()
    STORED_NICKS = []  # ← ОЧИЩАЕМ ПОСЛЕ ОТДАЧИ
    return jsonify({
        "nicks": current_queue,
        "count": len(current_queue)
    })

@app.route('/api_gifts', methods=['GET'])
def api_gifts():
    """
    ВОЗВРАЩАЕТ СПИСОК ПОДАРКОВ И ОЧИЩАЕТ ЕГО.
    ROBLOX ОПРАШИВАЕТ ЭТОТ ЭНДПОИНТ КАЖДЫЕ 2 СЕКУНДЫ.
    """
    global STORED_GIFTS
    current_gifts = STORED_GIFTS.copy()
    STORED_GIFTS = []  # ← ОЧИЩАЕМ ПОСЛЕ ОТДАЧИ
    return jsonify({
        "gifts": current_gifts,
        "count": len(current_gifts)
    })

@app.route('/status', methods=['GET'])
def status():
    """
    СТАТУС СЕРВЕРА ДЛЯ ПРОВЕРКИ.
    """
    return jsonify({
        "status": "online" if is_connected else "offline",
        "username": USERNAME,
        "nicks_queue": len(STORED_NICKS),
        "gifts_queue": len(STORED_GIFTS)
    })

@app.route('/')
def home():
    """
    ГЛАВНАЯ СТРАНИЦА ДЛЯ ПРОВЕРКИ РАБОТЫ.
    """
    return f"""
    <h1>🎮 TikTok to Roblox Bridge</h1>
    <p>Статус: <b>{"✅ ONLINE" if is_connected else "❌ OFFLINE"}</b></p>
    <p>Юзернейм: @{USERNAME}</p>
    <p>Ников в очереди: <b>{len(STORED_NICKS)}</b></p>
    <p>Подарков в очереди: <b>{len(STORED_GIFTS)}</b></p>
    <hr>
    <p>📡 /api_roblox - получить ники из чата</p>
    <p>📡 /api_gifts - получить подарки</p>
    <p>📡 /status - статус сервера</p>
    """

# ========================================================
#  🚀 ЗАПУСК СЕРВЕРА
# ========================================================
if __name__ == '__main__':
    # ЗАПУСКАЕМ ПАРСЕР TIKTOK В ОТДЕЛЬНОМ ПОТОКЕ
    thread = threading.Thread(target=start_tiktok_client)
    thread.daemon = True
    thread.start()
    
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print(f"📡 СЛУШАЕМ ЧАТ @{USERNAME}")
    print(f"📝 НИКИ ДОСТУПНЫ ПО /api_roblox")
    print(f"🎁 ПОДАРКИ ДОСТУПНЫ ПО /api_gifts")
    print("=" * 60)
    
    # ЗАПУСКАЕМ ВЕБ-СЕРВЕР
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
