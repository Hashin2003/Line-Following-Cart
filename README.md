# Line Following Cart

A two-part mechatronics project (Team Tritans, Curtin University) for a white-line-following cart built on an Arduino Nano, controlled and monitored via a real-time desktop GUI.

## Overview

- **`revandfor/revandfor.ino`** — Arduino Nano firmware. Reads two IR sensors to follow a white line, drives the motors forward/reverse with configurable speed and turn-adjustment values, and communicates with the GUI over serial with start/stop and reverse control.
- **`M.py`** — Python (Tkinter + Matplotlib) desktop GUI for the ESP32/Arduino. Provides serial I/O, a circular speed gauge, and real-time IR sensor graphs.

## Features

- White-line-following using dual IR sensors (left/right)
- Start/stop and reverse control over serial
- Configurable forward/reverse speeds and strong/medium/weak turn adjustments
- Real-time GUI with live IR sensor graphs and animated speed gauges

## Requirements

**Arduino side:**
- Arduino IDE
- Arduino Nano (or compatible board)

**GUI side:**
- Python 3.x
- `pyserial`, `matplotlib` (Tkinter ships with standard Python)

Install GUI dependencies with:

```bash
pip install pyserial matplotlib
```

## Usage

1. Open `revandfor/revandfor.ino` in the Arduino IDE and upload it to the Arduino Nano.
2. Wire up the IR sensors, motor driver, and motors as defined by the pin assignments in `revandfor.ino`.
3. Run the GUI:

   ```bash
   python M.py
   ```

4. Connect to the correct serial port in the GUI, then use it to start/stop the cart, trigger reverse, and monitor live IR sensor readings.

## Built With

- Arduino (C++)
- Python, Tkinter, Matplotlib
