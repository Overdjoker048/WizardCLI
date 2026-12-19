import os
import tracemalloc
from contextlib import contextmanager
from functools import wraps
from gc import collect, disable as gc_disable, enable as gc_enable, isenabled as gc_isenabled
from sys import _getframe, getswitchinterval, setswitchinterval, stdout
from time import perf_counter_ns
from typing import Callable, Iterator, Optional, ParamSpec, TypeVar

from pympler.asizeof import asizeof

P = ParamSpec("P")
R = TypeVar("R")

_GREEN, _RED, _YELLOW, _RESET = "\033[92m", "\033[91m", "\033[93m", "\033[0m"

class Benchmark:
    __slots__ = ('__funcs', '__repeat', '__args', '__kwargs', '__core')

    def __init__(self, *args: object, repeat: int = 1, core: Optional[int] = None, **kwargs: object) -> None:
        """
        This object allows benchmarking of multiple functions.
        Every function runs in the calling thread, pinned on a single CPU core.
        It measures execution time (in nanoseconds), peak memory allocated during the call
        and size of the returned value (in bytes) for each registered function, using the same
        arguments and comparing them to a reference (the first added function).

        Arguments:
            *args: Positional arguments passed to all tested functions.
            repeat (int, optional): Number of timed runs of each function. Defaults to 1.
            core (int, optional): CPU core used for the tests. Defaults to the first allowed core.
            **kwargs: Keyword arguments passed to all tested functions.

        Example of use:
            >>> bench = Benchmark(1000, repeat=100)
            >>> bench.add(lambda x: [i for i in range(x)], alias="list")
            >>> bench.add(lambda x: list(range(x)), alias="range")
            >>> bench.run()
        """
        if repeat < 1:
            raise ValueError("repeat must be at least 1.")
        self.__funcs: list[tuple[Callable[..., object], str]] = []
        self.__repeat = repeat
        self.__args = args
        self.__kwargs = kwargs
        self.__core = core

    def add(self, func: Callable[..., object], alias: Optional[str] = None) -> None:
        """Add a function to the benchmark comparison."""
        self.__funcs.append((func, alias or getattr(func, "__name__", repr(func))))

    def __memory(self, func: Callable[..., object]) -> tuple[int, int]:
        args, kwargs = self.__args, self.__kwargs
        tracing = tracemalloc.is_tracing()
        if not tracing:
            tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            base = tracemalloc.get_traced_memory()[0]
            out = func(*args, **kwargs)
            peak = tracemalloc.get_traced_memory()[1] - base
        finally:
            if not tracing:
                tracemalloc.stop()
        return max(0, peak), asizeof(out)

    def __timings(self, func: Callable[..., object]) -> list[int]:
        args, kwargs = self.__args, self.__kwargs
        clock = perf_counter_ns
        times = [0] * self.__repeat
        last = res = None
        collect()
        gc_was_enabled = gc_isenabled()
        gc_disable()
        try:
            for i in range(self.__repeat):
                start = clock()
                res = func(*args, **kwargs)
                end = clock()
                last = res
                res = None
                times[i] = end - start
        finally:
            del last
            if gc_was_enabled:
                gc_enable()
        return times

    def run(self) -> None:
        """Execute the benchmark comparison and display the results."""
        if not self.__funcs:
            stdout.write("Aucune fonction à tester.\n")
            return

        means, mins, peaks, sizes = [], [], [], []
        with single_core(self.__core) as core:
            for func, _ in self.__funcs:
                peak, size = self.__memory(func)
                times = self.__timings(func)
                means.append(sum(times) / len(times))
                mins.append(min(times))
                peaks.append(peak)
                sizes.append(size)

        def cells(values: list[float]) -> list[tuple[str, str]]:
            best, worst, ref = min(values), max(values), values[0]
            row = []
            for i, val in enumerate(values):
                color = _GREEN if val == best else _RED if val == worst else _YELLOW
                text = f"{val:.0f}"
                if i and ref:
                    diff = (ref - val) / ref * 100
                    text = f"{text} ({'+' if diff > 0 else ''}{diff:.2f}%)"
                row.append((text, color))
            return row

        rows = [
            ("Metric", [(name, "") for _, name in self.__funcs]),
            ("Mean time (ns)", cells(means)),
            ("Min time (ns)", cells(mins)),
            ("Peak memory (bytes)", cells(peaks)),
            ("Result size (bytes)", cells(sizes)),
        ]
        widths = [max(len(row[1][i][0]) for row in rows) for i in range(len(self.__funcs))]
        title_parts = [" Benchmark"]
        if self.__args or self.__kwargs:
            params = [*map(str, self.__args), *(f"{k}={v}" for k, v in self.__kwargs.items())]
            title_parts.append(f"| Paramètres : {', '.join(params)}")
        if self.__repeat > 1:
            title_parts.append(f"| Répétitions : {self.__repeat}")
        title_parts.append(f"| Cœur : {core if core is not None else 'non fixé'}")
        title = " ".join(title_parts)
        total_width = max(21 + sum(w + 1 for w in widths), len(title) + 1)
        separator = "-" * total_width

        out = [separator, f"{title:^{total_width}}", separator]
        for label, row in rows:
            parts = [f"{label:<20}|"]
            for (text, color), width in zip(row, widths):
                parts.append(f"{color}{text}{_RESET if color else ''}{' ' * (width - len(text))}|")
            out.append("".join(parts))
        out.append(separator)
        stdout.write("\n".join(out) + "\n")

