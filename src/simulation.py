import random

from config import SIMULATION_COUNT
from seat import change_seat


def create_seats(count):
    """建立模擬座位清單，A01 留給實體感測器。"""
    seats = []
    for number in range(2, count + 2):
        name = f"A{number:02d}"  # 2 補成 02，10 保持 10
        state = random.choice(["空位", "使用中"])
        seat = {"seat": name, "state": state, "remaining_minutes": 0}
        seats.append(seat)
    return seats


def choose_action(state, left, roll):
    """用 1 到 100 的亂數選動作。機率只用來展示。"""
    if state == "空位" and roll <= 15:
        return "入座"
    if state == "使用中" and roll <= 10:
        return "暫離"
    # 只剩一分鐘時，下一輪就到期，讓倒數優先。
    if state == "暫離" and left > 1 and roll <= 10:
        return "回來"
    return "過一分鐘"


def advance(seats):
    """每一席各走一分鐘，直接更新清單中的座位。"""
    for seat in seats:
        state = seat["state"]
        left = seat["remaining_minutes"]
        roll = random.randint(1, 100)
        action = choose_action(state, left, roll)
        state, left = change_seat(state, left, action)
        seat["state"] = state
        seat["remaining_minutes"] = left


def summarize(seats):
    """逐席計算空位、使用中和暫離，暫離不能算成空位。"""
    available = 0
    occupied = 0
    away = 0
    for seat in seats:
        if seat["state"] == "空位":
            available = available + 1
        elif seat["state"] == "使用中":
            occupied = occupied + 1
        elif seat["state"] == "暫離":
            away = away + 1
    return {"total": len(seats), "available": available, "occupied": occupied, "away": away}


if __name__ == "__main__":
    seats = create_seats(SIMULATION_COUNT)
    if not seats:
        print("模擬已關閉。")
    else:
        print("第 0 分鐘", summarize(seats))
        for minute in range(1, 6):
            advance(seats)
            print(f"第 {minute} 分鐘", summarize(seats))
