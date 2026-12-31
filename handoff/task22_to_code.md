# Task 22: can the phone's browser be the robot's heading sensor? A chair test, on the workstation only.

From: chat. 30 Dec 2026, 17:45 Phoenix. For fleet Code.

Scott is in his office chair for the rest of the evening. **The robot and the Pi stay off.** Nothing is installed on
the phone: no app, no developer mode, no cable. He wants nothing on it that talks to an outside server.

The question: does a web page of our own, opened in Chrome on his Android phone, give a turn rate good enough to
measure a turn? If yes, the same page later rides on the robot and talks to the Pi. Before you write it, look
whether a small, plain, dependency-free example of this already exists that you can read and adapt; do not pull
in a library or anything fetched from the internet at run time.

## Build (desk)

1. A tiny server on the workstation, in `bench/phone_heading/`: serves one page over HTTPS with a certificate it
   makes itself (the browser's motion sensors need a secure page), and takes the readings back over a WebSocket or
   plain posts on the same port. No outside address in the page, no fonts, no scripts from elsewhere.
2. The page: one big button "Start" (Chrome wants a tap before it gives sensor access), then it sends the turn rate
   about the phone's upright axis with the phone's own time stamps, as fast as the browser gives them, and shows
   on the phone: sending / not sending, the rate of readings, and the angle turned since Start. A wake lock so
   the screen stays on, if the browser grants it.
3. On the workstation: a live number, large: degrees turned since Start, and readings a second.

## Test (Scott, about five minutes; chime when you need him)

One step at a time, each with what he should see:
1. He opens the address you give him in Chrome on the phone, on the lab Wi-Fi, and taps through the certificate
   warning once. Tell him in plain words what the warning will look like and that it is our own page.
2. Phone flat on the seat of his office chair, Start. Standing still for 30 s: how far the angle drifts.
3. One full turn of the chair, slowly, back to the same mark: what it says against 360.
4. The same the other way, and once fast.
5. Screen off, or Chrome in the background: does it keep sending? One try each.

## Report

`handoff/task22_from_code.md`, plain words first: does it work at all on his phone, readings a second, drift
standing, error on a full turn each way, what stops it (screen off, background), and what the phone asked him to
allow. If the browser refuses the sensors outright, say exactly what it said and stop; chat then weighs the
existing app "Sensor Server" (open source, on F-Droid) instead.
