from sys import stdout
from shutil import get_terminal_size
from colorama import init
from time import perf_counter_ns, sleep
from typing import Optional
from PIL import Image
from functools import lru_cache
from os import path as ospath, mkdir
from ast import literal_eval

init()
del init

@lru_cache(4096)
def fg(color: int) -> str:
    """
    Returns the ANSI escape code for forground text color.

    Arguments:
        color (int): Color in RGB tuple, hex string, or integer format. Defaults to None.

    Return:
        str: ANSI fg text string.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.fg(0xFF0000) + "Red background" + WizardCLI.rst())
    """
    return f"\033[38;2;{(color >> 16) & 255};{(color >> 8) & 255};{color & 255}m"


@lru_cache(4096)
def bg(color: int) -> str:
    """
    Returns the ANSI escape code for background text color.

    Parameters:
        color (int): RGB color value as tuple, hex string, or integer. Defaults to None.

    Return:
        str: ANSI escape code for background color formatting

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.bg(0xFF0000) + "Red background" + WizardCLI.rst())
    """
    return f"\033[48;2;{(color>>16)&255};{(color>>8)&255};{color&255}m"


class Grid:
    __slots__ = ('__elapse', '__xmax', '__ymax', '__buffer', '__colors', '__t_ns', '__stop', '__lastfps')
    def __init__(self, fps: Optional[int] = 30, name: Optional[str] = "Grid") -> None:
        stdout.write(f"\033]0;{name}\007\033[2J\033[H")
        stdout.flush()
        self.__xmax, self.__ymax = get_terminal_size()
        self.__ymax   -= 1
        self.__buffer  = [[" "]  * self.__xmax for _ in range(self.__ymax)]
        self.__colors  = [[None] * self.__xmax for _ in range(self.__ymax)]
        self.__elapse  = 1_000_000_000 // fps if fps > 0 else 0
        self.__t_ns    = 0
        self.__stop    = False
        self.__lastfps = 0

    @property
    def xmax(self) -> int:
        return self.__xmax

    @property
    def ymax(self) -> int: 
        return self.__ymax

    @property
    def fps(self) -> int: 
        return 1_000_000_000 // self.__elapse if self.__elapse > 0 else 0

    @fps.setter
    def fps(self, value: int) -> None:
        self.__elapse = 1_000_000_000 // value if value > 0 else 0

    def add(self, text: str, x: Optional[int] = 0, y: Optional[int] = 0, foreground: Optional[int] = None, background: Optional[int] = None) -> None:
        #parser le code ansi
        if x >= self.__xmax or y >= self.__ymax: return
        ansi = ""
        if foreground is not None: ansi += fg(foreground)
        if background is not None: ansi += bg(background)
        lines = text.splitlines()
        for i, line in enumerate(lines):
            target_y = y + i
            if not (0 <= target_y < self.__ymax):
                continue
            limit = min(len(line), self.__xmax - x)
            if limit <= 0 or x < 0:
                continue
            for j in range(limit):
                self.__buffer[target_y][x+j] = line[j]
                self.__colors[target_y][x+j]  = ansi

    def stop(self, condition: bool = False) -> None:
        self.__stop = not condition

    def autocap(self) -> int:
        if self.__lastfps <= 0:
            if self.__elapse > 0:
                self.__elapse *= 2
            else:
                self.__elapse = 1_000_000_000
            return self.__elapse

        target_fps = 1_000_000_000 // self.__elapse if self.__elapse > 0 else 0

        if self.__lastfps < target_fps:
            new_fps = int(0.8 * self.__lastfps)
            if new_fps > 0:
                self.__elapse = 1_000_000_000 // new_fps

        return self.__elapse

    def display(self) -> None:
        out = ["\033[H"]
        last = None
        nx, ny = get_terminal_size()
        ny -= 1
        if (nx, ny) != (self.__xmax, self.__ymax):
            self.__xmax, self.__ymax = nx, ny
            self.__buffer = [[" "] * self.__xmax for _ in range(self.__ymax)]
            self.__colors = [[None] * self.__xmax for _ in range(self.__ymax)]
        for y in range(self.__ymax):
            r_c, r_l = self.__buffer[y], self.__colors[y]
            for x in range(self.__xmax):
                clr = r_l[x] or "\033[0m"
                if clr != last:
                    out.append(clr)
                    last = clr
                out.append(r_c[x])
                out.append("\033[0m")
            out.append("\n")
            self.__buffer[y] = [" "] * self.__xmax
            self.__colors[y] = [None] * self.__xmax
        stdout.write("".join(out))
        stdout.flush()

    def __iter__(self) -> 'Grid':
        self.__t_ns = perf_counter_ns()
        return self

    def __next__(self) -> int:
        if self.__stop:
            raise StopIteration
        out = ["\033[H"]
        last = None
        nx, ny = get_terminal_size()
        ny -= 1
        if (nx, ny) != (self.__xmax, self.__ymax):
            self.__xmax, self.__ymax = nx, ny
            self.__buffer = [[" "]  * self.__xmax for _ in range(self.__ymax)]
            self.__colors = [[None] * self.__xmax for _ in range(self.__ymax)]
        for y in range(self.__ymax):
            r_c, r_l = self.__buffer[y], self.__colors[y]
            for x in range(self.__xmax):
                clr = r_l[x] or "\033[0m"
                if clr != last:
                    out.append(clr)
                    last = clr
                out.append(r_c[x])
            out.append("\n")
            self.__buffer[y] = [" "]  * self.__xmax
            self.__colors[y] = [None] * self.__xmax
        stdout.write("".join(out))
        stdout.flush()
        n = perf_counter_ns()
        w = self.__elapse - n + self.__t_ns
        if w > 0:
            sleep(w / 1_000_000_000)
            n = self.__t_ns + self.__elapse
        r = n - self.__t_ns
        self.__t_ns = n
        self.__lastfps = 1_000_000_000 // r if r > 0 else 0
        return self.__lastfps


