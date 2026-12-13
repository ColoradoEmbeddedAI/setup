# 1D STM32F4 Discovery board (if using board)

Installs: OpenOCD (flashing and debugging through the board's ST-LINK),
picocom (serial terminal), pyserial (serial port access from Python), and
on Windows, USB passthrough from Windows to WSL2 (usbipd-win).

The board is optional. Everything in the course also runs in the Renode
simulator (part 1B). Do this part only if you have the board.

Needs part 1B to build the firmware you flash.

Versions are in [pins.env](../pins.env): `OPENOCD_*`, `PICOCOM_VERSION`,
`USBIPD_WIN_*`, `PIP_1D`.

| Tool | Pinned version |
|---|---|
| OpenOCD | 0.12.0 |
| picocom | 3.1 |
| pyserial | 3.5 |
| usbipd-win (Windows only) | 5.3.0 (4.0 or newer works) |

## Steps

### 1. Get the hardware

- An STM32F4DISCOVERY board (STM32F407VG). Its on-board ST-LINK is the
  programmer and debugger.
- A USB cable for the ST-LINK connector (USB Mini-B on most boards; check
  yours).
- A 3.3 V USB-to-serial adapter (for example CP2102, FT232R or CH340
  based) and three female-to-female jumper wires. The Discovery board has
  no USB-to-serial bridge of its own, so serial output goes through the
  adapter.

Wire the adapter to the board's USART2 pins:

```
Discovery board        USB-serial adapter
PA2 (USART2 TX)  ───── RX
PA3 (USART2 RX)  ───── TX
GND              ───── GND
```

TX goes to RX, and RX to TX. Do not connect the adapter's 5 V or 3.3 V
pin: the board is powered over its own USB cable. Make sure the adapter
uses 3.3 V logic levels.

### 2. WSL2 only: pass the USB devices through to Linux

WSL2 does not see USB devices until you attach them. You attach two
devices: the board's ST-LINK and the USB-serial adapter.

1. On Windows, install usbipd-win. In a PowerShell window:

   ```powershell
   winget install --interactive --exact dorssel.usbipd-win
   ```

   Or download the `.msi` from
   <https://github.com/dorssel/usbipd-win/releases>. Restart the terminal
   afterwards.

2. Plug in the board and the adapter. List the USB devices:

   ```powershell
   usbipd list
   ```

   Find the BUSID of each:

   ```
   BUSID  VID:PID    DEVICE                                       STATE
   1-4    0483:374b  ST-Link Debug, USB Mass Storage Device, ...  Not shared
   1-7    10c4:ea60  Silicon Labs CP210x USB to UART Bridge (COM6) Not shared
   ```

   In this example the BUSIDs are `1-4` and `1-7`. Yours may differ: use
   the ones `usbipd list` shows on your computer in the next steps.

   `0483:3748` (older boards) or `0483:374b` is the ST-LINK, the board's
   built-in programmer: it is used for flashing the board and for
   debugging with GDB. The CP210x is the USB-to-serial adapter: it carries
   the UART output you read in a serial terminal. The adapter's VID:PID
   depends on its chip (CP210x `10c4:ea60`, FTDI `0403:6001`, CH340
   `1a86:7523`).

3. Share each device. This needs an **administrator** PowerShell and is
   done once per device:

   ```powershell
   usbipd bind --busid 1-4
   usbipd bind --busid 1-7
   ```

4. Attach both to WSL. A normal PowerShell is enough. WSL must be
   running (open an Ubuntu terminal first):

   ```powershell
   usbipd attach --wsl --busid 1-4 --auto-attach
   ```

   And in a second PowerShell window:

   ```powershell
   usbipd attach --wsl --busid 1-7 --auto-attach
   ```

   `--auto-attach` keeps the window open and re-attaches the device when it
   reconnects. The ST-LINK reconnects every time the board resets after
   flashing, so use it for the ST-LINK. Without `--auto-attach`, repeat
   the attach command after every unplug or reset.

5. In Ubuntu, check that both devices arrived:

   ```bash
   sudo apt install -y usbutils
   lsusb
   ls /dev/ttyUSB* /dev/ttyACM*
   ```

   `lsusb` should list `STMicroelectronics ST-LINK/V2` (or V2.1), and the
   adapter should appear as `/dev/ttyUSB0` (or `/dev/ttyACM0`).

While a device is attached to WSL, Windows programs cannot use it. To give
it back to Windows: `usbipd detach --busid 1-4`.

### 3. Install OpenOCD and picocom

**Ubuntu 24.04 or WSL2**

```bash
sudo apt update
sudo apt install -y openocd picocom
sudo usermod -aG dialout $USER
```

The `openocd` package installs udev rules that let your user open the
ST-LINK. The `dialout` group lets your user open serial ports. Log out and
back in for the group change to take effect. On WSL2, run
`wsl --shutdown` in PowerShell, then open Ubuntu again.

**WSL2: attach the devices again.** `wsl --shutdown` also ends the two
`usbipd attach --auto-attach` windows from step 2.4: they return to the
prompt. After you open Ubuntu again, run both attach commands of step 2.4
again. This also makes the ST-LINK reappear with the udev rules the
`openocd` package just installed; until then OpenOCD fails with
`LIBUSB_ERROR_ACCESS`.

**macOS**

```bash
brew install open-ocd picocom
```

Homebrew's picocom reports a date as its version (for example `v2024-07`)
instead of `3.1`. That is fine.

macOS includes drivers for CP210x and FTDI adapters. For a CH340 adapter,
install the driver from the chip vendor (WCH) if no
`/dev/cu.usbserial-*` or `/dev/cu.wchusbserial*` device appears in
`ls /dev/cu.*`.

### 4. Install pyserial

Course tools that talk to the board over serial use pyserial. Install it
in the part 1C environment if you have it:

```bash
source ~/executorch/et-env/bin/activate
pip install pyserial==3.5
```

Without part 1C, make a small environment for it:

```bash
python3.12 -m venv ~/venvs/serial
source ~/venvs/serial/bin/activate
pip install pyserial==3.5
```

### 5. Check the debugger connection

With the board plugged in (and attached to WSL on Windows):

```bash
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg \
  -c "init" -c "reset halt" -c "flash probe 0" -c "reset run" -c "shutdown"
```

Among the output you should see a line like:

```
Info : STLINK V2J... (API v2) VID:PID 0483:374B
Info : stm32f4x.cpu: Cortex-M4 r0p1 processor detected
...
flash 'stm32f2x' found at 0x08000000
```

This only reads from the chip. It does not change the program on it.

### 6. Flash a program

Course projects have a `flash` build target. Underneath, it runs OpenOCD
like this:

```bash
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg \
  -c "program build/firmware.elf verify reset exit"
```

`program` writes the file to flash, `verify` reads it back and compares,
`reset` restarts the chip, and `exit` closes OpenOCD. You can pass an
`.elf` file as is. A raw `.bin` file needs the flash address:
`-c "program build/firmware.bin 0x08000000 verify reset exit"`.

OpenOCD talks to the ST-LINK over USB directly. It does not use a serial
port, so there is no port to choose.

For debugging with GDB, see the course project that needs it. On macOS,
use `arm-none-eabi-gdb` where course material says `gdb-multiarch`.

### 7. Open a serial terminal

1. Find the adapter's port:
   - Ubuntu or WSL2: `ls /dev/ttyUSB* /dev/ttyACM*` (usually
     `/dev/ttyUSB0`). `sudo dmesg | tail` after plugging it in also shows
     the name.
   - macOS: `ls /dev/cu.*` and look for `cu.usbserial-…`, `cu.SLAB_USBtoUART`
     or `cu.wchusbserial…` (usually `/dev/cu.usbserial-0001`). Use the `cu.`
     name, not the matching `tty.` one: `tty.` devices wait for a modem
     signal that USB-serial adapters don't send.
   - On any system, with the pyserial environment from step 4 active,
     `python -m serial.tools.list_ports -v` lists each port with the
     adapter's name (for example `CP2102 USB to UART Bridge Controller`).

2. Open it at 115200 baud, 8N1 (the course's default):

   ```bash
   picocom -b 115200 /dev/ttyUSB0    # macOS: /dev/cu.usbserial-0001 (yours may differ)
   ```

   To quit picocom: **Ctrl-A**, then **Ctrl-X**.

   The course firmware ends lines with `\r\n`, so no `--imap` option is
   needed. If output from other firmware runs down the screen like stairs
   (each line starting where the previous one ended), add
   `--imap lfcrlf`.

3. Test the adapter on its own, without the board: connect the adapter's
   TX pin to its own RX pin with one jumper wire, open picocom, and type.
   Each character should appear once. Remove the jumper afterwards.

pyserial has a terminal too, which works the same on every system:

```bash
python -m serial.tools.list_ports -v        # list serial ports
python -m serial.tools.miniterm /dev/ttyUSB0 115200   # macOS: /dev/cu.usbserial-…
```

To quit miniterm: **Ctrl-]**.

### 8. Check it works

```bash
cd ~/setup
python3 check_setup.py --part 1D
```

Every line should say `PASS`. The `board` line says `PASS` only while the
board is plugged in (and attached, on WSL2).

## Troubleshooting

- **OpenOCD: `open failed` or `unable to find a matching CMSIS-DAP / ST-LINK device`.**
  The board is not connected, or on WSL2 not attached (step 2.4). Run
  `lsusb` to see whether Linux sees it.
- **OpenOCD: `LIBUSB_ERROR_ACCESS`.** Your user may not open the ST-LINK.
  Check that `/usr/lib/udev/rules.d/60-openocd.rules` exists (it comes
  with the `openocd` package), then unplug and replug the board. On WSL2,
  run `sudo udevadm control --reload && sudo udevadm trigger`, then detach
  and attach again. On WSL2 this is expected right after step 3 if the
  ST-LINK was attached before `openocd` was installed: attach it again
  (step 3, "attach the devices again").
- **WSL2: `lsusb` no longer lists the board or adapter after
  `wsl --shutdown` or a reboot.** The `usbipd attach` windows stopped. Run
  the attach commands of step 2.4 again.
- **WSL2: the board disappears after flashing.** The ST-LINK reconnects
  when the chip resets. Attach it with `--auto-attach` (step 2.4).
- **`usbipd: error: Device is not shared`.** Run `usbipd bind` in an
  administrator PowerShell (step 2.3).
- **`usbipd: error: There is no WSL 2 distribution running`.** Open an
  Ubuntu terminal first, then attach.
- **picocom: `Permission denied` on `/dev/ttyUSB0`.** You are not in the
  `dialout` group yet. Do step 3 and log out and in (WSL2:
  `wsl --shutdown`).
- **picocom: `FATAL: cannot lock /dev/ttyUSB0`.** Another program has the
  port open. Close it (another picocom, a Python script, or a Windows
  terminal program before you attached the adapter).
- **No output in the terminal.** Check the wiring: TX to RX, RX to TX, and
  GND to GND. Press the board's black reset button to restart the program;
  picocom does not reset the board, so you may have missed the first
  lines.
- **Garbled characters.** Wrong baud rate. Use the rate the project
  states (115200 unless it says otherwise).
- **OpenOCD warns about old ST-LINK firmware.** Update it with ST's
  ST-LINK firmware upgrade tool (STSW-LINK007) on Windows or macOS.
