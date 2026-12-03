import json
from pathlib import Path


# storage.py 所在的文件夹，也就是 maze_project，相对路径
BASE_DIR = Path(__file__).resolve().parent


def load_level(level_number):
    """根据关卡编号读取并检查关卡数据。"""

    # 只允许读取第1、2、3关
    if type(level_number) is not int or level_number not in (1, 2, 3):
        raise ValueError("关卡编号只能是整数1、2、3")

    # 例如：编号1对应 level_01.json
    file_name = f"level_{level_number:02d}.json"

    # 拼接关卡文件的完整路径
    file_path = BASE_DIR / "data" / "levels" / file_name

    # 打开JSON文件，将文件内容转换成Python数据
    with open(file_path, "r", encoding="utf-8") as file:
        level = json.load(file)

    # 最外层应是一个字典
    if not isinstance(level, dict):
        raise ValueError("关卡文件最外层必须是JSON对象")

    # 检查需要的字段是否齐全
    for key in ("name", "maze", "start", "end"):
        if key not in level:
            raise ValueError(f"关卡文件缺少字段：{key}")

    if not isinstance(level["name"], str) or not level["name"].strip():
        raise ValueError("关卡名称必须是非空字符串")

    maze = level["maze"]

    # 地图必须是一个非空列表
    if not isinstance(maze, list) or len(maze) == 0:
        raise ValueError("地图必须是非空列表")

    # 第一行必须是非空列表
    if not isinstance(maze[0], list) or len(maze[0]) == 0:
        raise ValueError("地图每行必须是非空列表")

    rows = len(maze)
    cols = len(maze[0])

    # 检查每行长度及格子内容
    for row in maze:
        if not isinstance(row, list) or len(row) != cols:
            raise ValueError("地图每一行的格子数量必须相同")

        for cell in row:
            if type(cell) is not int or cell not in (0, 1):
                raise ValueError("地图中的格子只能是整数0或1")

    # 检查起点和终点
    for key in ("start", "end"):
        position = level[key]

        if not isinstance(position, list) or len(position) != 2:
            raise ValueError(f"{key}必须包含行号和列号两个数")

        row, col = position

        if type(row) is not int or type(col) is not int:
            raise ValueError(f"{key}的行号和列号必须是整数")

        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"{key}超出了地图范围")

        if maze[row][col] != 0:
            raise ValueError(f"{key}必须位于道路上")

    if level["start"] == level["end"]:
        raise ValueError("起点和终点不能相同")

    # 检查通过，将整份关卡数据交给调用它的代码
    return level

#   临时检查代码
if __name__ == "__main__":
    try:
        for i in range(1, 4):
            level = load_level(i)

            print("关卡名称：", level["name"])
            print("地图行数：", len(level["maze"]))
            print("地图列数：", len(level["maze"][0]))
            print("起点位置：", level["start"])
            print("终点位置：", level["end"])

            print("地图内容：")
            for row in level["maze"]:
                print(row)

    except (OSError, ValueError) as error:
        print("关卡加载失败：", error)