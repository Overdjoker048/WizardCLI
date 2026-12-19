# WizardCLI
![Python Version](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Version](https://img.shields.io/badge/Version-1.6.1-yellow)

A simple and efficient library for creating interactive command-line applications in Python.

## Features

- **Easy command creation**: turn any function into a command with a decorator
- **Typed arguments**: values are converted from the type hints (`int`, `float`, `bool`, `Optional`, `Literal`, `list[int]`, `tuple[int, str]`...)
- **Automatic documentation**: `help`, `help -m` and `<command> -?` are generated from your functions
- **Command management**: aliases, enable or disable any command at runtime
- **File handling**: memory-mapped file editable like a string
- **Development tools**: single-core benchmark, execution time measurement, memory usage tracking
- **Text effects**: RGB/HEX colors, gradients, bold, italic, underline, reverse, dim, strikethrough

## Installation

```bash
pip install -r requirements.txt
```

Requirements: Python 3.10+, `colorama` 0.4.6+, `Pympler` 1.1+.

## Project structure

| File | Content |
|------|---------|
| `WizardCLI/cli.py` | `CLI`, `defvalue` |
| `WizardCLI/file.py` | `File` |
| `WizardCLI/tools.py` | `Benchmark`, `gram`, `exectime`, `single_core` |
| `WizardCLI/styles.py` | `gradiant`, `rst`, `bld`, `itl`, `und`, `rev`, `strk`, `dim`, `title`, `fg`, `bg` |

## Quick example

```python
import WizardCLI

# {} = user, {} = current directory; formating = format of the CLI messages
cli = WizardCLI.CLI(
    prompt="[{}]@[{}]\\>",
    user="MyApp",
    formating="\033[38;2;255;0;0m{}\033[0m"
)

@cli.command(alias=["hi"])
def hello(name: str = "World") -> None:
    """Says hello to someone."""
    print(f"Hello {name}!")

cli.run()
```

```
[MyApp]@[/home/user]\>hello --name Bob
Hello Bob!

[MyApp]@[/home/user]\>
```

## Commands

The parameters of the function define the syntax of the command:

| Parameter | Syntax | Example |
|-----------|--------|---------|
| No default value | positional argument | `def f(a: int)` → `f 5` |
| `bool` default value | option, inverts the default | `def f(v: bool = False)` → `f -v` |
| Other default value | parameter | `def f(n: int = 1)` → `f --n 3` or `f --n=3` |

```python
from typing import Literal, Optional
import WizardCLI

cli = WizardCLI.CLI()

@cli.command(alias=["cp"])
def copy(src: str, dst: str, force: bool = False,
        mode: Literal["fast", "safe"] = "safe", limit: Optional[int] = None) -> None:
    """Copy a file."""
    print(src, dst, force, mode, limit)

@cli.command()
@WizardCLI.defvalue("World")
def greet(name: str) -> None:
    """Positional argument made optional with a default value."""
    print("Hello", name)

cli.run()
```

```
copy a.txt b.txt -force --mode=fast --limit 10
cp a.txt b.txt
greet
greet Alice
copy -?
```

Built-in commands (each one can be disabled with `cli.allow(name, False)`):

| Command | Alias | Description |
|---------|-------|-------------|
| `help [-m]` | `?` | List the commands (`-m` shows aliases and usage) |
| `clear_host` | `cls` | Clear the terminal |
| `change_directory [path]` | `cd` | Change the current directory (home by default) |
| `leave` | `exit` | Close the CLI |

```python
cli.allow("leave", False)  # disable a command (name or alias)
cli.allow("exit", True)  # enable it again
```

## File

```python
from WizardCLI import File

with File("notes.txt") as f:  # created if it doesn't exist
    f + "Hello"  # append
    f.insert(0, ">> ")  # insert at an index (negative index allowed)
    f.drop("Hello")  # remove the first occurrence
    f - 1  # remove the last byte(s)
    print(str(f), len(f), f.ext, f.perm)
```

## Development tools

### Benchmark

Every function is tested in the calling thread, pinned on a single CPU core (Linux), with the garbage collector disabled during the timed runs. The first added function is the reference.

```python
from WizardCLI import Benchmark

bench = Benchmark(10_000, repeat=100)  # core=N to choose the CPU core
bench.add(lambda n: [i for i in range(n)], alias="comprehension")
bench.add(lambda n: list(range(n)), alias="list")
bench.run()
```

Displayed metrics: mean time, min time, peak memory during the call and size of the returned value.

### Other tools

```python
import WizardCLI

@WizardCLI.exectime(repeat=5)
def work() -> int:
    return sum(range(1_000_000))

avg_ns, result = work()  # average time in ns and result of the function

total, details = WizardCLI.gram()  # memory used by the global variables

with WizardCLI.single_core() as core:  # pin any code on a single core
    work()
```

## Styles

```python
import WizardCLI

print(WizardCLI.fg(0xFF0000) + "Red text" + WizardCLI.rst())
print(WizardCLI.bg("#0000FF") + "Blue background" + WizardCLI.rst())
print(WizardCLI.bld() + WizardCLI.und() + "Bold and underlined" + WizardCLI.rst())
print(WizardCLI.gradiant("Gradient text", 0xFF0000, (0, 0, 255)))
WizardCLI.title("My terminal")
```

Colors are accepted as `0xRRGGBB`, `"#RRGGBB"` or `(r, g, b)`.

## License
This project is licensed under the MIT License - see the LICENSE file for details.
