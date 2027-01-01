#!/usr/bin/env python3
"""Plays the real game: reads the board off the screen, steers, and checks what happens.

usage: play.py [qemu-aarch64] ./snake
"""
import collections, multiprocessing, os, re, signal, sys, time
from terminal import COLS, ROWS, TOKEN, Terminal

MODES = ["classic", "endless", "speed", "maze", "hyper", "mines"]
STEPS = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
SNAKE_COLOURS = ("42", "102")
COMMAND = sys.argv[1:-1] + [os.path.abspath(sys.argv[-1])]

LOGO = """
    ███████ ███    ██  █████  ██   ██ ███████
    ██      ████   ██ ██   ██ ██  ██  ██
    ███████ ██ ██  ██ ███████ █████   █████
         ██ ██  ██ ██ ██   ██ ██  ██  ██
    ███████ ██   ████ ██   ██ ██   ██ ███████
           ~ Classic Arcade Game ~
""".split("\n")[1:]
LIST = """
    SELECT A MODE:
     CLASSIC - Traditional snake with walls
     ENDLESS - Wrap around screen edges
     SPEED   - The same board, much faster
     MAZE    - Navigate around obstacles
     HYPER   - Accelerates with every bite
     MINES   - Edges wrap, a new mine every five seconds
     EXIT    - Quit to terminal""".split("\n")[1:]
SCORES = """
    ─────────────────────────────────
    ★ HIGH SCORES ★
    Classic: 0            Endless: 0
    Speed:   0            Maze:    0
    Hyper:   0            Mines:   0
    ─────────────────────────────────""".split("\n")
KEYS = "    ↑/↓ or W/S, ENTER plays, Q to quit"


class Game(Terminal):
    def __init__(self, mode, best=None, stall=0):
        super().__init__(COMMAND, {"file.txt": best} if best else {})
        self.wait_for("Q to quit")
        time.sleep(stall)
        self.type("s" * MODES.index(mode) + "\r")
        time.sleep(stall)
        self.wait_for("Q=Quit")
        self.head = 0, 0

    def put(self, char):
        # the snake's body is only a colour, so give it a letter
        super().put("o" if self.colour in SNAKE_COLOURS else char)

    def find(self, chars):
        return [(x, y) for y in range(20) for x in range(30) if self.cells[y + 2][x + 1] in chars]

    def number(self, label):
        found = re.search(label + r" *(\d+)", self.lines()[0])
        return int(found[1]) if found else 0

    def steer(self, goal):
        """Turns towards the nearest goal, around the snake and the walls."""
        head = (self.find("@") or [self.head])[0]
        if head == self.head:
            return
        heading = head[0] - self.head[0], head[1] - self.head[1]
        self.head = head
        goals = self.find(goal) or self.find("*")
        blocked = set(self.find("o#")) - set(goals)
        queue = collections.deque([(head, "")])
        while queue:
            cell, first = queue.popleft()
            if cell in goals:
                # a key that doesn't turn does nothing
                if STEPS[first] != heading:
                    self.type(first)
                break
            for key, (dx, dy) in STEPS.items():
                to = cell[0] + dx, cell[1] + dy
                if 0 <= to[0] < 30 and 0 <= to[1] < 20 and to not in blocked:
                    blocked.add(to)
                    queue.append((to, first or key))

    def play(self, goal, done, seconds):
        end = time.monotonic() + seconds
        while not done(self) and time.monotonic() < end and not self.shows("GAME OVER"):
            self.steer(goal)
            self.listen(0.05)
        return done(self)


class Menu(Terminal):
    """Looks at the screen after every character of a redraw, from one move to the top to the next."""

    def __init__(self):
        self.redraws = self.clears = 0
        super().__init__(COMMAND)

    def resize(self, rows, cols=COLS):
        super().resize(rows, cols)
        self.last, self.changed, self.flickered = [row[:] for row in self.cells], set(), set()

    def draw(self, text):
        for token in TOKEN.finditer(text):
            self.clears += token[0] == "\x1b[2J"
            if token[0] == "\x1b[1;1H":
                # what changed and came back was wrong in between
                self.flickered |= {(x, y) for x, y in self.changed if self.cells[y][x] == self.last[y][x]}
                self.last, self.changed = [row[:] for row in self.cells], set()
                self.redraws += 1
            super().draw(token[0])
            for y, (row, last) in enumerate(zip(self.cells, self.last)):
                if row != last:
                    self.changed |= {(x, y) for x, (new, old) in enumerate(zip(row, last)) if new != old}

    def wait(self, done):
        end = time.monotonic() + 15
        while not done():
            assert time.monotonic() < end, "the menu stopped at\n" + "\n".join(self.lines())
            self.listen(0.05)

    def redraw(self):
        """Waits for the end of this redraw and for the whole next one."""
        enough = self.redraws + 2
        self.wait(lambda: self.redraws >= enough)


def fits():
    """the menu, the board, the pause box and the last screen fit 80x24"""
    game = Game("classic")
    assert "Score" in game.lines()[0] and game.lines()[23].endswith("Q=Quit"), "\n".join(game.lines())
    game.type("\x1b[H")
    game.listen(0.5)
    assert not game.shows("PAUSED"), "the Home key paused the game"
    game.type(" ")
    game.wait_for("PAUSED")
    game.type(" ")
    game.listen(0.5)
    game.type("q")
    game.wait_for("[R] Restart")
    assert game.scrolled == 0, f"the screen scrolled {game.scrolled} times"


