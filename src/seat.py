from config import HOLD_MINUTES


def change_seat(state, left, action):
    """輸入目前狀態、剩餘分鐘、動作，回傳新的狀態和剩餘分鐘。"""
    if action == "入座" and state == "空位":
        return "使用中", 0

    if action == "暫離" and state == "使用中":
        return "暫離", HOLD_MINUTES

    if action == "回來" and state == "暫離":
        return "使用中", 0

    if action == "離開":
        return "空位", 0

    # 只有暫離中的座位要倒數。
    if action == "過一分鐘" and state == "暫離":
        left = left - 1
        if left <= 0:
            return "空位", 0
        return "暫離", left

    # 例如空位不能暫離，所以原樣回傳。
    return state, left
