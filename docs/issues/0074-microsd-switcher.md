# 0074: cheap microSD switcher (Pi DUT card <-> USB-attached micro)

Status: open (design not started; owner added it to the list 2026-12-10).

## Request

Owner, 2026-12-10, verbatim: "Ok, add to your list: Designing a cheap and minimal microSD card switcher since the commercial ones are too expensive. It doesn't need USB: We can simply switch the microSD between the microSD edge connector we'd include on the PCB, and a header on the board using a simple pair switch thingo, I'm thinking. Then we just have a HIJACK line that lets a connected FPGA. If we have spare pins on the Mimas shield to control a card this way -- no matter how slow the signalling would have to be (within reason) when it's in HIJACK mode. Did we use up all the pins on the Mimas connectors? Or maybe actually, it's even easier: We switch the SD card between the Pi we're controlling and an arduino or some other super cheap thing that has SD card support. Maybe even an ESP32 or Arduino kind of thing. Then we can just talk to that via USB. That's better than messing with our nice finished shield PCB. What's a good super cheap micro that Jaycar would have that has USB for us to talk to it, and can talk to an SD card? PicoPi's another option, right? Like one of these? https://www.jaycar.com.au/seeed-studio-esp32-s3-board/p/XC5104"

## 2026-12-10: first answers (lead)

* Mimas pins: the shield pin plan v2 leaves **3 spares** (P13 B22, P13 A19, P13 B16 input-only; `docs/hardware/shield-pinplan.md`). An SD card in SPI mode needs 4 (CS, SCK, MOSI, MISO) + a HIJACK/select line, so the FPGA route does not fit without a pin-plan change. The owner prefers the USB-micro route, which leaves the shield alone.
* Shape (proposal): a microSD "edge" plug goes into the Pi's slot; the card sits in a socket on the switcher. A 2:1 analog switch made for SD (e.g. TI TS3A27518E, 6 channels, handles the Pi's 1.8 V UHS signalling) routes CLK/CMD/D0-D3 to the Pi or to the micro. A load switch power-cycles the card on every hand-over (card state is lost otherwise). Select line driven by the micro (from the host over USB).
* Micro: RP2040 / RP2350 (Pi Pico) or the XIAO ESP32-S3 (Jaycar XC5104, AUD 24.95). Both are USB full speed (12 Mbit/s): expect ~1 MB/s, fine for editing the boot partition, slow for writing whole images (8 GB ~ 2-3 h).
* Open for the owner: whole-image writes needed (then a USB 2.0 high-speed reader chip, as in SDWire) or boot-partition edits only.
