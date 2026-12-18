# Task 1 report: repo created, Pi 3B `fleet-brain` provisioned

Written by Code 2026-12-17 17:10 Phoenix. No node was touched. No fleet code was written. Nothing installed on
the Pi beyond the stock image and its upgrades.

## Repo
- https://github.com/WhitneyDesignLabs/hovernode-fleet (public), branch `main`.
- First commit `df1ee0b` "Start hovernode-fleet: state page, task 1 directive, handoff brief, licence".
- Files: `README.md`, `LICENSE` (MIT, copied from `hoverboard-motor-node`), `.gitignore` (Python, editors,
  `*secret*`, `*.key`, `.env`), `requests-to-node/README.md`, `docs/handoff-brief-2026-12-17.md` (byte-identical
  copy, checked with `cmp`), plus `STATE.md` and the directive.
- Licence note: the node repo has three licences (MIT for code, CERN-OHL-P-2.0 for hardware, CC-BY-4.0 for
  documents and pictures). Only its `LICENSE` file (MIT) was copied, because this repo holds code. If documents
  or pictures ever land here, a `LICENSES.md` like the node repo's would be the fix.
- Commit identity: set in this repo only to `Whitney Design Labs <99104162+WhitneyDesignLabs@users.noreply.github.com>`,
  the identity the public node repo uses. The global Git identity carries a private e-mail address.
- Secret check before the push: searched the staged files for passwords, Wi-Fi keys, private and public keys,
  tokens, IP addresses and e-mail addresses. The only matches were the rules that forbid them.

## SD card
- Card: 128 GB SD (125.67 GB), Windows disk 3, one empty exFAT partition before writing. Scott said yes in words.
- Image: **Raspberry Pi OS Lite (64-bit), 2026-12-16** (Debian 13 trixie),
  `2026-12-16-raspios-trixie-arm64-lite.img.xz`, from the Imager OS list (`init_format: cloudinit-rpi`,
  unpacked SHA256 `ec68062d...a3bb08`). `issue.txt` on the card: "Raspberry Pi reference 2026-12-16".
- Tool: Raspberry Pi Imager v2.0.12 (already installed). Its command line (`rpi-imager.exe --cli ...
  \\.\PhysicalDrive3`, run elevated) exited with code 1 after 2 s, wrote nothing and printed nothing (it is a
  GUI-subsystem program). Rather than debug it through repeated UAC prompts, Scott wrote the card from the Imager
  window with **no customisation**; Imager verified the write.
- First-boot settings: today's method for this image is **cloud-init**: `user-data` and `network-config` on the
  boot partition (Imager's docs and the Raspberry Pi cloud-init announcement; the old `firstrun.sh` is only for
  `init_format: systemd` images such as Bookworm). The image's own files were entirely commented out; I replaced
  `user-data` and `network-config` with mine (hashes compared after copying, YAML parsed, LF line ends), then
  flushed and dismounted both volumes.
  - `user-data`: hostname `fleet-brain`; one user `pi` (password locked, passwordless sudo, groups including
    `dialout`, one `ssh_authorized_keys` entry); `enable_ssh: true`; `ssh_pwauth: false`; time zone
    America/Phoenix; locale en_US.UTF-8; keyboard us.
  - `network-config`: `eth0` DHCP through NetworkManager. No Wi-Fi.
  - The two files contain the public key only, and were never in the repo.

## The Pi
| | |
|---|---|
| Reach it | `ssh fleet-brain` (entry added to `~/.ssh/config`: HostName 192.168.1.14, HostKeyAlias fleet-brain, user pi) |
| Also | `fleet-brain.local` resolved from this PC on first try |
| User | `pi` (same as the X1 printer Pi 3B). Password locked; key only |
| Address | 192.168.1.14/24 by DHCP, gateway 192.168.1.1 |
| MAC (eth0) | b8:27:eb:8b:f0:21 |
| Model | Raspberry Pi 3 Model B Rev 1.2 |
| OS | Debian GNU/Linux 13 (trixie), Raspberry Pi reference 2026-12-16 |
| Kernel | 6.18.65+rpt-rpi-v8 aarch64 |
| Python | 3.13.5 |
| Memory | 904 MiB total, 758 MiB available at idle |
| Card | root 115 G, 2.8 G used, 108 G free; boot 505 M, 429 M free |
| `dialout` | yes, `pi` is in it |
| Time | America/Phoenix, NTP synchronised |
| Wi-Fi | `wlan0` present, unconfigured ("unavailable"); no Wi-Fi settings anywhere |
| Failed units | none |

