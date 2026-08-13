from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, GiftEvent, FollowEvent
import threading
import time
import os
import requests

app = Flask(__name__)

USERNAME = "milana_ccc"

STORED_NICKS = []
STORED_GIFTS = []
last_clear_time = time.time()
is_connected = False

client = TikTokLiveClient(unique_id=USERNAME)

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

@client.on(GiftEvent)
async def on_gift(event: GiftEvent):
    global STORED_GIFTS
    
    nickname = event.user.unique_id
    gift_name = event.gift.name
    repeat_count = event.repeat_count
    
    gift_type = "gift"
    
    if "ROSE" in gift_name.upper():
        gift_type = "rose"
        print(f"🌹 ROSE! {nickname} отправил {gift_name} x{repeat_count}")
    elif "POMEGRANATE" in gift_name.upper():
        gift_type = "pomegranate"
        print(f"🍎 POMEGRANATE! {nickname} отправил {gift_name} x{repeat_count}")
    elif "TIKTOK" in gift_name.upper():
        gift_type = "explosion"
        print(f"💥 ВЗРЫВ! {nickname} отправил {gift_name} x{repeat_count}")
    else:
        print(f"🎁 ПОДАРОК! {nickname} отправил {gift_name} x{repeat_count}")
    
    STORED_GIFTS.append({
        "nickname": nickname,
        "gift": gift_name,
        "type": gift_type,
        "count": repeat_count,
        "timestamp": time.time()
    })

@client.on(FollowEvent)
async def on_follow(event: FollowEvent):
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

def keep_alive():
    url = f"https://{os.environ.get('RENDER_SERVICE_NAME', 'serrrrpo')}.onrender.com/"
    while True:
        try:
            requests.get(url, timeout=10)
            print("🏓 KEEP-ALIVE ПИНГ УСПЕШЕН")
        except Exception as e:
            print(f"❌ KEEP-ALIVE ОШИБКА: {e}")
        time.sleep(300)

@app.route('/api_roblox', methods=['GET'])
def api_roblox():
    global STORED_NICKS
    current_queue = STORED_NICKS.copy()
    STORED_NICKS = []
    return jsonify({"nicks": current_queue, "count": len(current_queue)})

@app.route('/api_gifts', methods=['GET'])
def api_gifts():
    global STORED_GIFTS
    current_gifts = STORED_GIFTS.copy()
    STORED_GIFTS = []
    return jsonify({"gifts": current_gifts, "count": len(current_gifts)})

@app.route('/status', methods=['GET'])
def status():
    return jsonify({
        "status": "online" if is_connected else "offline",
        "username": USERNAME,
        "nicks_queue": len(STORED_NICKS),
        "gifts_queue": len(STORED_GIFTS)
    })

@app.route('/')
def home():
    return f"""
    <h1>🎮 TikTok to Roblox Bridge</h1>
    <p>Статус: <b>{"✅ ONLINE" if is_connected else "❌ OFFLINE"}</b></p>
    <p>Юзернейм: @{USERNAME}</p>
    <p>Ников в очереди: <b>{len(STORED_NICKS)}</b></p>
    <p>Подарков в очереди: <b>{len(STORED_GIFTS)}</b></p>
    <hr>
    <h3>🎁 МЕХАНИКИ ПОДАРКОВ:</h3>
    <ul>
        <li>🌹 <b>ROSE</b> → 10 клонов персонажа</li>
        <li>🍎 <b>POMEGRANATE</b> → полная очистка</li>
        <li>💥 <b>TikTok</b> → ВЗРЫВ! (удаление всех + звук + камера на точку 1)</li>
        <li>🎁 <b>Любой другой подарок</b> → THANKS ❤️</li>
        <li>🔔 <b>Подписка</b> → спец. уведомление</li>
    </ul>
    """

if __name__ == '__main__':
    thread = threading.Thread(target=start_tiktok_client)
    thread.daemon = True
    thread.start()
    
    keep_alive_thread = threading.Thread(target=keep_alive)
    keep_alive_thread.daemon = True
    keep_alive_thread.start()
    
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print(f"📡 СЛУШАЕМ ЧАТ @{USERNAME}")
    print("🌹 ROSE → 10 клонов")
    print("🍎 POMEGRANATE → очистка")
    print("💥 TikTok → ВЗРЫВ!")
    print("=" * 60)
    
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
