"""
Python Command Line Interface
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Basic librairy for create CLI in Python.

:copyright: Copyright (c) 2023-2026 Overdjoker048
:license: MIT, see LICENSE for more details.

Create basic Python CLI:
    >>> import WizardCLI
    >>> cli = WizardCLI.CLI()
    >>> @cli.command()
    >>> def hello_world():
    ...     print("Hello World")
    >>> cli.run()
"""
from .tools import exectime, gram, Benchmark, single_core
from .cli import CLI, defvalue
from .file import File
from colorama import just_fix_windows_console
from .styles import (
    rst, bld, itl, und, rev, dim,
    strk, gradiant, title, fg, bg
)

just_fix_windows_console()
del just_fix_windows_console

__encoding__ = 'UTF-8'
__author__ = 'Overdjoker048'
__version__ = '1.6.1'
__all__ = (
    "CLI", "File", "defvalue",
    "exectime", "gram", "Benchmark", "single_core",
    "fg", "bg", "rst", "bld", "itl", "und", "rev", "strk", "dim",
    "title", "gradiant"
)