Checked on the Pi: `sshd -T` gives `passwordauthentication no`, `kbdinteractiveauthentication no`; a
password-only login attempt from this PC is refused with "Permission denied (publickey)". cloud-init status: done.

`apt update` + `apt full-upgrade`: 4 packages (bluez, libbluetooth3, libtalloc2, libwbclient0). One restart; back
in about 40 s; logged in again by key.

`lsusb` baseline (nothing of ours plugged in):
```
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 002: ID 0424:9514 Microchip Technology, Inc. (formerly SMSC) SMC9514 Hub
Bus 001 Device 003: ID 0424:ec00 Microchip Technology, Inc. (formerly SMSC) SMSC9512/9514 Fast Ethernet Adapter
```

## Power (Scott asked to watch it: past brownouts)
After the restart: `vcgencmd get_throttled` = `0x0` (no under-voltage or throttling, now or since this boot),
core 1.2875 V, 42.9 C, no voltage lines in the kernel log. Limit: the journal kept only the current boot, so the
first boot (cloud-init, the card resize and the upgrade) cannot be checked after the fact. Every later task
should read `vcgencmd get_throttled` at the start and end, and especially once node chips draw from the Pi's USB.

## SSH key
`C:\Users\homet\.ssh\id_ed25519` (public half `id_ed25519.pub`, `SHA256:hT1+MfVL...`). It is the PC's default key,
already used for the X1 printer Pi (`pi@192.168.1.17`, reached with BatchMode and no `-i`) and for the other machines in
the PC's SSH config. The private key stays on the PC.

## Changes on this PC outside the repo
- `~/.ssh/config`: `fleet-brain` entry appended. Backup `~/.ssh/config.bak-2026-12-17`.
- `~/.ssh/known_hosts`: removed three stale entries for 192.168.1.14 (ed25519, rsa, ecdsa; already present in the
  15 Nov backup, so from an earlier device that had that address) and added the Pi under `fleet-brain`.
  Backup `~/.ssh/known_hosts.bak-2026-12-17`. Before removing them I confirmed the new Pi with a throwaway login
  that stored no key: hostname, model, MAC and image date all matched, and its ED25519 fingerprint
  (`SHA256:Vg0KogyO...`) matched the one offered.

## Odd things, and questions on the directive
1. **Time zone.** The directive said "match his other Pis, or America/Chicago". The X1 Pi is America/Phoenix, so
   the card says Phoenix, though the Pi sits in Arkansas. One command changes it if Central is wanted.
2. **Address.** 192.168.1.14 comes from DHCP. A reservation on the router for b8:27:eb:8b:f0:21 would keep
   `ssh fleet-brain` working; otherwise the HostName in the SSH config may need changing (the host key check uses
   the alias, so it will not break if the address moves). The X1 notes say mDNS from this PC is intermittent,
   which is why the entry uses the address and not `fleet-brain.local`.
3. **Imager command line on Windows** failed silently (exit 1). Not needed now; worth knowing before scripting it.
4. The directive said the card was in the reader at the start; it was not seen until Scott reseated it.
5. The node repo `CNC-fusion-bridge` already had uncommitted changes when this task began, including the brief
   itself, which is untracked there. I only read from it.
6. The X1 printer Pi at 192.168.1.17 did not answer SSH from this PC today (probably off, or at the other lab).
   Not needed by this task.
7. Passwordless sudo for `pi` comes from the cloud-init user (a locked password cannot sudo otherwise). That is
   the same as stock Pi OS.