def menu_fits():
    """the menu shows what its window has room for, whole and without flicker"""
    menu = Menu()
    sizes = [(rows, 80) for rows in range(24, 12, -1)] + [(13, 40), (17, 40), (30, 40), (30, 80), (24, 80)]
    for step, (rows, cols) in enumerate(sizes):
        if step:
            # what is still on its way was drawn for the last size, and only a new one clears the screen
            clears = menu.clears
            menu.resize(rows, cols)
            menu.wait(lambda: menu.clears > clears)
            menu.redraw()
            menu.flickered.clear()
            menu.type("s")
        arrow = LIST[1 + step % 7].replace("    ", "  ▶ ", 1)
        menu.wait_for(arrow[:20])
        menu.redraw()

        page = [arrow if line == LIST[1 + step % 7] else line for line in LIST]
        page = (LOGO if rows >= 24 else []) + page + (SCORES if rows >= 17 else []) + [KEYS]
        # the last column of a narrow window gets the end of a line that is cut, letter by letter
        page = [line[:cols - 1].rstrip() for line in page] + [""] * (rows - len(page))
        picture = ["".join(row)[:cols - 1].rstrip() for row in menu.last]
        assert picture == page, f"{cols}x{rows}:\n" + "\n".join(picture)
        flickered = [(x, y) for x, y in menu.flickered if x < cols - 1]
        assert not flickered, f"{len(flickered)} places flicker at {cols}x{rows}"

    menu.cells = [["x"] * COLS for _ in range(ROWS)]
    menu.redraw()
    left = [line for line in menu.lines() if "x" in re.sub(r"\dx+([EM])", r"\1", line)]
    assert not left, "the menu doesn't draw over what another program wrote:\n" + "\n".join(left)


def starts_whole():
    """the snake is in one piece from its first step"""
    game = Game("classic")
    (x, y), body = game.find("@")[0], game.find("o")
    assert body == [(x - 2, y), (x - 1, y)], f"head at {x, y}, body at {body}"


def slow_terminal():
    """a terminal that falls behind still gets the whole picture"""
    game = Game("classic", stall=2)
    assert not game.shows("Q to quit"), "the menu is still behind the board:\n" + "\n".join(game.lines())


def gives_back():
    """quitting, Ctrl-C, a kill and a crash all give the terminal back"""
    for leave, code in ("quit", 0), ("\x03", -signal.SIGINT), (signal.SIGTERM, -signal.SIGTERM), (signal.SIGSEGV, -signal.SIGSEGV):
        game = Game("endless")
        if leave == "quit":
            game.type("q")
            game.wait_for("[Q] Menu")
            game.type("q")
            game.wait_for("Q to quit")
            game.type("q")
        elif leave == "\x03":
            game.type(leave)
        else:
            game.program.send_signal(leave)
        assert game.wait_for_end() == code, f"{leave!r} ended with {game.program.returncode}"
        assert not game.left_behind(), f"{leave!r} left behind {game.left_behind()}"


def mines_hurt():
    """driving onto a mine costs a life"""
    game = Game("mines")
    assert game.play("#", lambda g: g.number("♥:") == 2, 60), game.lines()[0]


def powerups():
    """food drops power-ups, and slow motion says how long is left"""
    # one meal in ten drops one, so eight games at once find one soon
    games = [Game("endless") for _ in range(8)]
    end = time.monotonic() + 120
    while time.monotonic() < end:
        for game in games:
            game.listen(0.005)
            game.steer("~-")
            if "SLOW" in game.lines()[0]:
                assert re.search(r"SLOW (1[5-9]|20)s$", game.lines()[0]), game.lines()[0]
                return
    raise AssertionError("no slow motion in two minutes of eight games")


def record():
    """beating the best score says so and saves it"""
    game = Game("classic", "LEVEL1:3\nLEVEL4:50\n")
    assert game.play("*", lambda g: g.number("Score:") > 3, 60), "never got past 3 points"
    game.type("q")
    game.wait_for("[R] Restart")
    score = int(re.search(r"Final Score: (\d+)", "\n".join(game.lines()))[1])
    assert game.shows("NEW HIGH SCORE"), "\n".join(game.lines())
    saved = open(game.folder.name + "/file.txt").read().split()
    assert f"LEVEL1:{score}" in saved and "LEVEL4:50" in saved, saved


def held_key():
    """a key held down doesn't hold up the next turn, and a pause doesn't turn the snake"""
    game = Game("endless")
    game.type("d" * 40 + "w")
    row = game.find("@")[0][1]
    game.listen(1.5)
    assert game.find("@")[0][1] != row, "still going right"
    game.type(" ")
    game.wait_for("PAUSED")
    game.type("da")
    game.listen(1)
    game.type(" ")
    game.listen(1)
    assert game.number("♥:") == 3, "turning twice in the pause cost a life"


def run(check):
    try:
        check()
        return True, check.__doc__
    except AssertionError as why:
        return False, f"{check.__doc__}\n{why}"


if __name__ == "__main__":
    checks = [fits, menu_fits, starts_whole, slow_terminal, gives_back, mines_hurt, powerups, record, held_key]
    with multiprocessing.Pool(len(checks)) as pool:
        results = pool.map(run, checks)
    for ok, text in results:
        print("ok  " if ok else "FAIL", text)
    sys.exit(not all(ok for ok, _ in results))
