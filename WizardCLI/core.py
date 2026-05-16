from os import path as ospath, name, kill, getpid, stat
from typing import Union, Optional
from inspect import Signature, signature
from shlex import split as splitS
from functools import wraps
from mmap import mmap, ACCESS_WRITE
from sys import stdout

class CLI:
    __slots__ = ('__cmd', '__prompt', 'user', '__path', '__strformat', '__allow_cmd')
    def __init__(self,
                 prompt:    Optional[str] = "[{}]@[{}]\\>",
                 user:      Optional[str] = "Python-Cli",
                 formating: Optional[str] = "{}"
                 ) -> None:
        """This object allows the creation of the CLI.

        Arguments:
            prompt (str): Text displayed in terminal when entering commands. Defaults to "[{}]@[{}]\\>".
            user (str): Username displayed in prompt. Defaults to "Python-Cli".
            formating (str): Text format for the prompt. Defaults to "".

        Example of use:
            >>> import WizardCLI
            >>> cli = WizardCLI.CLI()
            >>> @cli.command()
            >>> def hello_world():
            ...    print("Hello World")
            >>> cli.run()
        """

        self.__cmd       = {}
        self.__prompt    = prompt
        self.user        = user
        self.__path      = ospath.dirname(__file__)
        self.__strformat = formating.format
        self.__allow_cmd = {
            "help": True,
            "leave": True,
            "clear_host": True,
            "change_directory": True
        }
        if self.__allow_cmd["help"]:
            self.command(alias=["?"], doc=self.help.__doc__)(self.help)
        if self.__allow_cmd["clear-host"]:
            self.command(alias=["cls" if name == 'nt' else "clear"], name="clear-host", doc=self.clear_host.__doc__)(self.clear_host)
        if self.__allow_cmd["leave"]:
            self.command(alias=["exit"], doc=self.leave.__doc__)(self.leave)
        if self.__allow_cmd["change_directory"]:
            @self.command(alias=["cd"], doc=self.change_directory.__doc__)
            @optional(self.__path)
            def change_directory(path) -> None:
                self.change_directory(path)

    def allow(self, cmd: str, active: bool = True) -> None:
        """Enable or disable built-in CLI commands.

        Available commands that can be controlled:
            - "help": Show available commands and their usage
            - "leave": Exit the CLI
            - "clear_host": Clear the terminal screen
            - "change_directory": Change current working directory
        Default commandes are enable.

        Arguments:
            cmd (str): Name of the command to enable/disable.
            active (bool, optional): True to enable the command, False to disable it. Defaults to True.

        Example:
            >>> cli = WizardCLI.CLI()
            >>> cli.allow("help", False)  # Disable help command
            >>> cli.allow("leave", False) # Disable ability to exit
            >>> cli.allow("clear_host", False) # Disable screen clearing
            >>> cli.allow("change_directory", False) # Disable cd command

            # Re-enable a command
            >>> cli.allow("help", True)
        """
        if cmd in self.__allow_cmd:
            self.__allow_cmd[cmd] = active

    def command(self,
                name: Optional[str] = None,
                doc: Optional[str] = None,
                alias : list = []
                ) -> callable:
        """The command decorator allows you to define a function as a command for the CLI.

        Arguments:
            name (str, optional): Name of the command. Defaults to function name.
            doc (str, optional): Documentation for the command. Defaults to function docstring.
            alias (list): List of alternative names for the command. Defaults to [].

        Return:
            Callable: Decorated function that becomes a CLI command.

        Example of use:
            >>> import WizardCLI
            >>> cli = WizardCLI.CLI()
            >>> @cli.command()
            >>> def hello_world():
            ...    print("Hello World")
            >>> cli.run()
        """
        def decorator(func: callable) -> callable:
            def wrapper(name: str, doc: str, alias: list) -> None:
                if doc is None:
                    doc = ""
                data = {"function": func}
                args_info = signature(func).parameters.items()
                args, options, params = [], [], {}
                for arg_name, arg_info in args_info:
                    if arg_info.default == Signature.empty:
                        args.append((f"[{arg_name}]", arg_info.annotation))
                    elif arg_info.default is True:
                        options.append(f"-{arg_name}")
                    else:
                        params[f"--{arg_name}"] = (arg_info.annotation, arg_info.default)
                if doc != "":
                    data["doc"] = doc
                if args != []:
                    data["args"] = args
                if options != []:
                    data["options"] = options
                if params != {}:
                    data["params"] = params
                if alias != []:
                    data["alias"] = [i.lower() for i in alias]
                name = name.replace(" ", "_").lower()
                data["info"] = self.__info(name, data)
                self.__cmd[name] = data
                self.__cmd.update({i.lower(): name for i in alias})
            return wrapper(name=name if name else func.__name__, doc=doc if doc else func.__doc__, alias=alias)
        return decorator

    def leave(self) -> None:
        "Close the terminal."
        kill(getpid(), 9)

    def clear_host(self) -> None:
        "Reset the display of the terminal."
        stdout.write("\033[H\033[J")

    def __format(self, name: str, cmd: dict) -> dict:
        "Format data of command."
        data = {}
        for i in [("alias", []), ("doc", ""), ("args", []), ["params", {}], ["options", []]]:
            data[i[0]] = cmd.get(i[0], i[1])
        local = ", ".join(data["alias"])
        data["la"] = local, len(local)
        local = name
        for i in [' '.join(arg[0] for arg in data["args"]), ' '.join(data["params"].keys()), ' '.join(data["options"])]:
            if len(i) != 0:
                local += " " + i
        data["lap"] = local, len(local)
        return data

    def help(self, m: bool = True) -> None:
        "Displays info about terminal commands."
        cmds = {}
        lap = la = 0
        for name, cmd in self.__cmd.items():
            if isinstance(cmd, dict):
                cmds[name] = self.__format(name, cmd)
                la = max(la, cmds[name]["la"][1])
                lap = max(lap, cmds[name]["lap"][1])
        if m:
            lines = [f"Alias  {cmds[cmd]['la'][0]+(la-cmds[cmd]['la'][1])*' '} -> {cmds[cmd]['lap'][0]+(lap-cmds[cmd]['lap'][1])*' '} {cmds[cmd]['doc']}" for cmd in sorted(cmds)]
        else:
            lines = [f"{cmd} - {cmds[cmd]['doc']}" for cmd in sorted(cmds)]
        max_length = max(len(line.split(" - ")[0]) for line in lines) if not m else 0
        if not m:
            lines = [f"{cmd.ljust(max_length)} {cmds[cmd]['doc']}" for cmd in sorted(cmds)]
        stdout.write(f"{self.__strformat("\n".join(lines))}\n")

    def change_directory(self, path: str) -> None:
        "Allows you to change the location of the terminal in your files."
        npath = ospath.join(self.__path, path)
        if ospath.isdir(npath):
            path = ospath.normpath(npath)
        else:
            path = ospath.normpath(path)
        if ospath.isdir(path):
            self.__path = str(path).title()
        else:
            stdout.write(self.__strformat("The path is invalid.\n"))

    def __decode(self, tpe: object, value: any) -> object:
        "Format arguments in the types chosen when creating commands."
        if tpe is Signature.empty:
            return value
        elif hasattr(tpe, '__args__'):
            for member in tpe.__args__:
                return member(value)
        return tpe(value)

    def __info(self, name: str, data: dict) -> str:
        "Creates the information message for the commands to add in the cli."
        usage = f"\nUsage: {name}"
        txt = ""
        for i in data:
            if i == "doc":
                txt += f"\nDocumentation: {data[i]}"
            elif i == "args":
                txt += "\nArgument(s):"
                for j in data["args"]:
                    usage += f" {j[0]}"
                    tp = str(j[1]).replace("<class '", "").replace("'>", "")
                    txt += f"\n    {j[0].replace('[', '').replace(']', '')}: {tp}"
            elif i == "params":
                txt += "\nParameter(s):"
                for j in data["params"]:
                    usage += f" {j}"
                    tpe = str(data['params'][j][0]).replace("<class '", "").replace("'>", "")
                    if tpe == "None":
                        tpe = ""
                    else:
                        tpe = ": " + tpe
                    txt += f"\n    {j}{tpe} = {data['params'][j][1]}"
            elif i == "options":
                txt += "\nOption(s):"
                for j in data["options"]:
                    usage += f" {j}"
                txt += f" {j}"
            elif i == "alias":
                txt += "\nAlias: "
                txt += ", ".join(data["alias"])
        return txt[1:] + usage

    def exec(self, cmd: dict, entry: str) -> None:
        "Runs commands entered by the user."
        kwargs = {}
        if cmd.get("options"):
            for opt in cmd.get("options"):
                kwargs[opt[1:]] = False
        index = 1
        arg_i = 0
        do = False
        while index < len(entry):
            arg = entry[index]
            if arg.startswith("--"):
                value = cmd["params"].get(arg)
                if value is None:
                    stdout.write(self.__strformat("Unknown Parameter.\n"))
                    do = True
                    break
                kwargs[arg[2:]] = None if index + 1 >= len(entry) else self.__decode(value[0], entry[index + 1])
                index += 1 if kwargs[arg[2:]] is not None else 0
            elif arg.startswith("-"):
                if arg[1:] in kwargs:
                    kwargs[arg[1:]] = True
                else:
                    if arg == "-?":
                        do = True
                        stdout.write(f"{self.__strformat(cmd["info"])}\n")
                        break
                    else:
                        stdout.write({self.__strformat("Unknown Option.\n")})
                        do = True
                        break
            else:
                if arg_i < len(cmd["args"]):
                    kwargs[cmd["args"][arg_i][0].strip("[]")] = self.__decode(cmd["args"][arg_i][1], arg)
                    arg_i += 1
                else:
                    stdout.write(self.__strformat("Too many arguments provided.\n"))
                    do = True
                    break
            index += 1
        if not do:
            cmd["function"](**kwargs)

    def run(self) -> None:
        "This method of the CLI object allows you to launch the CLI after you have created all your commands."
        while True:
            try:
                entry = splitS(input(self.__prompt.format(self.user, self.__path)))
                if not entry:
                    continue
                cmd = self.__cmd.get(entry[0].lower())
                if cmd is None:
                    stdout.write(self.__strformat(f"{entry[0]} doesn't exist.\nDo help to get the list of existing commands.\n"))
                    continue
                if isinstance(cmd, str):
                    cmd = self.__cmd[cmd]
                self.exec(cmd, entry)
            except KeyboardInterrupt:
                kill(getpid(), 9)
            except Exception as e:
                stdout.write(self.__strformat(f"An unexpected error occurred: {e}\n"))


