from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent
import threading
import time
import os

app = Flask(__name__)

# ===== НАСТРОЙКИ =====
USERNAME = "milana_ccc"
NICK_QUEUE = []  # ОЧЕРЕДЬ НИКОВ (НЕ УНИКАЛЬНАЯ!)
last_clear_time = time.time()
is_connected = False
processed_count = 0  # СЧЁТЧИК ОБРАБОТАННЫХ НИКОВ

# ===== КЛИЕНТ TIKTOK =====
client = TikTokLiveClient(unique_id=USERNAME)

@client.on(CommentEvent)
async def on_comment(event: CommentEvent):
    global NICK_QUEUE, last_clear_time, processed_count
    
    nickname = event.user.nickname
    
    # ОЧИЩАЕМ ОЧЕРЕДЬ РАЗ В 60 СЕКУНД (ЕСЛИ НИКТО НЕ ПИШЕТ)
    if time.time() - last_clear_time > 60 and len(NICK_QUEUE) > 0:
        print(f"🧹 АВТООЧИСТКА ОЧЕРЕДИ (БЫЛО: {len(NICK_QUEUE)})")
        NICK_QUEUE = []
        last_clear_time = time.time()
    
    # ДОБАВЛЯЕМ НИК В ОЧЕРЕДЬ (ДАЖЕ ЕСЛИ ОН УЖЕ ЕСТЬ!)
    if nickname and nickname != "":
        NICK_QUEUE.append(nickname)
        processed_count = processed_count + 1
        print(f"📝 НОВЫЙ НИК В ОЧЕРЕДЬ: {nickname} (ВСЕГО В ОЧЕРЕДИ: {len(NICK_QUEUE)})")

def start_tiktok_client():
    global is_connected
    while True:
        try:
            print(f"🔄 ПОДКЛЮЧЕНИЕ К @{USERNAME}...")
            is_connected = True
            client.run()
        except Exception as e:
            print(f"❌ ОШИБКА: {e}")
            is_connected = False
            time.sleep(10)

# ===== API ЭНДПОИНТЫ =====

@app.route('/api_roblox', methods=['GET'])
def api_roblox():
    """ВОЗВРАЩАЕТ ВСЮ ОЧЕРЕДЬ НИКОВ И ОЧИЩАЕТ ЕЁ"""
    global NICK_QUEUE, last_clear_time
    
    # КОПИРУЕМ ОЧЕРЕДЬ
    current_queue = NICK_QUEUE.copy()
    
    # ОЧИЩАЕМ ОЧЕРЕДЬ (ЧТОБЫ НЕ БЫЛО МУСОРА)
    NICK_QUEUE = []
    last_clear_time = time.time()
    
    print(f"📤 ОТДАНО НИКОВ: {len(current_queue)} (ОЧЕРЕДЬ ОЧИЩЕНА)")
    
    return jsonify({
        "nicks": current_queue,
        "count": len(current_queue),
        "processed_total": processed_count
    })

@app.route('/api_roblox/status', methods=['GET'])
def api_status():
    """СТАТУС СЕРВЕРА"""
    return jsonify({
        "status": "online" if is_connected else "offline",
        "username": USERNAME,
        "queue_size": len(NICK_QUEUE),
        "processed_total": processed_count,
        "connected": is_connected
    })

@app.route('/api_roblox/clear', methods=['POST'])
def api_clear():
    """РУЧНАЯ ОЧИСТКА ОЧЕРЕДИ"""
    global NICK_QUEUE
    NICK_QUEUE = []
    return jsonify({
        "status": "success",
        "message": "Очередь очищена",
        "queue_size": 0
    })

@app.route('/')
def home():
    return """
    <h1>🎮 TikTok to Roblox Bridge</h1>
    <p>Статус: <b>""" + ("✅ ONLINE" if is_connected else "❌ OFFLINE") + """</b></p>
    <p>Юзернейм: @""" + USERNAME + """</p>
    <p>В очереди: <b>""" + str(len(NICK_QUEUE)) + """</b></p>
    <p>Обработано всего: <b>""" + str(processed_count) + """</b></p>
    <hr>
    <p>📡 /api_roblox - получить и очистить очередь</p>
    <p>📡 /api_roblox/status - статус</p>
    <p>📡 /api_roblox/clear (POST) - очистить очередь</p>
    """

if __name__ == '__main__':
    thread = threading.Thread(target=start_tiktok_client)
    thread.daemon = True
    thread.start()
    
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print("📝 НИКИ БУДУТ ДОБАВЛЯТЬСЯ В ОЧЕРЕДЬ КАЖДЫЙ РАЗ, КОГДА ИХ ПИШУТ!")
    print("🔄 ПОСЛЕ ЗАПРОСА /api_roblox ОЧЕРЕДЬ ОЧИЩАЕТСЯ!")
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
