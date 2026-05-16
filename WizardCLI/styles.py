from typing import Optional
from re import compile as recompile, split, sub
from sys import stdout


def gradiant(
    text: str,
    start: int,
    end: int,
    sep: Optional[str] = ""
) -> str:
    """Create text with color gradient effect while preserving existing styles.

    Arguments:
        text (str): Text to apply gradient to.
        start (int): Starting color in RGB tuple or hex format.
        end (int): Ending color in RGB tuple or hex format.
        sep (str, optional): Separator for splitting text into segments.

    Return:
        str: Text with color gradient applied, preserving styles.
    """
    ANSI_PATTERN = recompile(r"\x1b\[[0-9;]*m")
    start_rgb = ((start >> 16) & 255, (start >> 8) & 255, start & 255)
    end_rgb = ((end >> 16) & 255, (end >> 8) & 255, end & 255)

    def apply_gradient(segment: str, start_offset: float = 0.0, global_len: Optional[int] = None, global_pos: int = 0) -> str:
        parts = split(r"(\x1b\[[0-9;]*m)", segment)
        clean_len = sum(len(p) for i, p in enumerate(parts) if i % 2 == 0)
        denom = max(1, (global_len if global_len is not None else clean_len) - 1)

        out = []
        visible_idx = 0
        for i, p in enumerate(parts):
            if i % 2 == 1:
                out.append(p)
            else:
                for ch in p:
                    idx = global_pos + visible_idx
                    if idx == denom:
                        out.append(f"\033[38;2;{end_rgb[0]};{end_rgb[1]};{end_rgb[2]}m{ch}")
                    else:
                        f = (idx / denom) + start_offset
                        out.append(f"\033[38;2;{int(start_rgb[0] + (end_rgb[0] - start_rgb[0]) * f)};{int(start_rgb[1] + (end_rgb[1] - start_rgb[1]) * f)};{int(start_rgb[2] + (end_rgb[2] - start_rgb[2]) * f)}m{ch}")
                    visible_idx += 1
        return "".join(out)

    if sep:
        segments = text.split(sep)
        total_len = sum(len(sub(ANSI_PATTERN, "", seg)) for seg in segments)
        pos = 0
        colored_segments = []
        for seg in segments:
            colored_segments.append(apply_gradient(seg, 0.0, global_len=total_len, global_pos=pos))
            pos += len(sub(ANSI_PATTERN, "", seg))
        return sep.join(colored_segments) + "\033[0m"
    else:
        return apply_gradient(text) + "\033[0m"


def rst() -> str:
    """Returns the ANSI escape code to reset text formatting to default.

    This function is used to reset any applied text formatting, such as colors, bold, italic, underline, etc., back to the terminal's default state.

    Return:
        str: ANSI escape code to reset text formatting.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.rst() + "Default text")
    """
    return "\033[0m"


def bld() -> str:
    """Returns the ANSI escape code for bold text formatting.

    This function is used to apply bold styling to text in the terminal.

    Return:
        str: ANSI escape code for bold text.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.bld() + "Bold text" + WizardCLI.rst())
    """
    return "\033[1m"


def itl() -> str:
    """Returns the ANSI escape code for italic text formatting.

    This function is used to apply italic styling to text in the terminal. Note that not all terminals support italic text.

    Return:
        str: ANSI escape code for italic text.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.itl() + "Italic text" + WizardCLI.rst())
    """
    return "\033[3m"


def und() -> str:
    """Returns the ANSI escape code for underlined text formatting.

    This function is used to underline text in the terminal.

    Return:
        str: ANSI escape code for underlined text.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.und() + "Underlined text" + WizardCLI.rst())
    """
    return "\033[4m"


def rev() -> str:
    """Returns the ANSI escape code for reversed text color formatting.

    This function is used to swap the foreground and background colors of text in the terminal.

    Return:
        str: ANSI escape code for reversed text color.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.rev() + "Reversed text" + WizardCLI.rst())
    """
    return "\033[7m"


def strk() -> str:
    """Returns the ANSI escape code for strikethrough text formatting.

    This function is used to apply a strikethrough effect to text in the terminal. Note that not all terminals support strikethrough text.

    Return:
        str: ANSI escape code for strikethrough text.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.strk() + "Strikethrough text" + WizardCLI.rst())
    """
    return "\033[9m"


def dim() -> str:
    """Returns the ANSI escape code for dimmed text formatting.

    This function is used to apply a dim or faint effect to text in the terminal. Note that not all terminals support dimmed text.

    Return:
        str: ANSI escape code for dimmed text.

    Example of use:
        >>> import WizardCLI
        >>> print(WizardCLI.dim() + "Dim text" + WizardCLI.rst())
    """
    return "\033[2m"


def title(name: str) -> None:
    """Returns the ANSI escape code for renaming the terminal.

    This function allows you to assign a name to the terminal. Note that not all terminals support naming.

    Argument:
        name (str): The desired name for the terminal.

    Return:
        str: ANSI escape code for renaming the terminal.

    Example usage:
        >>> import WizardCLI
        >>> WizardCLI.title("Python")
    """
    stdout.write(f"\033]0;{name}\007")
    stdout.flush()
