# The sensor board onto the Pi: steps for Scott

For the next task, not before chat says so. Two settings and one restart, once. Bluetooth stays.

**Before:** all six sensors tested on the PC. Enable off, handover off.

1. In a terminal on the PC: `ssh fleet-brain`, then `sudo raspi-config`.
2. Choose **Interface Options**, then **Serial Port**.
3. "Would you like a login shell to be accessible over serial?" **No**.
4. "Would you like the serial port hardware to be enabled?" **Yes**. Then Finish. If it offers to reboot now: **No**.
5. **Restart the Pi, only on Scott's yes:** enable off and handover off; the packs stay in.
6. Code checks, reading only: `/dev/serial0` is there, no login runs on it, power is good.
7. "Shut the Pi down" on the page. Rear pack out, front pack out.
8. USB cable out of the sensor board. Its Pi header onto the Pi's pins **4, 6, 8, 10**, 5 V at pin 4. **One pin off puts 5 V where it does not belong: look twice, or send a photo.**
9. Front pack in, rear pack in. Hands clear.
10. Code sets `"source": "/dev/serial0"` in `config/sonar.json` and asks before it restarts the fleet program. The rule stays off.
11. On the page, the panel no longer says STAND-IN VALUES. A hand in front of each sensor in turn moves the right number.

To undo it: the same menu, login shell **Yes**; `"source": "stand-in"`.
