from config import HOLD_MINUTES
from seat import change_seat
from simulation import create_seats, summarize, choose_action


def test_seat():
    """逐步檢查入座、暫離、回來、離開和到期。"""
    assert change_seat("空位", 0, "暫離") == ("空位", 0)
    assert change_seat("空位", 0, "入座") == ("使用中", 0)
    assert change_seat("使用中", 0, "暫離") == ("暫離", HOLD_MINUTES)
    assert change_seat("暫離", 1, "回來") == ("使用中", 0)
    assert change_seat("使用中", 0, "離開") == ("空位", 0)
    assert change_seat("暫離", 2, "過一分鐘") == ("暫離", 1)
    assert change_seat("暫離", 1, "過一分鐘") == ("空位", 0)
    print("單席測試通過")


def test_room():
    """測試座號、動作門檻與三種狀態的加總。"""
    seats = create_seats(19)
    assert seats[0]["seat"] == "A02"
    assert seats[18]["seat"] == "A20"
    assert create_seats(0) == []
    assert choose_action("空位", 0, 15) == "入座"
    assert choose_action("空位", 0, 16) == "過一分鐘"
    assert choose_action("暫離", 1, 1) == "過一分鐘"

    # 用已知答案的三席來測試，避免靠運氣。
    seats = [{"state": "空位"}, {"state": "使用中"}, {"state": "暫離"}]
    result = summarize(seats)
    assert result == {"total": 3, "available": 1, "occupied": 1, "away": 1}
    print("多席測試通過")


if __name__ == "__main__":
    test_seat()
    test_room()