def optional(*defaults):
    """
    Set the value None to arguments that are not entered if the user has not defined a default value in the decorator.

    Example of use:
        >>> import WizardCLI
        >>> @WizardCLI.optional("World")
        >>> def hello_world(name):
        ...     print("Hello", name)
    """
    def decorator(func: callable) -> callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> any:
            for i, (param_name, _) in enumerate(signature(func).parameters.items()):
                if param_name not in kwargs or kwargs[param_name] is Signature.empty:
                    if i < len(defaults):
                        kwargs[param_name] = defaults[i]
                    else:
                        kwargs[param_name] = None
            return func(*args, **kwargs)
        return wrapper
    return decorator


class File:
    __slots__ = (
        '__name', '__ext', '__encoding', 
        '__created', '__last_modif', '__perm',
        '__file', '__size', '__closed', '__mmap'
    )
    def __init__(self, filename: str, encoding: str = "UTF-8") -> None:
        self.__closed   = False
        self.__name     = filename
        self.__encoding = encoding
        self.__ext      = filename.rpartition('.')[-1] if '.' in filename else ""

        try:
            self.__file = open(filename, "r+b")
        except FileNotFoundError:
            self.__file = open(filename, "w+b")
            self.__file.write(b"\x00")
            self.__file.flush()

        f_info            = stat(self.__file.fileno())
        self.__size       = f_info.st_size
        self.__created    = f_info.st_ctime
        self.__last_modif = f_info.st_mtime
        self.__perm       = oct(f_info.st_mode & 0o777)
        self.__mmap       = mmap(self.__file.fileno(), 0, access=ACCESS_WRITE)

    @property
    def created(self) -> float: return self.__created

    @property
    def lastmodif(self) -> float: return self.__last_modif

    @property
    def perm(self) -> str: return self.__perm

    @property
    def name(self) -> str: return self.__name

    @property
    def ext(self) -> str: return self.__ext

    def __str__(self) -> str:
        return memoryview(self.__mmap)[:self.__size].tobytes().decode(self.__encoding)

    def __bytes__(self) -> bytes:
        return self.__mmap[:self.__size]

    def __repr__(self) -> str:
        return f"File(path='{self.__name}', encoding='{self.__encoding}', size={self.__size})"

    def __len__(self) -> int:
        return self.__size

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, File):
            return False
        if self.__size != other.__size:
            return False
        return memoryview(self.__mmap)[:self.__size] == memoryview(other.__mmap)[:other.__size]

    def __enter__(self) -> 'File':
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def __del__(self) -> None:
        self.close()
    
    def __add__(self, value: Union[str, bytes]) -> 'File':
        if self.__closed: raise RuntimeError("File closed")
        data = value.encode(self.__encoding) if isinstance(value, str) else value
        n = len(data)
        old_size = self.__size
        self.__size += n
        self.__mmap.resize(self.__size)
        self.__mmap[old_size : self.__size] = data
        return self

    def __sub__(self, value: int) -> 'File':
        if self.__closed: raise RuntimeError("File closed")
        self.__size = max(0, self.__size - value)
        self.__mmap.resize(self.__size if self.__size > 0 else 1)
        return self

    def clear(self) -> None:
        if self.__closed: raise RuntimeError("File closed")
        self.__mmap.resize(1)
        self.__mmap[0:1] = b"\x00"
        self.__size = 0

    def close(self) -> None:
        if not self.__closed:
            try:
                self.__mmap.flush()
                self.__mmap.close()
                self.__file.close()
            except:
                pass
            self.__closed = True

    def insert(self, index: int, value: Union[str, bytes]) -> None:
        if self.__closed: raise RuntimeError("File closed")
        data = value.encode(self.__encoding) if isinstance(value, str) else value
        n = len(data)
        self.__mmap.resize(self.__size + n)
        self.__mmap.move(index + n, index, self.__size - index)
        self.__mmap[index : index + n] = data
        self.__size += n

    def drop(self, value: Union[str, bytes]) -> None:
        if self.__closed: raise RuntimeError("File closed")
        target = value.encode(self.__encoding) if isinstance(value, str) else value
        idx = self.__mmap.find(target, 0, self.__size)
        if idx != -1:
            n = len(target)
            self.__size -= n
            self.__mmap.move(idx, idx + n, self.__size - idx)
            self.__mmap.resize(self.__size if self.__size > 0 else 1)
