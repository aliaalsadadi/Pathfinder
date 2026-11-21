from dirs import DIRS
import heapq


def astar(
    maze, start, goal, h
):  # h is the heuristic function passed as a parameter e.g. manhattan,euclidean
    n = len(maze)  # number of rows
    m = len(maze[0])  # number of cols
    open_g = {start: 0}

    opn = [(h(start, goal), 0, start, [])]  # f,g,cur,path
    explored = []
    closed = {}
    f_values = {}  # to be used in viz
    while len(opn) > 0:
        f, g, cur, path = heapq.heappop(opn)
        f_values[cur] = f
        if g > open_g[cur]:
            continue  # we reached this point before from a better way so skip
        path = path + [cur]
        closed[cur] = g
        del open_g[cur]
        explored.append(cur)
        if cur == goal:
            return path, explored, f_values
        cur_row, cur_col = cur
        for dir_r, dir_c in DIRS:
            next_r = cur_row + dir_r
            next_c = cur_col + dir_c
            nxt = (next_r, next_c)
            if 0 <= next_c < m and 0 <= next_r < n and maze[next_r][next_c] == " ":
                if nxt in closed:  # in close list
                    if g + 1 < closed[nxt]:
                        del closed[nxt]
                        open_g[nxt] = g + 1
                        heapq.heappush(
                            opn, (g + 1 + h(nxt, goal), g + 1, (next_r, next_c), path)
                        )  # add back to open
                elif nxt in open_g:  # in open
                    if g + 1 < open_g[nxt]:
                        open_g[nxt] = g + 1
                        heapq.heappush(
                            opn, (g + 1 + h(nxt, goal), g + 1, (next_r, next_c), path)
                        )

                else:  # not in open or close
                    open_g[nxt] = g + 1
                    heapq.heappush(
                        opn, (g + 1 + h(nxt, goal), g + 1, (next_r, next_c), path)
                    )
    return None, explored, f_values
