# Run firmware and tests in Renode

Needs setup 1B.

Renode simulates the STM32F407 board: CPU, memory, GPIO (the LEDs), UART
and timers. Firmware built for the board runs in Renode unchanged. This
page covers the parts every project uses: starting a simulation, talking
to the UART, debugging with GDB, and running Robot Framework tests.

In the commands below, replace:

- `<platform>.repl` with the platform file your project provides (usually
  under `platforms/` or `renode/`),
- `<firmware>.elf` with your build output.

Use the project's platform file, not Renode's stock
`platforms/boards/stm32f4_discovery.repl`. Course platform files fix
things the stock one gets wrong for this chip, such as the SysTick clock
(otherwise timing runs about 4.5 times too fast) and the RAM and flash
sizes.

## Run firmware interactively

```bash
renode --console --disable-xwt
```

At the Renode prompt:

```
(monitor) mach create
(machine-0) machine LoadPlatformDescription @<platform>.repl
(machine-0) sysbus LoadELF @<firmware>.elf
(machine-0) logLevel -1 sysbus.gpioPortD.UserLED
(machine-0) start
```

`logLevel -1` on the LED prints a line each time it changes, for example
`gpioPortD.UserLED: LED state changed to True`. `@` marks a file path,
relative to the folder you started Renode in.

To stop: type `pause` (resume with `start`) or `quit`. Ctrl-C does not
stop Renode cleanly.

The time at the start of each log line is your computer's clock, not
simulated time. To see simulated time, type
`emulation GetTimeSourceInfo`.

### Save the commands in a script

Put the commands in a `.resc` file and run it:

```bash
renode --console --disable-xwt <script>.resc
```

Renode runs the script, then stays at the prompt until you type `quit`.

## Talk to the UART

Connect the board's USART2 to a TCP port. Before `start`:

```
(machine-0) emulation CreateServerSocketTerminal 3456 "uart_term" false
(machine-0) connector Connect sysbus.usart2 uart_term
(machine-0) start
```

In a second terminal:

```bash
nc localhost 3456
```

What the firmware prints appears there, and what you type goes to the
firmware. Quit `nc` with Ctrl-C.

To use a serial terminal or a pyserial script instead, bridge the port to
a pseudo-terminal with `socat` (`sudo apt install socat` or
`brew install socat`):

```bash
socat -d -d pty,raw,echo=0,link=/tmp/uart_pty tcp:localhost:3456 &
picocom -b 115200 /tmp/uart_pty
```

## Debug with GDB

Start a GDB server instead of `start`:

```
(machine-0) machine StartGdbServer 3333
```

In a second terminal:

```bash
gdb-multiarch <firmware>.elf         # macOS: arm-none-eabi-gdb <firmware>.elf
(gdb) target remote :3333
(gdb) break main
(gdb) continue
```

GDB starts the simulation when it continues. The GDB commands are the
same as on the board with OpenOCD.

## Run Robot Framework tests

Course projects test firmware with Robot Framework `.robot` files, run by
`renode-test`. Each test starts its own Renode, without a window.

1. Activate the Renode test environment (part 1B, step 5):

   ```bash
   source ~/renode_portable/renode-venv/bin/activate
   ```

2. Run one test file, or several:

   ```bash
   renode-test tests/<test>.robot
   renode-test tests/a.robot tests/b.robot
   ```

3. Read the result. The last line is `Tests finished successfully :)`
   when every test passed. For each test, a line says `status OK` or
   `status FAIL` with the reason.

`renode-test` writes `robot_output.xml`, `log.html` and `report.html` to
the current folder. Open `log.html` in a browser to see each step of a
failed test. Add these files to your project's `.gitignore`.

Useful options:

| Option | Effect |
|---|---|
| `-j 2` | run up to 2 test files in parallel. On a 2-core machine, 1 is often faster |
| `--show-log` | print Renode's log while the test runs |
| `--include <tag>` | run only tests with that tag |
| `--stop-on-error` | stop at the first failure |

A test takes longer on your clock than in simulated time: a test of 2
simulated seconds can take 20 seconds or more.

### What a test looks like

```robotframework
*** Test Cases ***
LED Should Blink
    Execute Command          mach create
    Execute Command          machine LoadPlatformDescription @${CURDIR}/../platforms/board.repl
    Execute Command          sysbus LoadELF @${CURDIR}/../build/firmware.elf
    Create LED Tester        sysbus.gpioPortD.UserLED   defaultTimeout=2
    Create Terminal Tester   sysbus.usart2   timeout=5
    Start Emulation
    Assert LED State         true
    Wait For Line On Uart    hello
```

`${CURDIR}` is the folder of the `.robot` file, so the test works from any
folder. `Create Terminal Tester` and `Wait For Line On Uart` check UART
output; `Create LED Tester` and `Assert LED State` check the LED. The
timeouts are in simulated seconds.

## Troubleshooting

- **`renode: command not found`.** Do part 1B, step 4.
- **`ModuleNotFoundError: No module named 'robot'` (or `psutil`).** The
  Renode test environment is not active (step 1 above).
- **`Could not find file` when loading the platform or ELF.** The path
  after `@` is relative to the folder you started Renode in. Use
  `${CURDIR}` in tests.
- **`RunFor` fails with "not available when emulation is already
  started".** `emulation RunFor "1"` runs for a fixed simulated time and
  is for scripts. Use it instead of `start`, not after it.
- **The LED blinks or the UART prints much faster than expected.** The
  platform file is Renode's stock one. Use the project's.
- **Port 3456 or 3333 already in use.** Another Renode is still running.
  Quit it, or pick another port number.
- **A test hangs until its timeout, then fails.** The firmware crashed or
  waited for something. Run it interactively with `--show-log` or with
  GDB to see where it stops.
