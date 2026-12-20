# Firmware history

Earlier versions of the Pulse Box firmware, kept for reference. The current
firmware is [`../pulse_box/pulse_box.ino`](../pulse_box/pulse_box.ino) (v9).
To upload one of these, copy it into a folder with the same name as the file
(the Arduino IDE needs that).

| Version | What changed |
|---|---|
| `v1_emg_button.ino` | Early version: clench sends `TRIGGER`, relax sends `RELEASE`, for the Dino game script |
| `v5_emg_button.ino` | Pin mapping updated for the PULSE HAT v1 board (LO+ on D11, LO- on D10) |
| `v7_emg_button.ino` | Exact 1000 Hz sampling and a 50/60 Hz notch filter to remove mains hum |
| `v8_pulse_box.ino` | Live signal stream and browser calibration (saved in EEPROM) for Pulse Arcade |
| v9 (current) | Held clenches no longer drop out: release needs the signal to stay low for 130 ms |
