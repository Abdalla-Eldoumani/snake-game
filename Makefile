# On 64-bit ARM Linux this builds and runs with the machine's own tools. Anywhere else it
# cross-compiles and runs under qemu-aarch64.
ifneq ($(shell uname -m),aarch64)
CROSS := aarch64-linux-gnu-
RUN := qemu-aarch64
endif

.PHONY: run test clean
.DELETE_ON_ERROR:

snake: snake.o
	$(CROSS)ld $< -o $@

snake.o: snake.s
	$(CROSS)as $< -o $@

snake.s: snake.asm
	m4 $< > $@

run: snake
	$(RUN) ./snake

test: snake
	python3 tests/play.py $(RUN) ./snake

clean:
	rm -f snake snake.o snake.s
