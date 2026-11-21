from maze import load_maze, save_maze

maze = [[" ", " ", "#"], [" ", " ", "#"], [" ", "#", " "]]
save_maze(maze, "test")
saved_maze = load_maze("test")
print(saved_maze)
