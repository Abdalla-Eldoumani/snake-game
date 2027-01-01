"""Runs a program on a pseudo-terminal and keeps the screen it draws, 80x24 until it is resized.

It has no second screen, so what a program leaves on this one stays.
"""
import codecs, fcntl, os, pty, re, select, struct, subprocess, tempfile, termios, time

ROWS, COLS = 24, 80
TOKEN = re.compile(r"\x1b\[([?0-9;]*)([A-Za-z])|(.)", re.S)
UNFINISHED = re.compile(r"(\x1b(\[[?0-9;]*)?)?$")


class Terminal:
    def __init__(self, command, files={}):
        self.cells = []
        self.row = self.col = self.scrolled = 0
        self.colour, self.modes, self.rest = "", {}, ""
        self.decode = codecs.getincrementaldecoder("utf-8")().decode
        self.master, self.slave = pty.openpty()
        self.resize(ROWS)
        self.before = self.state()
        self.folder = tempfile.TemporaryDirectory()
        for name, text in files.items():
            with open(os.path.join(self.folder.name, name), "w") as file:
                file.write(text)
        # its own session, with this as the terminal that Ctrl-C and the size come from
        self.program = subprocess.Popen(
            command, cwd=self.folder.name, stdin=self.slave, stdout=self.slave, stderr=self.slave,
            start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))

    def resize(self, rows, cols=COLS):
        """Changes the size. A terminal keeps the bottom of a picture that got too tall."""
        kept = [row[:cols] + [" "] * (cols - len(row)) for row in self.cells[-rows:]]
        self.cells = kept + [[" "] * cols for _ in range(rows - len(kept))]
        self.rows, self.cols = rows, cols
        self.row, self.col = min(self.row, rows - 1), min(self.col, cols - 1)
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("4H", rows, cols, 0, 0))

    def state(self):
        """What the next program would notice: the settings, and whether reading blocks."""
        return termios.tcgetattr(self.slave), fcntl.fcntl(self.slave, fcntl.F_GETFL) & os.O_NONBLOCK

    def left_behind(self):
        """Everything the program changed and didn't put back."""
        changed = {
            "settings": self.state() != self.before,
            "hidden cursor": self.modes.get("?25") == "l",
            "no line wrap": self.modes.get("?7") == "l",
            "cursor inside a line": self.col > 0,
            "second screen": self.modes.get("?1049") == "h",
            "colour": self.colour not in ("", "0"),
        }
        return [name for name, yes in changed.items() if yes]

    def listen(self, seconds):
        end = time.monotonic() + seconds
        while select.select([self.master], [], [], max(0, end - time.monotonic()))[0]:
            text = self.rest + self.decode(os.read(self.master, 65536))
            whole = UNFINISHED.search(text).start()
            self.rest = text[whole:]
            self.draw(text[:whole])
            if time.monotonic() > end:
                break

    def draw(self, text):
        for args, final, char in TOKEN.findall(text):
            if char == "\n":
                self.newline()
            elif char == "\r":
                self.col = 0
            elif char >= " ":
                self.put(char)
            elif final == "H":
                row, col = (int(n) for n in args.split(";")) if args else (1, 1)
                self.row, self.col = min(row, self.rows) - 1, min(col, self.cols) - 1
            elif final == "G":
                self.col = min(int(args), self.cols) - 1
            elif final in ("J", "K"):
                if final == "J":
                    below = 0 if args == "2" else self.row + 1
                    self.cells[below:] = [[" "] * self.cols for _ in range(below, self.rows)]
                start = 0 if args == "2" else min(self.col, self.cols - 1)
                self.cells[self.row][start:] = [" "] * (self.cols - start)
            elif final == "m":
                self.colour = args
            elif final in "hl":
                self.modes[args] = final

    def newline(self):
        self.row, self.col = self.row + 1, 0
        if self.row == self.rows:
            self.cells = self.cells[1:] + [[" "] * self.cols]
            self.row, self.scrolled = self.rows - 1, self.scrolled + 1

    def put(self, char):
        if self.col == self.cols:
            if self.modes.get("?7") == "l":
                self.col -= 1
            else:
                self.newline()
        self.cells[self.row][self.col] = char
        self.col += 1

    def type(self, keys):
        os.write(self.master, keys.encode())

    def lines(self):
        return ["".join(row).rstrip() for row in self.cells]

    def shows(self, text):
        return text in "\n".join(self.lines())

    def wait_for(self, text, seconds=15):
        end = time.monotonic() + seconds
        while not self.shows(text):
            assert time.monotonic() < end, f"{text!r} never came up:\n" + "\n".join(self.lines())
            self.listen(0.05)

    def wait_for_end(self, seconds=15):
        end = time.monotonic() + seconds
        while self.program.poll() is None:
            assert time.monotonic() < end, "still running:\n" + "\n".join(self.lines())
            self.listen(0.05)
        self.listen(0.05)
        return self.program.returncode
