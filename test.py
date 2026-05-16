from WizardCLI import Grid
import random
from time import perf_counter

bench = Grid(240, "Matrix")
def create_columns(count, ymax):
    return [{
        'y': random.randint(-ymax, 0),
        'speed': random.randint(1, 2),
        'chars': [chr(random.randint(33, 126)) for _ in range(15)]
    } for _ in range(count)]

columns = create_columns(bench.xmax, bench.ymax)
fps_avg = 0
counter = 0
start = perf_counter()
for fps in bench:
    fps_avg += fps
    counter += 1
    bench.stop(perf_counter() < start+20)
    if len(columns) != bench.xmax:
        columns = create_columns(bench.xmax, bench.ymax)
    for x in range(bench.xmax):
        col = columns[x]
        for i, char in enumerate(col['chars']):
            pos_y = int(col['y']) - i
            if 0 <= pos_y < bench.ymax:
                color = 0xFFFFFF if i == 0 else (0x66FF66 if i < 5 else 0x003300)
                bench.add(char, x, pos_y, foreground=color)
        col['y'] += col['speed']
        if col['y'] - len(col['chars']) > bench.ymax:
            col['y'] = 0
            col['speed'] = random.randint(1, 2)
    bench.add(f"{fps_avg//counter} FPS ", 0, 0, foreground=0xFFFFFF)