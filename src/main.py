from seat import change_seat


def main():
    """用鍵盤操作一個模擬座位，每按一次 Enter 才過一分鐘。"""
    state = "空位"
    left = 0
    minute = 0
    # 字典的左邊是按鍵，右邊是要做的事。直接按 Enter 會得到空字串。
    actions = {"1": "入座", "2": "暫離", "3": "回來", "4": "離開", "": "過一分鐘"}

    print("StudyFlow  |  A02 單席練習")
    print("1 入座   2 暫離   3 回來   4 離開   Enter 過一分鐘   Q 結束")

    while True:
        print(f"\n第 {minute} 分鐘  |  A02 {state}  |  剩餘保留 {left} 分鐘")
        try:
            key = input("請選擇動作 > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("結束練習。")
            break
        if key == "q":
            break
        if key not in actions:
            print("請按 1、2、3、4、Enter 或 Q。")
            continue

        action = actions[key]
        if action == "過一分鐘":
            minute = minute + 1

        # 記下改動前的狀態，才能判斷動作是否有成功。
        old_state = state
        state, left = change_seat(state, left, action)
        if action != "過一分鐘" and old_state == state:
            print(f"目前是{state}，不能執行「{action}」。")


if __name__ == "__main__":
    main()
