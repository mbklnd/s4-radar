# SPDX-License-Identifier: GPL-3.0-only

"""Small desktop libpd host used to exercise the files that actually ship."""

from array import array
import ctypes as C
from pathlib import Path
import os

BLOCK = 64
RATE = 48000
CHANNELS = 2

PrintHook = C.CFUNCTYPE(None, C.c_char_p)
FloatHook = C.CFUNCTYPE(None, C.c_char_p, C.c_float)
ListHook = C.CFUNCTYPE(None, C.c_char_p, C.c_int, C.c_void_p)


def silence(frames=BLOCK):
    return array("f", [0]) * (frames * CHANNELS)


class Engine:
    def __init__(self, path):
        self.lib = C.CDLL(str(Path(path).resolve()))
        ptr, symbol, integer, real = C.c_void_p, C.c_char_p, C.c_int, C.c_float
        api = {
            "init": (integer,), "new_instance": (ptr,), "set_instance": (None, ptr),
            "free_instance": (None, ptr), "init_audio": (integer, integer, integer, integer),
            "blocksize": (integer,), "openfile": (ptr, symbol, symbol), "closefile": (None, ptr),
            "getdollarzero": (integer, ptr), "bind": (ptr, symbol), "unbind": (None, ptr),
            "set_printhook": (None, PrintHook), "set_listhook": (None, ListHook),
            "set_floathook": (None, FloatHook),
            "is_float": (integer, ptr), "is_symbol": (integer, ptr),
            "get_float": (real, ptr), "get_symbol": (symbol, ptr), "next_atom": (ptr, ptr),
            "start_message": (integer, integer), "add_float": (None, real),
            "add_symbol": (None, symbol), "finish_list": (integer, symbol),
            "finish_message": (integer, symbol, symbol), "float": (integer, symbol, real),
            "noteon": (integer, integer, integer, integer), "process_float": (integer, integer, ptr, ptr),
        }
        for name, (result, *args) in api.items():
            try:
                func = getattr(self.lib, "libpd_" + name)
            except AttributeError as error:
                raise ValueError(f"Library lacks libpd_{name}. Use the pinned multi-instance build.") from error
            func.restype = result
            func.argtypes = args
            setattr(self, name + "_", func)
        if self.init_() not in (0, -1) or self.blocksize_() != BLOCK:
            raise ValueError("Use a standard 64-sample multi-instance libpd.")

    def open(self, path):
        return Instance(self, Path(path))


class Instance:
    def __init__(self, engine, path):
        self.engine = engine
        self.node = engine.new_instance_()
        if not self.node:
            raise ValueError("A libpd instance could not be created. Check the PDINSTANCE build flag.")
        self.patch = None
        self.bindings = []
        self.logs = []
        self.values = {}
        self.fields = {"_torso_param": {}, "_torso_action": {}}
        self._print = PrintHook(lambda line: self.logs.append(line.decode(errors="replace")))
        self._list = ListHook(self._registration)
        self._float = FloatHook(lambda label, value: self.values.setdefault(label.decode(), []).append(value))
        self.select()
        try:
            engine.set_printhook_(self._print)
            engine.set_listhook_(self._list)
            engine.set_floathook_(self._float)
            if engine.init_audio_(CHANNELS, CHANNELS, RATE):
                raise ValueError("libpd failed to initialize stereo audio.")
            for label in self.fields:
                self.bind(label)
            self.patch = engine.openfile_(os.fsencode(path.name), os.fsencode(path.parent.resolve()))
            if not self.patch:
                raise ValueError(f"libpd failed to open {path}.")
            engine.start_message_(1)
            engine.add_float_(1)
            engine.finish_message_(b"pd", b"dsp")
            self.check()
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def select(self):
        self.engine.set_instance_(self.node)

    def bind(self, receiver, local=False):
        self.select()
        if local:
            receiver = f"{self.engine.getdollarzero_(self.patch)}-{receiver}"
        handle = self.engine.bind_(receiver.encode())
        self.bindings.append(handle)
        return receiver

    def _registration(self, receiver, count, atom):
        receiver = receiver.decode()
        atoms = []
        for _ in range(count):
            if self.engine.is_float_(atom):
                atoms.append(self.engine.get_float_(atom))
            elif self.engine.is_symbol_(atom):
                atoms.append(self.engine.get_symbol_(atom).decode())
            else:
                atoms.append(None)
            atom = self.engine.next_atom_(atom)
        if receiver in self.fields and len(atoms) >= 3 and all(isinstance(x, str) for x in atoms[:2]):
            self.fields[receiver][tuple(atoms[:2])] = tuple(atoms[2:])

    def send_list(self, receiver, *values, required=True):
        self.select()
        self.engine.start_message_(len(values))
        for val in values:
            if isinstance(val, str):
                self.engine.add_symbol_(val.encode())
            else:
                self.engine.add_float_(val)
        result = self.engine.finish_list_(receiver.encode())
        if result and required:
            raise ValueError(f"Pd list receiver {receiver!r} is missing.")

    def pair(self, label, left, right=None):
        self.send_list(label + "_values", left, left if right is None else right)

    def button(self, label, choice):
        self.select()
        if self.engine.float_(label.encode(), choice):
            raise ValueError(f"Pd action receiver {label!r} is missing.")

    def play(self, active):
        self.send_list("_playhead", "playing", int(active), required=False)

    def note(self, pitch, velocity, channel=1):
        self.select()
        self.engine.noteon_(channel - 1, pitch, velocity)

    def process(self, inputs):
        self.select()
        frames = len(inputs) // CHANNELS
        if inputs.typecode != "f" or not frames or len(inputs) % (CHANNELS * BLOCK):
            raise ValueError("Audio blocks must be stereo float arrays in multiples of 64 frames.")
        outputs = silence(frames)
        if self.engine.process_float_(
            frames // BLOCK, inputs.buffer_info()[0], outputs.buffer_info()[0],
        ):
            raise ValueError("libpd audio processing failed.")
        return outputs

    def check(self):
        log = "".join(self.logs)
        errors = ("error:", "couldn't create", "connection failed", "syntax error",
                  "signal outlet connect", "divide by zero", "stack overflow", "no method for")
        if any(error in log.lower() for error in errors):
            raise ValueError("Pd errors:\n" + log[-10000:])

    def close(self):
        if self.node:
            self.select()
            for handle in self.bindings:
                self.engine.unbind_(handle)
            if self.patch:
                self.engine.closefile_(self.patch)
            self.engine.free_instance_(self.node)
            self.node = None