def compiling(path: str, width: Optional[int] = None, height: Optional[int] = None) -> str:
    try:
        img = Image.open(path)
    except FileNotFoundError:
        raise FileNotFoundError(f"Image file '{path}' not found.")

    orig_w, orig_h = img.size

    if width is not None and height is not None:
        tw, th2 = max(1, width), max(1, height) * 2
    elif width is not None:
        tw = max(1, width)
        th2 = max(1, round(width * orig_h / orig_w / 2)) * 2
    elif height is not None:
        th2 = max(1, height) * 2
        tw = max(1, round(height * orig_w / orig_h * 2))
    else:
        tw = 80
        th2 = max(1, round(80 * orig_h / orig_w / 2)) * 2

    if tw < orig_w and th2 < orig_h:
        resample = Image.Resampling.LANCZOS
    elif tw > orig_w and th2 > orig_h:
        resample = Image.Resampling.BICUBIC
    else:
        resample = Image.Resampling.BILINEAR

    img = img.resize((tw, th2), resample)
    if img.mode != "RGB":
        img = img.convert("RGB")

    output = f".shader/{tw}_{th2}_{path}.gcs"
    if not ospath.exists(".shader"):
        mkdir(".shader")

    if not ospath.exists(output):
        data        = list(img.getdata())
        ansi_res    = []
        lit_res     = []
        ansi_append = ansi_res.append
        lit_append  = lit_res.append
        last__fg    = last__bg = None
        x_size      = range(tw)
        
        for y in range(0, th2, 2):
            offset_top = y * tw
            offset_bot = offset_top + tw
            row = []
            rappend = row.append

            for x in x_size:
                fg = data[offset_top + x]
                bg = data[offset_bot + x]
                if fg == last__fg and bg == last__bg:
                    
                    rappend("\"\"")
                if fg == bg:
                    if bg == last__bg:
                        rappend("\" \"")
                    else:
                        rappend(f"\"\\033[48;2;{bg[0]};{bg[1]};{bg[2]}m\"")
                elif fg == last__fg:
                    rappend(f"\"\\033[48;2;{bg[0]};{bg[1]};{bg[2]}m\"")
                    last__bg = bg
                elif bg == last__bg:
                    rappend(f"\"\\033[38;2;{fg[0]};{fg[1]};{fg[2]}m\"")
                    last__fg = fg
                else:
                    rappend(f"\"\\033[48;2;{bg[0]};{bg[1]};{bg[2]};38;2;{fg[0]};{fg[1]};{fg[2]}m▀\"")
                    last__fg, last__bg = fg, bg

            last__fg = last__bg = None
            append("[" + ", ".join(row) + "]")

        with open(output, "w") as file:
            file.write("["+", ".join(res)+"]\n")