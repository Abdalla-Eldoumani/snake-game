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

WASD or the arrows steer, Space pauses and Q ends the run. The game never looks at the size of your window, so anything smaller than 80x24 breaks the picture. The only sound is the terminal's bell.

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
- The game over screen tallies the run: food eaten, time alive, longest
  length, deepest combo

High scores persist per mode in `file.txt`, in the folder you started the game from.

## How it works

The body is a ring of 600 cells, one for every square of the 30x20 board. A step writes the new head into the next slot and nothing else in the ring moves. Eating adds one to the length, so for that step the tail stays where it was.

While you play, the terminal hides the cursor and hands over every key without waiting for Enter. Those are settings of the terminal, so they'd still be on after the game is gone. Q, Ctrl-C, a kill and a crash all end in one routine that puts them back. `make test` checks that by playing the game from Python, and prints seven lines that start with `ok`.

The licence is [MIT](LICENSE).
