from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, GiftEvent, FollowEvent
import threading
import time
import os
import requests

app = Flask(__name__)

# =================================================================
#  НАСТРОЙКИ
# =================================================================

USERNAME = "milana_ccc"  # ← ТВОЙ ЮЗЕРНЕЙМ

STORED_NICKS = []
STORED_GIFTS = []
last_clear_time = time.time()
is_connected = False

client = TikTokLiveClient(unique_id=USERNAME)

# =================================================================
#  📝 ОБРАБОТЧИК СООБЩЕНИЙ В ЧАТЕ (НИКНЕЙМЫ)
# =================================================================

@client.on(CommentEvent)
async def on_comment(event: CommentEvent):
    global STORED_NICKS, last_clear_time
    nickname = event.comment
    nickname = nickname.strip()
    
    if time.time() - last_clear_time > 60:
        STORED_NICKS = []
        last_clear_time = time.time()
    
    if nickname and nickname != "":
        STORED_NICKS.append(nickname)
        print(f"📝 НОВЫЙ НИК: {nickname}")

# =================================================================
#  🎁 ОБРАБОТЧИК ПОДАРКОВ
# =================================================================

@client.on(GiftEvent)
async def on_gift(event: GiftEvent):
    global STORED_GIFTS
    
    nickname = event.user.unique_id
    gift_name = event.gift.name
    repeat_count = event.repeat_count
    
    # ОПРЕДЕЛЯЕМ ТИП ПОДАРКА
    gift_type = "gift"  # ПО УМОЛЧАНИЮ
    if "ROSE" in gift_name.upper():
        gift_type = "rose"
    elif "POMEGRANATE" in gift_name.upper():
        gift_type = "pomegranate"
    
    # СОХРАНЯЕМ В ОЧЕРЕДЬ
    STORED_GIFTS.append({
        "nickname": nickname,
        "gift": gift_name,
        "type": gift_type,
        "count": repeat_count,
        "timestamp": time.time()
    })
    
    print(f"🎁 ПОДАРОК! {nickname} отправил {gift_name} x{repeat_count} (тип: {gift_type})")

# =================================================================
#  🔔 ОБРАБОТЧИК ПОДПИСОК
# =================================================================

@client.on(FollowEvent)
async def on_follow(event: FollowEvent):
    """СРАБАТЫВАЕТ, КОГДА ЗРИТЕЛЬ ПОДПИСЫВАЕТСЯ НА КАНАЛ"""
    global STORED_GIFTS
    
    nickname = event.user.unique_id
    
    STORED_GIFTS.append({
        "nickname": nickname,
        "gift": "Подписка",
        "type": "subscribe",
        "count": 1,
        "timestamp": time.time()
    })
    
    print(f"🔔 ПОДПИСКА! {nickname} подписался на канал!")

# =================================================================
#  🔌 ПОДКЛЮЧЕНИЕ К TIKTOK
# =================================================================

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

# =================================================================
#  🏓 KEEP-ALIVE (НЕ ДАЁТ ЗАСНУТЬ НА БЕСПЛАТНОМ ПЛАНЕ)
# =================================================================

def keep_alive():
    url = f"https://{os.environ.get('RENDER_SERVICE_NAME', 'serrrrpo')}.onrender.com/"
    while True:
        try:
            requests.get(url, timeout=10)
            print("🏓 KEEP-ALIVE ПИНГ УСПЕШЕН")
        except Exception as e:
            print(f"❌ KEEP-ALIVE ОШИБКА: {e}")
        time.sleep(300)  # 5 МИНУТ

# =================================================================
#  🌐 API ЭНДПОИНТЫ
# =================================================================

@app.route('/api_roblox', methods=['GET'])
def api_roblox():
    """ВОЗВРАЩАЕТ НИКИ ИЗ ЧАТА И ОЧИЩАЕТ ИХ"""
    global STORED_NICKS
    current_queue = STORED_NICKS.copy()
    STORED_NICKS = []
    return jsonify({
        "nicks": current_queue,
        "count": len(current_queue)
    })

