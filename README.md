# Snake in ARM64 assembly

Snake for a Linux terminal, written in ARM64 assembly. It doesn't use the C library, so when the game needs a key, a random number or the time, it asks the kernel directly.

```
    ███████ ███    ██  █████  ██   ██ ███████
    ██      ████   ██ ██   ██ ██  ██  ██
    ███████ ██ ██  ██ ███████ █████   █████
         ██ ██  ██ ██ ██   ██ ██  ██  ██
    ███████ ██   ████ ██   ██ ██   ██ ███████
```

![Ten seconds of the mines mode. The snake eats two golden foods at a streak of x5, wraps around the edges and picks up slow motion](docs/mines.gif)

[Play it in your browser](https://aarch64-playground.com/playground?example=snake). I wrote the emulator it runs in, too.

## Play it

```bash
sudo apt install make m4 binutils-aarch64-linux-gnu qemu-user
git clone https://github.com/Abdalla-Eldoumani/snake-game
cd snake-game
make run
```

That's for a PC with Ubuntu, or Ubuntu inside WSL, and it runs the game with `qemu-aarch64`. On a Raspberry Pi or any other 64-bit ARM Linux you only need `make m4 binutils`, and `make run` starts it directly.

If you don't want to build it, download [snake-linux-arm64](https://github.com/Abdalla-Eldoumani/snake-game/releases/latest/download/snake-linux-arm64) from the latest release:

```bash
chmod +x snake-linux-arm64
./snake-linux-arm64                 # on a Pi with a 64-bit system
qemu-aarch64 ./snake-linux-arm64    # on a PC, after sudo apt install qemu-user
```

WASD or the arrows steer, Space pauses and Q ends the run. The board needs a window of at least 80x24. In a shorter one the menu leaves out the logo, and then the high scores.

## Modes

- **CLASSIC** - walls end a life
- **ENDLESS** - edges wrap around
- **SPEED** - fast from the first frame, faster as you grow
- **MAZE** - six obstacles, plus a new wall every 5 foods
- **HYPER** - starts calm, accelerates with every bite
- **MINES** - wrapping field where a new mine lands every 5 seconds

## Scoring

- Food `*` = 1 point; golden food = 5 points, 20% chance, gone after 7 s
- **Combo streaks**: eat again within 3 s to multiply points, x2 up to x5;
  the multiplier rides in the header and dies with you
- Power-ups (10% after eating): blue `~` slow motion, purple `-` shrink
- Three lives; a death resets the snake, the score survives

High scores persist per mode in `file.txt`, in the folder you started the game from.

## How it works

The body is a ring of 600 cells, one for every square of the 30x20 board. A step writes the new head into the next slot and nothing else in the ring moves. Eating adds one to the length, so for that step the tail stays where it was.

Q, Ctrl-C, a kill and a crash all give you the terminal back the way it was. `make test` checks that by playing the game from Python, and prints nine lines that start with `ok`.

The licence is [MIT](LICENSE).
