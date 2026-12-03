import random

#   随机回溯法

def generate_maze(size):
    """生成指定大小的随机迷宫，返回地图、起点和终点。"""

    # 1. 检查地图大小
    if type(size) is not int:
        raise ValueError("地图大小必须是整数")

    if size < 5 or size % 2 == 0:
        raise ValueError("地图大小必须是不小于5的奇数")

    # 2. 创建一张全部是墙的地图
    maze = [[1 for _ in range(size)] for _ in range(size)]      #   这是一张 size 行、每行 size 列的二维列表

    # 3. 设置起点和终点
    start = (1, 1)
    end = (size - 2, size - 2)

    # 将起点挖成道路
    maze[start[0]][start[1]] = 0

    # 4. 用列表记录挖路过程经过的位置
    stack = [start]

    # 每次向上、下、左、右移动两格
    directions = [
        (-2, 0),
        (2, 0),
        (0, -2),
        (0, 2)
    ]

    # 5. 持续挖路，直到所有位置都处理完
    while stack:        #   列表非空时，在条件判断中相当于 True；空列表相当于 False
        # 取出当前所在位置，但不从列表中删除
        row, col = stack[-1]

        # 保存本次可以继续挖路的目标位置
        candidates = []

        # 检查四个方向
        for dr, dc in directions:
            next_row = row + dr
            next_col = col + dc

            # 目标必须在外围墙的内部
            if 1 <= next_row < size - 1 and 1 <= next_col < size - 1:

                # 目标还是墙，说明还没有挖到这个位置
                if maze[next_row][next_col] == 1:
                    candidates.append((next_row, next_col))

        # 6. 如果有可以继续挖路的位置
        if candidates:
            # 随机选择一个目标
            next_row, next_col = random.choice(candidates)

            # 计算当前位置和目标位置中间的墙
            wall_row = (row + next_row) // 2
            wall_col = (col + next_col) // 2

            # 打通中间的墙
            maze[wall_row][wall_col] = 0

            # 将目标位置挖成道路
            maze[next_row][next_col] = 0

            # 记录新位置，下一轮从这里继续挖路
            stack.append((next_row, next_col))

        # 7. 如果没有可以继续挖路的位置
        else:
            # 退回上一个位置，尝试其他方向
            stack.pop()

    # 8. 将生成结果交给调用这个函数的代码
    return maze, start, end


# 检查代码
if __name__ == "__main__":
    maze, start, end = generate_maze(15)

    print("地图大小：", len(maze), "行", len(maze[0]), "列")
    print("起点：", start)
    print("终点：", end)
    print("迷宫：")

    for row in maze:
        print(" ".join(str(cell) for cell in row))