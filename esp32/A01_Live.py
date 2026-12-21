# StudyFlow A01 雙超音波版。請在私人副本設定與 Node-RED V3 相同的 GROUP。
from machine import Pin, time_pulse_us
from umqtt.simple import MQTTClient
from wifi_test import station
import time

GROUP = "YOUR_GROUP"
TOPIC = ("studyflow/" + GROUP + "/A01/status").encode()
LIMIT_CM = 22       # 距離門檻，單位為公分
HOLD_SECONDS = 10   # 示範用 10 秒

# 第一顆超音波
trig1 = Pin(18, Pin.OUT)
echo1 = Pin(32, Pin.IN)

# 第二顆超音波
trig2 = Pin(26, Pin.OUT)
echo2 = Pin(27, Pin.IN)

trig1.value(0)
trig2.value(0)

# 共陰極 RGB LED
r = Pin(23, Pin.OUT)
g = Pin(22, Pin.OUT)
b = Pin(21, Pin.OUT)


def get_distance(trig, echo):
    """測量距離，測不到時回傳 -1。"""
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    try:
        duration = time_pulse_us(echo, 1, 30000)
    except OSError:
        return -1

    distance = duration / 58
    if distance < 2 or distance > 400:
        return -1
    return round(distance, 1)


def show_distance(distance):
    """將距離轉換成文字。"""
    if distance == -1:
        return "測不到"
    return str(distance) + " cm"


def decide(d1, d2):
    """任一顆量到近距離就判為近，兩顆都量到遠距離才判為遠。"""
    if 0 < d1 <= LIMIT_CM or 0 < d2 <= LIMIT_CM:
        return "近"
    elif d1 > LIMIT_CM and d2 > LIMIT_CM:
        return "遠"
    else:
        return "未知"


def light(state):
    """根據座位狀態控制 LED。"""
    if state == "使用中":
        r.value(1)
        g.value(0)
        b.value(0)
    elif state == "空位":
        r.value(0)
        g.value(1)
        b.value(0)
    elif state == "暫離":
        r.value(0)
        g.value(0)
        b.value(1)
    else:
        r.value(0)
        g.value(0)
        b.value(0)


def connect_mqtt():
    """連接 MQTT 伺服器。"""
    client = MQTTClient(
        ("sf-dual-" + GROUP).encode(),
        "broker.emqx.io",
        port=1883
    )
    client.connect()
    print("已連上 MQTT")
    return client


def main():
    """執行雙超音波座位偵測。"""
    state = "等待測量"
    previous = ""
    away_start = None
    last_message = ""
    last_send = None
    last_try = None
    client = None

    light("停止")
    print("StudyFlow A01 雙超音波座位感測系統")
    print("開始偵測")
    if not station.isconnected():
        print("Wi-Fi 未連線，先進行燈號測試")

    try:
        while True:
            time.sleep_ms(400)
            d1 = get_distance(trig1, echo1)
            time.sleep_ms(100)  # 錯開觸發時間，減少干擾
            d2 = get_distance(trig2, echo2)
            now = time.ticks_ms()
            current = decide(d1, d2)
            print("第一顆", show_distance(d1), "｜第二顆", show_distance(d2))

            # 連續兩次結果相同才確認
            if current != previous:
                previous = current
                print("A01 確認中")
                continue

            if current == "未知":
                # 讀值不足時不釋放座位。恢復後若仍暫離，就重新倒數。
                away_start = None
                light("測不到")
                message = "測不到"
            else:
                if current == "近":
                    state = "使用中"
                    away_start = None
                elif state == "等待測量":
                    state = "空位"
                elif state == "使用中":
                    state = "暫離"
                    away_start = now

                if state == "暫離":
                    if away_start is None:
                        away_start = now
                    elapsed = time.ticks_diff(now, away_start) // 1000
                    left = HOLD_SECONDS - elapsed
                    if left <= 0:
                        state = "空位"
                        away_start = None

                light(state)
                message = state
                if state == "暫離":
                    message = "暫離 " + str(left) + " 秒"

            # 狀態改變立即傳送，狀態相同則約每秒更新一次
            if last_send is not None:
                if message == last_message:
                    if time.ticks_diff(now, last_send) < 1000:
                        continue

            last_message = message
            last_send = now
            if current == "未知":
                print("A01 測不到")
            else:
                # 只從有效距離中取較近的數值
                if d1 == -1:
                    distance = d2
                elif d2 == -1:
                    distance = d1
                else:
                    distance = min(d1, d2)
                print("A01", distance, "cm", message)

            if not station.isconnected():
                client = None
                continue

            try:
                if client is None:
                    if last_try is not None:
                        if time.ticks_diff(now, last_try) < 5000:
                            continue
                    last_try = now
                    client = connect_mqtt()
                client.publish(TOPIC, message.encode())
            except OSError as error:
                client = None
                print("MQTT 連線中斷，稍後重試", error)

    except KeyboardInterrupt:
        print("停止測試")
    finally:
        trig1.value(0)
        trig2.value(0)
        light("停止")
        if client is not None:
            try:
                client.publish(TOPIC, "已離線".encode())
                client.disconnect()
            except OSError:
                print("無法傳送離線訊息")


if __name__ == "__main__":
    main()
