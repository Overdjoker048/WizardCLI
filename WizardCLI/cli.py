from os import chdir, getcwd, path as ospath
from typing import Any, Callable, Iterable, Literal, Optional, Union, get_args, get_origin
from inspect import Parameter, cleandoc, signature
from shlex import split as shlex_split
from functools import wraps
from sys import stdout
from types import NoneType, UnionType

_EMPTY = Parameter.empty
_VARIADIC = (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD)
_COLLECTIONS = (list, tuple, set, frozenset)
_OPTIONAL_ATTR = "__wizard_optional__"


class _UsageError(Exception):
    pass


def _type_name(tp: object) -> str:
    if tp is _EMPTY:
        return ""
    if isinstance(tp, type) and get_origin(tp) is None:
        return tp.__name__
    return repr(tp).replace("typing.", "")


def _is_number(token: str) -> bool:
    try:
        float(token)
    except ValueError:
        return False
    return True


class CLI:
    __slots__ = ("__cmd", "__alias", "__disabled", "__prompt", "user", "__path", "__strformat", "__running", "__blank")
    _TRUE: frozenset[str] = frozenset({"1", "true", "yes", "y", "on"})
    _FALSE: frozenset[str] = frozenset({"0", "false", "no", "n", "off"})

    def __init__(self,
            prompt:    str = "{} | {} ~>",
            user:      Optional[str] = "Python-Cli",
            formating: str = "{}"
            ) -> None:
        """This object allows the creation of the CLI.

        Arguments:
            prompt (str): Text displayed in terminal when entering commands. Defaults to "{} | {} ~>".
            user (str): Username displayed in prompt. Defaults to "Python-Cli".
            formating (str): Text format for the messages of the CLI. Defaults to "{}".

        Example of use:
            >>> import WizardCLI
            >>> cli = WizardCLI.CLI()
            >>> @cli.command()
            >>> def hello_world():
            ...    print("Hello World")
            >>> cli.run()
        """
        self.__cmd: dict[str, dict[str, Any]] = {}
        self.__alias: dict[str, str] = {}
        self.__disabled: set[str] = set()
        self.__prompt = prompt
        self.user = user
        self.__path = getcwd()
        self.__strformat = formating.format
        self.__running = False
        self.__blank = False
        self.command(alias=["?"])(self.help)
        self.command(alias=["cls"])(self.clear_host)
        self.command(alias=["exit"])(self.leave)
        self.command(name="change_directory", alias=["cd"])(defvalue("~")(self.change_directory))

    def allow(self, cmd: str, active: bool = True) -> None:
        """Enable or disable a command of the CLI (built-in or user defined).

        Built-in commands:
            - "help": Show available commands and their usage
            - "leave": Exit the CLI
            - "clear_host": Clear the terminal screen
            - "change_directory": Change current working directory
        Commands are enabled by default.

        Arguments:
            cmd (str): Name or alias of the command to enable/disable.
            active (bool, optional): True to enable the command, False to disable it. Defaults to True.

        Example:
            >>> cli = WizardCLI.CLI()
            >>> cli.allow("help", False)
            >>> cli.allow("help", True)
        """
        key = cmd.lower().replace(" ", "_")
        name = key if key in self.__cmd else self.__alias.get(key)
        if name is None:
            raise ValueError(f"Unknown command: {cmd}")
        if active:
            self.__disabled.discard(name)
        else:
            self.__disabled.add(name)

    def command(self,
            name: Optional[str] = None,
            doc: Optional[str] = None,
            alias: Iterable[str] = ()
            ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """The command decorator allows you to define a function as a command for the CLI.

        Parameters without default value are positional arguments, parameters with a bool
        default value are options (-name inverts the default value) and the others are
        parameters (--name VALUE or --name=VALUE).

        Arguments:
            name (str, optional): Name of the command. Defaults to function name.
            doc (str, optional): Documentation for the command. Defaults to function docstring.
            alias (Iterable[str]): Alternative names for the command. Defaults to ().

        Return:
            Callable: The decorated function, unchanged.

        Example of use:
            >>> import WizardCLI
            >>> cli = WizardCLI.CLI()
            >>> @cli.command()
            >>> def hello_world():
            ...    print("Hello World")
            >>> cli.run()
        """
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            cmd_name = (name or func.__name__).replace(" ", "_").lower()
            text = doc if doc is not None else func.__doc__
            text = cleandoc(text) if text else ""
            aliases = tuple(dict.fromkeys(a.lower() for a in alias))
            target, defaults = getattr(func, _OPTIONAL_ATTR, (func, {}))
            args: list[tuple[str, object, bool, object]] = []
            params: dict[str, tuple[str, object, object]] = {}
            options: dict[str, tuple[str, bool]] = {}
            split = -1
            for arg_name, arg_info in signature(target).parameters.items():
                if arg_info.kind in _VARIADIC:
                    continue
                tp, default = arg_info.annotation, arg_info.default
                if default is _EMPTY:
                    if arg_info.kind is Parameter.KEYWORD_ONLY and split < 0:
                        split = len(args)
                    if arg_name in defaults:
                        args.append((arg_name, tp, False, defaults[arg_name]))
                    else:
                        args.append((arg_name, tp, True, None))
                elif isinstance(default, bool) and (tp is _EMPTY or tp is bool):
                    options["-" + arg_name] = (arg_name, default)
                else:
                    params["--" + arg_name] = (arg_name, tp, default)
            data = {
                "function": target,
                "doc": text,
                "summary": text.partition("\n")[0],
                "args": args,
                "split": split if split >= 0 else len(args),
                "params": params,
                "options": options,
                "alias": aliases,
            }
            data["usage"] = self.__format(cmd_name, data)
            data["info"] = self.__info(data)
            old = self.__cmd.get(cmd_name)
            if old is not None:
                for a in old["alias"]:
                    if self.__alias.get(a) == cmd_name:
                        del self.__alias[a]
            self.__cmd[cmd_name] = data
            for a in aliases:
                self.__alias[a] = cmd_name
            return func
        return decorator

    def leave(self) -> None:
        "Close the terminal."
        self.__running = False

    def clear_host(self) -> None:
        "Reset the display of the terminal."
        stdout.write("\033[H\033[J")
        self.__blank = False

    def __format(self, name: str, cmd: dict[str, Any]) -> str:
        "Creates the usage line of a command."
        parts = [name]
        parts.extend(f"<{a[0]}>" if a[2] else f"[{a[0]}]" for a in cmd["args"])
        parts.extend(f"[{key} VALUE]" for key in cmd["params"])
        parts.extend(f"[{key}]" for key in cmd["options"])
        return " ".join(parts)

    def help(self, m: bool = False) -> None:
        "Displays info about terminal commands."
        cmds = [(n, self.__cmd[n]) for n in sorted(self.__cmd) if n not in self.__disabled]
        if not cmds:
            return
        if m:
            aliases = [", ".join(c["alias"]) for _, c in cmds]
            wa = max(map(len, aliases))
            wu = max(len(c["usage"]) for _, c in cmds)
            lines = [f"{a:<{wa}} -> {c['usage']:<{wu}} {c['summary']}" for a, (_, c) in zip(aliases, cmds)]
        else:
            wn = max(len(n) for n, _ in cmds)
            lines = [f"{n:<{wn}} {c['summary']}" for n, c in cmds]
        stdout.write(self.__strformat("\n".join(lines)) + "\n")

    def change_directory(self, path: str) -> None:
        "Allows you to change the location of the terminal in your files."
        target = ospath.abspath(ospath.join(self.__path, ospath.expanduser(path or "~")))
        try:
            chdir(target)
        except OSError:
            stdout.write(self.__strformat("The path is invalid.") + "\n")
            return
        self.__path = target

    def __decode(self, tp: object, value: str) -> object:
        "Format arguments in the types chosen when creating commands."
        if tp is _EMPTY or tp is str or tp is Any:
            return value
        if tp is bool:
            low = value.lower()
            if low in CLI._TRUE:
                return True
            if low in CLI._FALSE:
                return False
            raise ValueError(f"invalid boolean: {value}")
        if tp in _COLLECTIONS:
            return tp(part for part in value.split(",") if part)
        origin = get_origin(tp)
        if origin is Union or origin is UnionType:
            members = get_args(tp)
            if NoneType in members and value.lower() == "none":
                return None
            for member in members:
                if member is NoneType:
                    continue
                try:
                    return self.__decode(member, value)
                except (TypeError, ValueError):
                    pass
            raise ValueError(f"invalid value: {value}")
        if origin is Literal:
            choices = get_args(tp)
            for choice in choices:
                if str(choice) == value:
                    return choice
            raise ValueError(f"expected one of {', '.join(map(str, choices))}, got: {value}")
        if origin in _COLLECTIONS:
            items = get_args(tp)
            parts = [part for part in value.split(",") if part]
            if origin is tuple and len(items) > 1 and items[-1] is not Ellipsis:
                if len(parts) != len(items):
                    raise ValueError(f"expected {len(items)} values, got {len(parts)}")
                return tuple(self.__decode(item, part) for item, part in zip(items, parts))
            item = items[0] if items else str
            return origin(self.__decode(item, part) for part in parts)
        if callable(tp):
            return tp(value)
        return value

    def __convert(self, name: str, tp: object, value: str) -> object:
        "Decodes a value and reports the argument concerned on error."
        try:
            return self.__decode(tp, value)
        except (TypeError, ValueError) as e:
            raise _UsageError(f"Invalid value for {name}: {e}") from None

    def __info(self, data: dict[str, Any]) -> str:
        "Creates the information message for the commands to add in the cli."
        lines = []
        if data["doc"]:
            lines.append(f"Documentation: {data['doc']}")
        if data["args"]:
            lines.append("Argument(s):")
            for name, tp, required, default in data["args"]:
                tpe = _type_name(tp)
                line = f"    {name}: {tpe}" if tpe else f"    {name}"
                lines.append(line if required else f"{line} = {default}")
        if data["params"]:
            lines.append("Parameter(s):")
            for key, (_, tp, default) in data["params"].items():
                tpe = _type_name(tp)
                lines.append(f"    {key}: {tpe} = {default}" if tpe else f"    {key} = {default}")
        if data["options"]:
            lines.append(f"Option(s): {' '.join(data['options'])}")
        if data["alias"]:
            lines.append(f"Alias: {', '.join(data['alias'])}")
        lines.append(f"Usage: {data['usage']}")
        return "\n".join(lines)

    def exec(self, cmd: dict[str, Any], entry: list[str]) -> None:
        "Runs commands entered by the user."
        args = cmd["args"]
        n_args = len(args)
        values: list[object] = []
        kwargs: dict[str, object] = {}
        index, size = 1, len(entry)
        while index < size:
            arg = entry[index]
            if arg.startswith("--") and len(arg) > 2:
                key, eq, raw = arg.partition("=")
                spec = cmd["params"].get(key)
                if spec is None:
                    raise _UsageError(f"Unknown parameter: {key}")
                if not eq:
                    index += 1
                    if index >= size:
                        raise _UsageError(f"Missing value for parameter: {key}")
                    raw = entry[index]
                kwargs[spec[0]] = self.__convert(key, spec[1], raw)
            elif arg == "-?":
                stdout.write(self.__strformat(cmd["info"]) + "\n")
                return
            elif len(arg) > 1 and arg[0] == "-" and not (len(values) < n_args and _is_number(arg)):
                spec = cmd["options"].get(arg)
                if spec is None:
                    raise _UsageError(f"Unknown option: {arg}")
                kwargs[spec[0]] = not spec[1]
            else:
                pos = len(values)
                if pos >= n_args:
                    raise _UsageError("Too many arguments provided.")
                values.append(self.__convert(args[pos][0], args[pos][1], arg))
            index += 1
        if len(values) < n_args:
            missing = [a[0] for a in args[len(values):] if a[2]]
            if missing:
                raise _UsageError(f"Missing argument(s): {', '.join(missing)}")
            values.extend(a[3] for a in args[len(values):])
        split = cmd["split"]
        if split < n_args:
            for a, v in zip(args[split:], values[split:]):
                kwargs[a[0]] = v
            del values[split:]
        cmd["function"](*values, **kwargs)

    def run(self) -> None:
        "This method of the CLI object allows you to launch the CLI after you have created all your commands."
        commands, aliases, disabled = self.__cmd, self.__alias, self.__disabled
        self.__running = True
        self.__blank = False
        while self.__running:
            if self.__blank:
                stdout.write("\n")
            self.__blank = True
            try:
                line = input(self.__prompt.format(self.user, self.__path))
            except (KeyboardInterrupt, EOFError):
                stdout.write("\n")
                break
            try:
                entry = shlex_split(line)
                if not entry:
                    self.__blank = False
                    continue
                key = entry[0].lower()
                name = key if key in commands else aliases.get(key)
                if name is None:
                    stdout.write(self.__strformat(f"{entry[0]} doesn't exist.\nDo help to get the list of existing commands.") + "\n")
                    continue
                if name in disabled:
                    stdout.write(self.__strformat(f"Command disabled: {entry[0]}") + "\n")
                    continue
                self.exec(commands[name], entry)
            except _UsageError as e:
                stdout.write(self.__strformat(str(e)) + "\n")
            except KeyboardInterrupt:
                stdout.write("\n")
            except ValueError as e:
                stdout.write(self.__strformat(f"Invalid syntax: {e}") + "\n")
            except Exception as e:
                stdout.write(self.__strformat(f"An unexpected error occurred: {e}") + "\n")
        self.__running = False


def defvalue(*values: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Make the arguments without default value optional.

    The values are given in the order of these arguments; arguments without
    value in the decorator receive None.

    Example of use:
        >>> import WizardCLI
        >>> cli = WizardCLI.CLI()
        >>> @cli.command()
        >>> @WizardCLI.defvalue("World")
        >>> def hello_world(name):
        ...     print("Hello", name)
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        function_signature = signature(func)
        fill: list[tuple[str, bool, object]] = []
        for parameter_name, parameter in function_signature.parameters.items():
            if parameter.kind in _VARIADIC or parameter.default is not _EMPTY:
                continue
            idx = len(fill)
            fill.append((parameter_name, parameter.kind is Parameter.POSITIONAL_ONLY, values[idx] if idx < len(values) else None))

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            given = function_signature.bind_partial(*args, **kwargs).arguments
            positional_args = list(args)
            for parameter_name, positional_only, value in fill:
                if parameter_name in given:
                    continue
                if positional_only:
                    positional_args.append(value)
                else:
                    kwargs[parameter_name] = value
            return func(*positional_args, **kwargs)

        setattr(wrapper, _OPTIONAL_ATTR, (func, {name: value for name, _, value in fill}))
        return wrapper
    return decorator
