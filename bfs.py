from dirs import DIRS
from collections import deque


def bfs(maze, start, goal):
    n = len(maze)  # number of rows
    m = len(maze[0])  # number of cols
    visited = [[False] * m for _ in range(n)]
    q = deque((start, []))
    visited[start[0]][start[1]] = True
    explored = []
    while len(q) > 0:
        cur, path = q.popleft()
        path = path + [cur]
        explored.append(cur)
        if cur == goal:
            return path, explored
        cur_row, cur_col = cur
        for dir_r, dir_c in DIRS:
            next_r = cur_row + dir_r
            next_c = cur_col + dir_c
            if (
                0 <= next_c < m
                and 0 <= next_r < n
                and maze[next_r][next_c] == " "
                and not visited[next_r][next_c]
            ):
                visited[next_r][next_c] = True
                q.append(((next_r, next_c), path))

    return None, explored
