# 只用已知輸入檢查判斷。不連網，也不寫到實際的 CSV。
from a01_history import read_status
from a01_distance import read_distance


def test_status():
    """檢查狀態、倒數邊界與不應該寫入的資料。"""
    for text in ["空位", "使用中", "測不到", "已離線"]:
        assert read_status(text) == {"state": text, "seconds": ""}
    for left in [1, 10, 600]:
        assert read_status(f"暫離 {left} 秒") == {"state": "暫離", "seconds": left}
    for text in ["", "A01_OK", "暫離 0 秒", "暫離 601 秒", "暫離 a 秒", "暫離 5 分"]:
        assert read_status(text) is None
    print("A01 狀態測試通過")


def test_distance():
    """檢查兩種 Thonny 格式和無效距離。"""
    assert read_distance("A01 6.1 cm 使用中") == [6.1, "使用中", ""]
    assert read_distance("A01 28 cm 暫離 9 秒") == [28.0, "暫離", 9]
    assert read_distance("A01 28.3 cm｜暫離｜剩餘 10 秒") == [28.3, "暫離", 10]
    assert read_distance("A01 42.0 cm｜空位｜綠燈") == [42.0, "空位", ""]
    for text in ["A01 測不到", "A01 -1 cm 空位", "A02 10 cm 空位", "A01 abc cm 空位"]:
        assert read_distance(text) is None
    print("A01 距離測試通過")


if __name__ == "__main__":
    test_status()
    test_distance()