@app.route('/api_gifts', methods=['GET'])
def api_gifts():
    """ВОЗВРАЩАЕТ ПОДАРКИ И ПОДПИСКИ И ОЧИЩАЕТ ИХ"""
    global STORED_GIFTS
    current_gifts = STORED_GIFTS.copy()
    STORED_GIFTS = []
    return jsonify({
        "gifts": current_gifts,
        "count": len(current_gifts)
    })

@app.route('/status', methods=['GET'])
def status():
    """СТАТУС СЕРВЕРА"""
    return jsonify({
        "status": "online" if is_connected else "offline",
        "username": USERNAME,
        "nicks_queue": len(STORED_NICKS),
        "gifts_queue": len(STORED_GIFTS),
        "connected_since": "active" if is_connected else "inactive"
    })

@app.route('/')
def home():
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>TikTok to Roblox Bridge</title>
        <style>
            body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; background: #0a0a1a; color: #fff; }}
            .card {{ background: #1a1a2e; padding: 20px; border-radius: 10px; margin-bottom: 20px; border: 1px solid #2a2a4a; }}
            .status {{ color: {"#00ff88" if is_connected else "#ff4444"}; font-weight: bold; }}
            .badge {{ display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 12px; margin-right: 5px; }}
            .green {{ background: #00ff88; color: #000; }}
            .red {{ background: #ff4444; color: #fff; }}
            .blue {{ background: #4488ff; color: #fff; }}
            .purple {{ background: #aa44ff; color: #fff; }}
            hr {{ border-color: #2a2a4a; }}
        </style>
    </head>
    <body>
        <h1>🎮 TikTok to Roblox Bridge</h1>
        <p>Статус: <span class="status">{"✅ ONLINE" if is_connected else "❌ OFFLINE"}</span></p>
        <p>Юзернейм: <b>@{USERNAME}</b></p>
        
        <div class="card">
            <h3>📊 ОЧЕРЕДИ</h3>
            <p>📝 Ников в очереди: <b>{len(STORED_NICKS)}</b></p>
            <p>🎁 Подарков в очереди: <b>{len(STORED_GIFTS)}</b></p>
        </div>
        
        <div class="card">
            <h3>🎯 ДОСТУПНЫЕ КОМАНДЫ</h3>
            <ul>
                <li><span class="badge green">🌹 ROSE</span> → 10 клонов персонажа</li>
                <li><span class="badge red">🍎 POMEGRANATE</span> → полная очистка</li>
                <li><span class="badge blue">🔔 ПОДПИСКА</span> → спец. уведомление + звук</li>
                <li><span class="badge purple">🎁 ЛЮБОЙ ПОДАРОК</span> → THANKS ❤️</li>
            </ul>
        </div>
        
        <div class="card">
            <h3>📡 API ЭНДПОИНТЫ</h3>
            <ul>
                <li><b>GET /api_roblox</b> - получить ники из чата</li>
                <li><b>GET /api_gifts</b> - получить подарки и подписки</li>
                <li><b>GET /status</b> - статус сервера</li>
            </ul>
        </div>
        
        <hr>
        <p style="color: #666; font-size: 12px;">🏓 KEEP-ALIVE активен (пинг каждые 5 минут)</p>
    </body>
    </html>
    """

# =================================================================
#  🚀 ЗАПУСК СЕРВЕРА
# =================================================================

if __name__ == '__main__':
    # ЗАПУСКАЕМ ПАРСЕР TIKTOK
    thread = threading.Thread(target=start_tiktok_client)
    thread.daemon = True
    thread.start()
    
    # ЗАПУСКАЕМ KEEP-ALIVE (ДЛЯ БЕСПЛАТНОГО ПЛАНА)
    keep_alive_thread = threading.Thread(target=keep_alive)
    keep_alive_thread.daemon = True
    keep_alive_thread.start()
    
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print(f"📡 СЛУШАЕМ ЧАТ @{USERNAME}")
    print("📝 НИКИ ДОСТУПНЫ ПО /api_roblox")
    print("🎁 ПОДАРКИ И ПОДПИСКИ ПО /api_gifts")
    print("🏓 KEEP-ALIVE АКТИВЕН (ПИНГ КАЖДЫЕ 5 МИНУТ)")
    print("=" * 60)
    
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
