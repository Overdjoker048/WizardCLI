from mmap import mmap, ACCESS_WRITE
from os import fstat, path as ospath
from typing import Union

class File:
    __slots__ = (
        '__name', '__ext', '__encoding',
        '__created', '__last_modif', '__perm',
        '__file', '__size', '__capacity', '__closed', '__mmap'
    )

    def __init__(self, filename: str, encoding: str = "UTF-8") -> None:
        """Memory mapped file that can be edited like a string.

        Arguments:
            filename (str): Path of the file, created if it doesn't exist.
            encoding (str): Encoding used for str values. Defaults to "UTF-8".
        """
        self.__closed = True
        self.__name = filename
        self.__encoding = encoding
        self.__ext = ospath.splitext(filename)[1][1:]
        try:
            self.__file = open(filename, "r+b")
        except FileNotFoundError:
            self.__file = open(filename, "w+b")
        try:
            f_info = fstat(self.__file.fileno())
            self.__size = f_info.st_size
            self.__capacity = self.__size or 1
            self.__created = f_info.st_ctime
            self.__last_modif = f_info.st_mtime
            self.__perm = oct(f_info.st_mode & 0o777)
            if self.__size == 0:
                self.__file.truncate(1)
            self.__mmap = mmap(self.__file.fileno(), self.__capacity, access=ACCESS_WRITE)
        except BaseException:
            self.__file.close()
            raise
        self.__closed = False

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

    @property
    def closed(self) -> bool: return self.__closed

    def __check(self) -> None:
        if self.__closed:
            raise ValueError("I/O operation on closed file.")

    def __encode(self, value: Union[str, bytes]) -> bytes:
        return value.encode(self.__encoding) if isinstance(value, str) else value

    def __reserve(self, needed: int) -> None:
        if needed > self.__capacity:
            capacity = max(needed, self.__capacity * 2)
            self.__mmap.resize(capacity)
            self.__capacity = capacity

    def __str__(self) -> str:
        self.__check()
        return self.__mmap[:self.__size].decode(self.__encoding)

    def __bytes__(self) -> bytes:
        self.__check()
        return self.__mmap[:self.__size]

    def __repr__(self) -> str:
        return f"File(path='{self.__name}', encoding='{self.__encoding}', size={self.__size})"

    def __len__(self) -> int:
        return self.__size

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, File):
            return NotImplemented
        if self.__size != other.__size:
            return False
        self.__check()
        other.__check()
        with memoryview(self.__mmap) as a, memoryview(other.__mmap) as b:
            return a[:self.__size] == b[:other.__size]

    __hash__ = None

    def __enter__(self) -> 'File':
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def __del__(self) -> None:
        if not getattr(self, '_File__closed', True):
            self.close()

    def __add__(self, value: Union[str, bytes]) -> 'File':
        self.__check()
        data = self.__encode(value)
        end = self.__size + len(data)
        self.__reserve(end)
        self.__mmap[self.__size:end] = data
        self.__size = end
        return self

    def __sub__(self, value: int) -> 'File':
        self.__check()
        if value < 0:
            raise ValueError("Cannot remove a negative number of bytes.")
        self.__size = max(0, self.__size - value)
        return self

    def clear(self) -> None:
        self.__check()
        self.__size = 0

    def flush(self) -> None:
        self.__check()
        self.__mmap.flush()

    def close(self) -> None:
        if self.__closed:
            return
        self.__closed = True
        try:
            self.__mmap.flush()
        finally:
            self.__mmap.close()
            try:
                self.__file.truncate(self.__size)
            finally:
                self.__file.close()

    def insert(self, index: int, value: Union[str, bytes]) -> None:
        self.__check()
        size = self.__size
        if index < 0:
            index += size
        if not 0 <= index <= size:
            raise IndexError("File index out of range.")
        data = self.__encode(value)
        n = len(data)
        if n == 0:
            return
        self.__reserve(size + n)
        if index < size:
            self.__mmap.move(index + n, index, size - index)
        self.__mmap[index:index + n] = data
        self.__size = size + n

    def drop(self, value: Union[str, bytes]) -> None:
        self.__check()
        target = self.__encode(value)
        n = len(target)
        if n == 0:
            return
        idx = self.__mmap.find(target, 0, self.__size)
        if idx != -1:
            tail = self.__size - idx - n
            if tail:
                self.__mmap.move(idx, idx + n, tail)
            self.__size -= n
