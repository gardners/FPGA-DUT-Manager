# 0074: cheap microSD switcher (Pi DUT card <-> USB-attached micro)

Status: handed over (owner 2026-12-13: "ignore all that, it's another minion's job"); not worked on in this session.

## Request

Owner, 2026-12-10, verbatim: "Ok, add to your list: Designing a cheap and minimal microSD card switcher since the commercial ones are too expensive. It doesn't need USB: We can simply switch the microSD between the microSD edge connector we'd include on the PCB, and a header on the board using a simple pair switch thingo, I'm thinking. Then we just have a HIJACK line that lets a connected FPGA. If we have spare pins on the Mimas shield to control a card this way -- no matter how slow the signalling would have to be (within reason) when it's in HIJACK mode. Did we use up all the pins on the Mimas connectors? Or maybe actually, it's even easier: We switch the SD card between the Pi we're controlling and an arduino or some other super cheap thing that has SD card support. Maybe even an ESP32 or Arduino kind of thing. Then we can just talk to that via USB. That's better than messing with our nice finished shield PCB. What's a good super cheap micro that Jaycar would have that has USB for us to talk to it, and can talk to an SD card? PicoPi's another option, right? Like one of these? https://www.jaycar.com.au/seeed-studio-esp32-s3-board/p/XC5104"

## 2026-12-10: first answers (lead)

* Mimas pins: the shield pin plan v2 leaves **3 spares** (P13 B22, P13 A19, P13 B16 input-only; `docs/hardware/shield-pinplan.md`). An SD card in SPI mode needs 4 (CS, SCK, MOSI, MISO) + a HIJACK/select line, so the FPGA route does not fit without a pin-plan change. The owner prefers the USB-micro route, which leaves the shield alone.
* Shape (proposal): a microSD "edge" plug goes into the Pi's slot; the card sits in a socket on the switcher. A 2:1 analog switch made for SD (e.g. TI TS3A27518E, 6 channels, handles the Pi's 1.8 V UHS signalling) routes CLK/CMD/D0-D3 to the Pi or to the micro. A load switch power-cycles the card on every hand-over (card state is lost otherwise). Select line driven by the micro (from the host over USB).
* Micro: RP2040 / RP2350 (Pi Pico) or the XIAO ESP32-S3 (Jaycar XC5104, AUD 24.95). Both are USB full speed (12 Mbit/s): expect ~1 MB/s, fine for editing the boot partition, slow for writing whole images (8 GB ~ 2-3 h).
* Open for the owner: whole-image writes needed (then a USB 2.0 high-speed reader chip, as in SDWire) or boot-partition edits only.

## 2026-12-10: owner: design our own board, DigiKey parts, hand-solderable
Owner, verbatim: "Correction, this board, since the other one's not in stock: https://www.jaycar.com.au/duinotech-esp32-main-board-with-wi-fi-and-bluetooth/p/XC3800. Actually, if we need to design the board, anyway, let's just bite the bullet and use an ESP32 or whatever else you can find cheaply from Digikey, and ideally that can be hand soldered, e.g., castellated module. Similarly for the bus-switch. PCB needs to be 0.8mm thick. Unless we can find a suitable microSD breakout thing to connect to a standard 1.6mm thick PCB. Or can a Pi boot from a microSD that's on a header, so we don't even need to deal with the crazy 0.8mm thick pcb thing?"

Lead's answers:
* A Pi boots only from its own SD slot (plus USB mass storage, network, NVMe on Pi 4/5); an SD card wired to the GPIO header is not a boot device. So something has to plug into the slot.
* That plug is a 0.8 mm PCB tongue (the SDWire design uses 0.8 mm, ENIG). JLC 2-layer 0.8 mm is a standard option, so the whole switcher can be one 0.8 mm board: tongue, Pico 2, switch, card socket. Off-the-shelf flex extenders (Adafruit 4395) still end in a socket, so they don't remove the 0.8 mm tongue.
* Micro: Raspberry Pi Pico 2 (SC1631, castellated, ~USD 6 at DigiKey, native USB, PIO for 4-bit SD). Simpler than an ESP32-S3 module (which needs its own USB connector, regulator and boot circuitry on our board). The XC3800 (classic ESP32, USB via a serial chip) is fine for a breadboard trial only.
* Switch: TI TS3A27518EPWR, TSSOP-24 (hand-solderable), 6 x 2:1, 1.65-3.6 V, SD/SDIO mux in its datasheet.
* Question for the owner: which Pi models are the DUTs? On a Pi 4/5, network boot (TFTP + NFS root from the bench server) removes the card switching altogether.

## 2026-12-10: owner: bootloader on the internal card, application from elsewhere; old Pis
Owner, verbatim: "https://forums.raspberrypi.com/viewtopic.php?t=197880.  Can we put the _bootloader_ on the internal SD, and then load the application from an external SD? Or can we put the Pi into a "network boot" mode, and supply the application to the helper when it tries to boot (again, possibly via a funky bootloader).  Assume I'm using whatever crappy old Pis I have floating around. Proabably 1s or 2s nor maybe 3s."

* The forum thread (Pi 3, 2017, locked) only asks; no working setup or staff answer. The ROM "secondary SD on GPIO 22-27" boot is not a usable route.
* Route A, network boot: an internal card holding only `bootcode.bin` makes the Pi fetch everything else by TFTP (DHCP + TFTP on the bench host), root over NFS. Pi 2 v1.1 / 3: expected to work (to test). Pi 3B+: in ROM. Pi 1: Model B/B+ has Ethernet via USB, untested here; Model A has no Ethernet.
* Route B, external card on GPIO: internal card keeps the boot files (firmware, kernel, config.txt); `dtoverlay=sdio` puts a second SD host on GPIO 22-27 and the root filesystem comes from that card (`root=/dev/mmcblk1p2`). The switcher then sits on a normal 1.6 mm board on the header: no 0.8 mm tongue. Changing the kernel still needs the internal card.
* Bare-metal applications: the internal card holds a chain-loader as kernel.img that fetches the real program (serial or network).

## 2026-12-10: owner: bare metal; would a Pi Zero do?
Owner, verbatim: "For the accelerator, would a Pi Zero work? Only 512MB RAM, but who cares, right? I guess we need ethernet ntough, so no cheese there... Q1: Bare metal to boot super fast into a small custom application."

* Q1 answered: bare metal, small custom application, fast boot.
* Pi Zero / Zero W / Zero 2 W need no Ethernet and no SD card: with no card, the boot ROM falls back to USB device boot, and the host runs `rpiboot -d <dir>` (raspberrypi/usbboot), which serves bootcode.bin, start.elf, config.txt and the bare-metal kernel.img over the OTG port. ClusterHAT uses this for its Zeros. A power cycle of the Zero reboots it into the same path; `rpiboot -l` keeps serving.
* So for the Zero: no card switching and no switcher board, only a USB data cable to the host (plus power control). Proposed next step: test with one Zero on the bench host.
