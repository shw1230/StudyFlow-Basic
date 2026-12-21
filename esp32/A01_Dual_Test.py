# StudyFlow A01 雙超音波測試｜在 Thonny 選 MicroPython (ESP32)，按 F5
# 先確認兩個 ECHO 都各自分壓。這支程式不連 MQTT，也不控制 LED。
from machine import Pin, time_pulse_us
import time

trig1 = Pin(18, Pin.OUT, value=0)
echo1 = Pin(32, Pin.IN)
trig2 = Pin(26, Pin.OUT, value=0)
echo2 = Pin(27, Pin.IN)


def distance(trig, echo):
    """觸發一顆 HC-SR04，回傳距離（公分），無有效回波時回傳 None。"""
    trig.value(0)
    time.sleep_us(3)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    try:
        pulse = time_pulse_us(echo, 1, 30000)
    except OSError:
        return None
    if pulse <= 0:
        return None
    cm = pulse / 58
    if cm < 2 or cm > 400:
        return None
    return round(cm, 1)


def show(cm):
    """把量測結果轉成適合顯示的文字。"""
    if cm is None:
        return "測不到"
    return str(cm) + " cm"


def main():
    """輪流測量兩顆，按 Ctrl+C 停止。"""
    print("A01 雙超音波測試，請分別移動兩顆前方的書本")
    time.sleep_ms(500)
    try:
        while True:
            d1 = distance(trig1, echo1)
            time.sleep_ms(100)  # 錯開觸發時間，降低互相干擾
            d2 = distance(trig2, echo2)
            print("第一顆", show(d1), "｜第二顆", show(d2))
            time.sleep_ms(400)
    except KeyboardInterrupt:
        print("停止測試")
    finally:
        trig1.value(0)
        trig2.value(0)


if __name__ == "__main__":
    main()
