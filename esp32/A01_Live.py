# GitHub 範例。第一次使用前請依 README.md 設定 MQTT 群組代號。
# StudyFlow A01｜先保留 ESP32 上的 wifi_test.py，在 Thonny 按 F5。
# 公開 MQTT 僅用於桌面示範。只傳狀態與剩餘秒數，距離留在 Thonny。
from machine import Pin
from umqtt.simple import MQTTClient
from wifi_test import station
import time

TOPIC = b"studyflow/YOUR_GROUP/A01/status"
LIMIT_CM = 22       # 桌上測試的距離，安裝後再量
HOLD_SECONDS = 10   # 示範用 10 秒。正式保留 10 分鐘時改成 600

trig = Pin(18, Pin.OUT)
echo = Pin(32, Pin.IN)
trig.value(0)

r = Pin(23, Pin.OUT)
g = Pin(22, Pin.OUT)
b = Pin(21, Pin.OUT)


def light(red, green, blue):
    r.value(red)
    g.value(green)
    b.value(blue)


def get_distance():
    # 發出觸發訊號
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    # 等待回音開始。超過 30 毫秒就放棄這一次。
    wait = time.ticks_us()
    while echo.value() == 0:
        if time.ticks_diff(time.ticks_us(), wait) >= 30000:
            return -1

    # 計算回音持續時間。收不到結束訊號時也要停止等待。
    start = time.ticks_us()
    while echo.value() == 1:
        if time.ticks_diff(time.ticks_us(), start) >= 30000:
            return -1

    duration = time.ticks_diff(time.ticks_us(), start)
    distance = (duration / 2) / 29.1
    if distance < 2 or distance > 400:
        return -1
    return distance


def connect_mqtt():
    client = MQTTClient(b"sf-YOUR_GROUP", "broker.emqx.io", port=1883)
    client.connect()
    print("已連上 MQTT")
    return client


# 連續兩次量到同一側，才切換狀態。
state = "等待測量"
previous = ""
away_start = 0
last_message = ""
last_send = None
last_try = None
client = None
light(0, 0, 0)

try:
    print("A01 開始偵測。按 Ctrl+C 停止。")
    if not station.isconnected():
        print("Wi-Fi 未連線，先用燈號測試。網路恢復後可按 F5 重跑。")

    while True:
        time.sleep(0.5)
        distance = get_distance()
        now = time.ticks_ms()

        if distance == -1:
            # 測不到時熄燈，不把座位判成空位。
            light(0, 0, 0)
            previous = ""
            message = "測不到"
        else:
            distance = round(distance, 1)
            if distance <= LIMIT_CM:
                current = "近"
            else:
                current = "遠"

            if current != previous:
                previous = current
                print("A01", distance, "cm 確認中")
                continue

            if current == "近":
                state = "使用中"
            elif state == "使用中":
                state = "暫離"
                away_start = now
            elif state == "等待測量":
                state = "空位"

            if state == "暫離":
                seconds = time.ticks_diff(now, away_start) // 1000
                left = HOLD_SECONDS - seconds
                if left <= 0:
                    state = "空位"

            if state == "使用中":
                light(1, 0, 0)
                message = "使用中"
            elif state == "暫離":
                light(0, 0, 1)
                message = "暫離 " + str(left) + " 秒"
            else:
                light(0, 1, 0)
                message = "空位"

        # 狀態改變就送出。沒有改變時，每秒更新一次。
        if message == last_message and time.ticks_diff(now, last_send) < 1000:
            continue
        last_message = message
        last_send = now

        if distance == -1:
            print("A01 測不到")
        else:
            print("A01", distance, "cm", message)

        if not station.isconnected():
            client = None
            continue

        try:
            if client is None:
                if last_try is not None and time.ticks_diff(now, last_try) < 5000:
                    continue
                last_try = now
                client = connect_mqtt()
            client.publish(TOPIC, message.encode())
        except OSError as error:
            client = None
            print("MQTT 連線中斷，稍後重試", error)

except KeyboardInterrupt:
    print("A01 已停止")
finally:
    trig.value(0)
    light(0, 0, 0)
    if client is not None:
        try:
            client.publish(TOPIC, "已離線".encode())
            client.disconnect()
        except OSError:
            print("未能通知看板，請等 8 秒確認逾時。")
