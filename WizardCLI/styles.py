from re import compile as recompile
from sys import stdout
from typing import Optional, Union

Color = Union[int, str, tuple[int, int, int]]

_ANSI = recompile(r"(\x1b\[[0-9;]*m)")
_RESET = "\033[0m"

def _rgb(color: Color) -> tuple[int, int, int]:
    if isinstance(color, bool):
        raise TypeError(f"Invalid color: {color!r}")
    if isinstance(color, str):
        try:
            color = int(color.lstrip("#"), 16)
        except ValueError:
            raise ValueError(f"Invalid color: {color!r}") from None
    if isinstance(color, int):
        if not 0 <= color <= 0xFFFFFF:
            raise ValueError(f"Invalid color: {color:#x}")
        return (color >> 16) & 255, (color >> 8) & 255, color & 255
    r, g, b = color
    if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
        raise ValueError(f"Invalid color: {color}")
    return r, g, b

def gradiant(
    text: str,
    start: Color,
    end: Color,
    sep: Optional[str] = ""
) -> str:
    """Create text with color gradient effect while preserving existing styles.

    Arguments:
        text (str): Text to apply gradient to.
        start (int | str | tuple): Starting color in hex or RGB tuple.
        end (int | str | tuple): Ending color in hex or RGB tuple.
        sep (str, optional): Separator excluded from the gradient (kept uncolored).

    Return:
        str: Text with color gradient applied, preserving styles.
    """
    sr, sg, sb = _rgb(start)
    er, eg, eb = _rgb(end)
    dr, dg, db = er - sr, eg - sg, eb - sb
    parts = _ANSI.split(text)
    if sep:
        chunks = [p.split(sep) if i % 2 == 0 else p for i, p in enumerate(parts)]
        total = sum(len(c) for i, p in enumerate(chunks) if i % 2 == 0 for c in p)
    else:
        chunks = [[p] if i % 2 == 0 else p for i, p in enumerate(parts)]
        total = sum(len(p) for p in parts[::2])
    denom = max(1, total - 1)
    out: list[str] = []
    append = out.append
    idx = 0
    previous = None
    for i, part in enumerate(chunks):
        if i % 2:
            append(part)
            previous = None
            continue
        for j, chunk in enumerate(part):
            if j:
                append(sep)
            for ch in chunk:
                color = (sr + round(dr * idx / denom), sg + round(dg * idx / denom), sb + round(db * idx / denom))
                if color != previous:
                    append(f"\033[38;2;{color[0]};{color[1]};{color[2]}m")
                    previous = color
                append(ch)
                idx += 1
    append(_RESET)
    return "".join(out)

def rst() -> str:
    """Returns the ANSI escape code to reset text formatting to default.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.rst() + "Default text")
    """
    return _RESET

def bld() -> str:
    """Returns the ANSI escape code for bold text formatting.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.bld() + "Bold text" + WizardCLI.rst())
    """
    return "\033[1m"

def itl() -> str:
    """Returns the ANSI escape code for italic text formatting (not supported by all terminals).

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.itl() + "Italic text" + WizardCLI.rst())
    """
    return "\033[3m"

def und() -> str:
    """Returns the ANSI escape code for underlined text formatting.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.und() + "Underlined text" + WizardCLI.rst())
    """
    return "\033[4m"

def rev() -> str:
    """Returns the ANSI escape code that swaps foreground and background colors.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.rev() + "Reversed text" + WizardCLI.rst())
    """
    return "\033[7m"

def strk() -> str:
    """Returns the ANSI escape code for strikethrough text formatting (not supported by all terminals).

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.strk() + "Strikethrough text" + WizardCLI.rst())
    """
    return "\033[9m"

def dim() -> str:
    """Returns the ANSI escape code for dimmed text formatting (not supported by all terminals).

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.dim() + "Dim text" + WizardCLI.rst())
    """
    return "\033[2m"

def title(name: str) -> None:
    """Renames the terminal window (not supported by all terminals).

    Argument:
        name (str): The desired name for the terminal.

    Example of use:
        >>> import WizardCLI
        >>> WizardCLI.title("Python")
    """
    stdout.write(f"\033]0;{name}\007")
    stdout.flush()

def fg(color: Color) -> str:
    """Returns the ANSI escape code for the text color.

    Argument:
        color (int | str | tuple): Color in hex (0xRRGGBB or "#RRGGBB") or RGB tuple.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.fg(0xFF0000) + "Red text" + WizardCLI.rst())
    """
    r, g, b = _rgb(color)
    return f"\033[38;2;{r};{g};{b}m"

def bg(color: Color) -> str:
    """Returns the ANSI escape code for the background color.

    Argument:
        color (int | str | tuple): Color in hex (0xRRGGBB or "#RRGGBB") or RGB tuple.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.bg((0, 0, 255)) + "Blue background" + WizardCLI.rst())
    """
    r, g, b = _rgb(color)
    return f"\033[48;2;{r};{g};{b}m"