def gram() -> tuple[int, dict[str, tuple[type, int]]]:
    """
    Display memory usage of the global variables of the caller.

    Return:
        tuple: A tuple containing:
            - int: The total memory usage in bytes.
            - dict: A dictionary with variable names as keys and a tuple of (type, size in bytes) as values.

    Example of use:
        >>> import WizardCLI
        >>> total_memory, memory = WizardCLI.gram()
        >>> print(memory)
        >>> print("Total memory usage:", total_memory, "bytes")
    """
    memory: dict[str, tuple[type, int]] = {}
    total = 0
    for name, value in list(_getframe(1).f_globals.items()):
        size = asizeof(value)
        memory[name] = (type(value), size)
        total += size
    return total, memory

def exectime(repeat: int = 1) -> Callable[[Callable[P, R]], Callable[P, tuple[float, R]]]:
    """Decorator to measure function execution time in nanoseconds.

    Argument:
        repeat (int): Number of times to repeat the function. Defaults to 1.

    Return:
        Callable: Wrapped function returning (average time in ns, result of the last call).

    Example of use:
        >>> import WizardCLI
        >>> @WizardCLI.exectime(repeat=5)
        >>> def hello_world():
        ...    print("Hello World")
    """
    if repeat < 1:
        raise ValueError("repeat must be at least 1.")

    def decorator(func: Callable[P, R]) -> Callable[P, tuple[float, R]]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> tuple[float, R]:
            clock = perf_counter_ns
            total = 0
            for _ in range(repeat):
                start = clock()
                result = func(*args, **kwargs)
                total += clock() - start
            return total / repeat, result
        return wrapper
    return decorator


@contextmanager
def single_core(core: Optional[int] = None) -> Iterator[Optional[int]]:
    """Pin the calling thread (and the threads it creates) on a single CPU core.

    Arguments:
        core (int, optional): Index of the core. Defaults to the first core allowed for the process.

    Return:
        Iterator[Optional[int]]: The core used, or None if the platform doesn't support CPU affinity.

    Example of use:
        >>> import WizardCLI
        >>> with WizardCLI.single_core() as core:
        ...     heavy_function()
    """
    set_affinity = getattr(os, "sched_setaffinity", None)
    if set_affinity is None:
        yield None
        return
    previous = os.sched_getaffinity(0)
    target = min(previous) if core is None else core
    if target not in previous:
        raise ValueError(f"Core {target} is not available, allowed cores: {sorted(previous)}")
    set_affinity(0, {target})
    interval = getswitchinterval()
    setswitchinterval(1.0)
    try:
        yield target
    finally:
        setswitchinterval(interval)
        set_affinity(0, previous)
