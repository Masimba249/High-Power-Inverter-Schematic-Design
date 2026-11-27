# High-Power Inverter Schematic Design

**10,000 W · 12 V DC → 120 V AC 60 Hz · pure sine wave · for home appliances**

This repository holds the design for a 10 kW inverter that turns a 12 V battery bank into 120 V AC with a pure sine-wave output. It includes the schematics, the full list of materials, and three layers of protection: **overload**, **short circuit** and **overheat**.

The Altium Designer project in this repository (`H-Bridge Controller.*`) is the **controller and gate-drive board**. The power stages, sensing and protection circuits it drives are documented in this README and drawn in [`docs/images/`](docs/images/).

> ⚠️ **Safety warning.** This design works with battery currents above 1,000 A and with a 200 V DC bus that can kill. Only qualified people should build or test it, using the precautions in [Build and test procedure](#9-build-and-test-procedure). It is a design reference, not a certified product. Before you connect it to a home's wiring, have it inspected and installed to local electrical code (in the US, NEC Article 690/705 and UL 1741/UL 458).

---

## Table of contents

1. [Key specifications](#1-key-specifications)
2. [System architecture](#2-system-architecture)
3. [Schematics](#3-schematics)
4. [Theory of operation](#4-theory-of-operation)
5. [Safety and protection features](#5-safety-and-protection-features)
6. [Bill of materials](#6-bill-of-materials)
7. [Battery, cabling and installation](#7-battery-cabling-and-installation)
8. [Efficiency and thermal budget](#8-efficiency-and-thermal-budget)
9. [Build and test procedure](#9-build-and-test-procedure)
10. [Design review notes and known issues](#10-design-review-notes-and-known-issues)
11. [Repository contents](#11-repository-contents)
12. [Regenerating the diagrams](#12-regenerating-the-diagrams)
13. [License](#13-license)

---

## 1. Key specifications

| Parameter | Value |
|---|---|
| Continuous output power | 10,000 W (resistive), 10 kVA |
| Surge power | 15,000 W for 5 s (motor starting) |
| Input voltage | 12 V nominal (10.5 V cut-off to 14.6 V maximum) |
| Input current at full load | ≈ 880 A at 12.8 V; ≈ 1,070 A at 10.5 V |
| Output voltage | 120 V AC ± 2 % RMS, 60 Hz ± 0.05 % (crystal-locked) |
| Output waveform | Pure sine, THD < 3 % (target) on linear loads |
| Output current | 83 A RMS continuous |
| Topology | Two-stage, high-frequency: 4 × push-pull DC-DC (12 V → 200 V DC) feeding an IGBT full bridge with unipolar SPWM and an LC filter |
| Switching frequency | 40 kHz per phase (DC-DC), 10 kHz carrier (SPWM) |
| Expected peak efficiency | ≈ 89 % (see [section 8](#8-efficiency-and-thermal-budget)) |
| No-load draw | ≈ 50 to 80 W (estimate) |
| Protection | Overload (I²t), short circuit (hardware latch < 2 µs + DESAT), over-temperature (NTC + 85 °C bimetal), battery under/over-voltage, DC bus over-voltage, input fuses, output breaker |
| Cooling | Forced air, 4 × 120 mm fans, temperature-controlled |
| Controller | ATmega8-16AU (16 MHz crystal) on the *H-Bridge Controller* PCB |

---

## 2. System architecture

![System block diagram](docs/images/01_system_block_diagram.png)

Power goes through two conversion stages:

1. **Stage 1, DC-DC boost (12 V → 200 V DC).** Four identical 2.5 kW push-pull converters run in parallel. Each has its own fuse, its own SG3525A PWM controller and its own ferrite transformer. Splitting the load four ways keeps each module's current to about 265 A, which ordinary TO-247 MOSFETs and ferrite cores can handle. It also means a single failed module does not take down the whole inverter.
2. **Stage 2, DC-AC (200 V DC → 120 V AC).** An IGBT full bridge, switched with unipolar sinusoidal PWM (SPWM), produces a three-level pulse train. An LC low-pass filter removes the 10 kHz switching content and leaves a clean 60 Hz sine wave.

The **H-Bridge Controller board** (this Altium project) generates the SPWM and sends it through ILD207T opto-isolators on connectors **J3** and **J4**. The **protection board** watches currents, voltages and temperatures. It can shut both stages down in hardware without waiting for the microcontroller.

**Why a high-frequency two-stage design rather than a 60 Hz transformer?** A 10 kVA 60 Hz transformer weighs 60–80 kg and needs about 1,500 A RMS through its 12 V primary. With the high-frequency design, the four ferrite transformers together weigh under 3 kg. The 12 V MOSFETs also carry close to DC current rather than a sine-wave current peaking at 2,000 A or more. As a result, conduction losses fall by about 4×.

---

## 3. Schematics

### 3.1 Controller and gate-drive board (Altium project in this repository)

The *H-Bridge Controller* schematic (`H-Bridge Controller.SchDoc`) consists of:

- **IC1 – ATmega8-16AU** with a 16 MHz crystal (Q1, C11/C12): generates the SPWM and handles monitoring.
- **IC2 – LM7805CT**: makes the 5 V logic supply from the 12 V input on **J5**.
- **IC3–IC6 – ILD207T** dual opto-couplers: provide galvanic isolation between the logic and the gate-drive side.
- **D1–D6 – BAT54HT1G** Schottky diodes, with C2/C4/C6/C9: bootstrap and supply diodes for the isolated high-side outputs.
- **J3 and J4**: gate-drive outputs for bridge leg A and bridge leg B.
- **J1 and J2**: I/O headers (ISP programming and signals).

![H-Bridge Controller schematic (Altium)](docs/images/controller_schematic_altium.png)

PCB layout (2-layer, `H-Bridge Controller.PcbDoc`):

![H-Bridge Controller PCB layout (Altium)](docs/images/controller_pcb_layout_altium.png)

### 3.2 Stage 1: push-pull DC-DC module (×4)

![Push-pull DC-DC module schematic](docs/images/02_dcdc_pushpull_module.png)

Key design values for one module:

| Item | Value | Notes |
|---|---|---|
| Power | 2.5 kW | 4 modules in parallel give 10 kW |
| Transformer | EE65/32/27, N87 ferrite, primary 2 + 2 turns copper foil, secondary 44 turns Litz | Ratio 1:22 gives 231 V open-circuit at 10.5 V input, leaving headroom to regulate to 200 V |
| Switching frequency | 40 kHz per phase (80 kHz oscillator) | RT = 17.4 kΩ, CT = 1 nF, RD = 100 Ω gives ≈ 0.4 µs dead time |
| Primary switches | 4 × IRFP4368PbF per side (8 per module) | 75 V, 1.85 mΩ; drain stress ≈ 2 × V_batt + spike, clamped by 5KP33A TVS |
| Gate driver | UCC27524, 4.7 Ω gate resistor per MOSFET | 5 A source and sink |
| Rectifier | 4 × RHRG3060 (600 V, 30 A, ultrafast) | Full bridge |
| Output filter | L1 = 47 µH / 20 A, C15 = 2 × 470 µF / 450 V | |
| Regulation | TL431 + PC817 opto feedback into SG3525A | Bus held at 200 V for any input from 10.5 to 14.6 V |
| Current limit | 0.1 mΩ shunt → INA240A1 → LM393 → SG3525A SD (pin 10) | 450 A peak, cycle by cycle |

### 3.3 Stage 2: IGBT full bridge, LC filter and AC output

![IGBT H-bridge, LC filter and output schematic](docs/images/03_hbridge_filter_output.png)

| Item | Value | Notes |
|---|---|---|
| DC link | 8 × 1000 µF / 450 V electrolytic + 4 × 2 µF / 630 V film | Handles the 120 Hz ripple current (≈ 30 A RMS) |
| Switches Q1–Q4 | 2 × IKW75N65EH5 in parallel per position (8 IGBTs) | 650 V, 75 A, with co-packaged diode |
| Gate drivers | 4 × UCC21750 isolated drivers, DESAT protection, +15 / −5 V | Driven from J3/J4 of the controller board |
| Modulation | Unipolar SPWM, 10 kHz carrier, 60 Hz reference | The output ripple appears at 20 kHz |
| Output filter | L1 = L2 = 300 µH (130 A peak, sendust/Kool Mµ core), Cf = 2 × 10 µF / 310 VAC MKP X2 | f_c ≈ 1.45 kHz |
| Output switching | K1, 2-pole 150 A contactor; CB1, 100 A 2-pole breaker | K1 opens on any fault |
| Surge suppression | MOV1 V150LA20AP | |
| Sensing | CS1 ACS770LCB-200B (current); PT1 120:9 V (voltage) | Both feed the controller ADC |

### 3.4 Protection circuits

![Protection circuits](docs/images/04_protection_circuits.png)

### 3.5 SPWM waveforms: how the pure sine wave is produced

![SPWM waveforms](docs/images/05_spwm_waveforms.png)

Panel 3 is a simulation (made by [`docs/generate_schematics.py`](docs/generate_schematics.py)) of the real 10 kHz SPWM passing through the 600 µH / 20 µF filter into a 10 kW resistive load. It gives 123 V RMS and 0.3 % THD. The simulation is idealised: it leaves out dead time, device voltage drops and non-linear loads. The real target is therefore THD < 3 %, which closed-loop voltage feedback from PT1 maintains.

---

## 4. Theory of operation

1. **Start-up.** Closing the battery switch charges the input capacitors through a 10 Ω / 25 W pre-charge resistor. After about 2 s a bypass contactor closes. The ATmega8 then checks that V_batt is between 10.5 and 14.6 V and that every NTC reads below 60 °C. Only then does it release the SG3525A shutdown pins. Each SG3525A soft-starts (C_SS = 10 µF) and the 200 V bus rises over roughly 0.5 s.
2. **Bus regulation.** Each SG3525A adjusts its duty cycle so that the TL431 sees 2.495 V at the divider (395 kΩ : 4.99 kΩ, which corresponds to 200 V). All four modules share the same feedback target, and their primary-side current limits keep the load shared between them.
3. **Sine-wave generation.** Timer1 on the ATmega8 runs in phase-correct PWM mode with TOP = 800, giving a 10 kHz carrier from the 16 MHz crystal. A 256-entry sine table is stepped with a phase accumulator so the output is exactly 60.00 Hz. Leg A follows +sin and leg B follows −sin (unipolar SPWM). The modulation index is adjusted from the PT1 RMS reading so the output stays at 120 V from no load to full load.
4. **Filtering.** The two 300 µH inductors and the 20 µF capacitor attenuate the 20 kHz ripple by about 45 dB. What remains at the output terminals is a clean sine wave.
5. **Output connection.** K1 closes only after the output voltage has been inside 120 V ± 5 % for 500 ms.

---

## 5. Safety and protection features

Protection is layered. Every fault is covered by a fast **hardware** path, and the firmware adds a slower, smarter path on top of it.

![Overload trip curve](docs/images/06_overload_trip_curve.png)

### 5.1 Overload protection

| Load (% of 83 A RMS) | Response |
|---|---|
| ≤ 105 % | Continuous operation |
| 110 % | Trip after 5 min |
| 125 % | Trip after 60 s |
| 150 % | Trip after 5 s (enough to start a motor, compressor or pump) |
| 160–170 % | Trip after 200 ms |
| ≥ 200 A instantaneous | Hardware latch (U10B), < 2 µs |

- **How it works:** CS1 (ACS770LCB-200B) → RC filter → ATmega8 ADC1. The firmware calculates RMS over each half-cycle and integrates I²t against the curve above.
- **Input side:** Each DC-DC module also limits its own current cycle by cycle (450 A peak via INA240A1 → LM393 → SG3525A SD). Overload on the 12 V side is therefore limited even if the firmware stops responding.
- **Recovery:** Automatic restart after 30 s, up to 3 attempts. After that the inverter stays latched off until it is reset manually.

### 5.2 Short-circuit protection

There are three independent layers, fastest first:

1. **IGBT desaturation (DESAT) detection** in each UCC21750 turns off the affected IGBT with a soft turn-off in under 1 µs.
2. **DC-link current latch:** a 2 mΩ shunt → RC (100 Ω / 1 nF) → LM393 comparator (0.5 V reference, which equals 250 A) clocks a 74HC74 flip-flop. Its Q̅ output blocks all four PWM signals through 74HC08 AND gates, and its Q output pulls down the SD pin of every SG3525A. Total response is under 2 µs, with no firmware involved. The microcontroller clears the latch only after the fault has gone away.
3. **Fuses and breaker:** 4 × 400 A MEGA fuses on the 12 V side (one per module) and a 100 A 2-pole breaker on the AC output.

### 5.3 Overheat protection

- **Sensors:** 4 × 10 kΩ NTC thermistors (NTCLE100E3103JB0), one on each DC-DC heatsink pair, one on the IGBT heatsink and one on the output inductors.

| Heatsink temperature | Response |
|---|---|
| > 45 °C | Fans on (PWM) |
| > 60 °C | Fans at full speed |
| 75–85 °C | Output power derated linearly |
| ≥ 85 °C | Shutdown |
| < 60 °C | Automatic restart |

- **Backup:** 4 × KSD301 85 °C normally-closed bimetal thermostats, wired in series with the gate-driver supply. If the firmware or an NTC fails, the gate-driver power is physically removed, so every switch turns off.

### 5.4 Additional protections

| Condition | Threshold | Action |
|---|---|---|
| Battery under-voltage | < 10.5 V for 5 s (alarm at 11.0 V) | Shutdown; restart above 12.5 V |
| Battery over-voltage | > 15.5 V | Shutdown |
| DC bus over-voltage | > 240 V | Hardware shutdown via SG3525A SD |
| Output over/under-voltage | Outside 108–132 V for 1 s | K1 opens |
| Reverse battery polarity | n/a | MEGA fuses blow (a reverse-polarity contactor is optional) |
| Ground fault | n/a | Use GFCI receptacles/breakers in the sub-panel; bond N–G only at the panel |

---

## 6. Bill of materials

Prices change constantly, so only the controller board, which is exported from Altium, includes supplier prices. Quantities are for one complete 10 kW inverter.

### 6.1 Controller board (from `Project Outputs for H-Bridge Controller/H-Bridge Controller BOM.xlsx`)

| Designator | Qty | Manufacturer part number | Manufacturer | Description | Supplier (part no.) | Unit price (USD) |
|---|---|---|---|---|---|---|
| IC1 | 1 | ATMEGA8-16AU | Microchip | 8-bit AVR MCU, 8 KB flash, 16 MHz, TQFP-32 | Future Electronics (1038182) | 2.98 |
| IC2 | 1 | LM7805CT | onsemi / Fairchild | 5 V 1 A regulator, TO-220 | Avnet | 1.22 |
| IC3–IC6 | 4 | ILD207T | Vishay | Dual phototransistor opto-coupler, 4000 V RMS, SOIC-8 | Mouser (782-ILD207T) | 1.33 |
| D1–D6 | 6 | BAT54HT1G | onsemi | Schottky diode, SOD-323 | Farnell (1459033) | 0.17 |
| Q1 | 1 | 830003000 | Würth Elektronik | 16 MHz quartz crystal | Mouser (710-830003000) | 0.58 |
| C1 | 1 | EEE-FK1H101P | Panasonic | 100 µF 50 V aluminium electrolytic, SMD | Newark (85Y4872) | 0.68 |
| C2, C4, C6, C9 | 4 | EEE-1AA101WR | Panasonic | 100 µF 10 V aluminium electrolytic, SMD | Avnet (53W3749) | 0.12 |
| C3 | 1 | C1206C104K3RACTU | KEMET | 100 nF 25 V X7R, 1206 | Mouser (80-C1206C104K3R) | 0.11 |
| C5, C7, C8, C10 | 4 | C0805F103K5RACTU | KEMET | 10 nF 50 V, 0805 | Mouser (80-C0805F103K5R) | 0.33 |
| C11, C12 | 2 | GRM1885C1H220JA01D | Murata | 22 pF 50 V C0G, 0603 | Digikey (490-1411-1-ND) | 0.10 |
| C14 | 1 | EEE-FC1V101P | Panasonic | 100 µF 35 V aluminium electrolytic, SMD | Newark (85AK4201) | 0.75 |
| C15 | 1 | 0603YC104KAZ2A | Kyocera AVX | 100 nF 16 V X7R, 0603 | Digikey | 0.17 |
| R1, R4, R5, R6 | 4 | ERJ-2RKF10R0X | Panasonic | 10 Ω 1 %, 0402 | Newark (64R5245) | 0.004 |
| R2, R3, R7, R8 | 4 | ERJ-3EKF2200V | Panasonic | 220 Ω 1 %, 0603 | Newark (64R5328) | 0.005 |
| R11 | 1 | ERJ-8ENF10R0V | Panasonic | 10 Ω 1 %, 1206 (**see [issue 1](#10-design-review-notes-and-known-issues)**) | Newark (64R5428) | 0.018 |
| LED1 | 1 | HSMS-C190 | Broadcom | Red LED, SMD | Mouser (630-HSMS-C190) | 0.40 |
| J1–J4 | 4 | B3B-XH-A(LF)(SN) | JST | 3-pin XH header, 2.5 mm | Future Electronics (8262735) | 0.07 |
| J5 | 1 | 22-27-2021 | Molex | 2-pin header, 2.54 mm | Newark (74C1122) | 0.09 |

### 6.2 Stage 1: DC-DC modules (quantities for all 4 modules)

| Ref (per module) | Qty total | Part | Description |
|---|---|---|---|
| U1 | 4 | SG3525AN / SG3525ADWR2G | Voltage-mode push-pull PWM controller |
| U2 | 4 | UCC27524DR | Dual 5 A low-side gate driver |
| QA, QB | 32 | IRFP4368PbF | N-MOSFET 75 V, 1.85 mΩ, TO-247 (8 per module) |
| R_g | 32 | 4.7 Ω, 0.25 W, 1206 | Gate resistors |
| R_gs | 32 | 10 kΩ, 0805 | Gate pull-downs |
| T1 | 4 | EE65/32/27 core set, TDK/EPCOS N87 (B66387G0000X187) + bobbin | Custom wound: primary 2 + 2 T copper foil 0.3 × 40 mm, secondary 44 T Litz (≈ 4 mm² equivalent) |
| D3–D6 | 16 | RHRG3060 | Ultrafast rectifier 600 V 30 A, TO-247 |
| L1 | 4 | 47 µH / 20 A | Toroid output choke (e.g. Kool Mµ 77439) |
| C1–C10 | 40 | Panasonic EEU-FR1E222 | 2200 µF 25 V low-ESR electrolytic |
| C11–C14 | 16 | 4.7 µF 63 V | Polypropylene film (e.g. WIMA MKS4) |
| C15 | 8 | 470 µF 450 V snap-in | Secondary bulk capacitor |
| D1, D2 | 8 | 5KP33A | 5 kW TVS clamp |
| Snubber | 8 + 8 | 10 Ω 5 W + 22 nF 100 V film | RC snubber across each primary half |
| Rs | 4 | 100 µΩ, 4-terminal | Current shunt (e.g. Isabellenhütte BVS series) |
| U3 | 4 | INA240A1PWR | Current-sense amplifier (gain 20) |
| U4 | 4 | LM393DR | Over-current comparator |
| U5, U6 | 4 + 4 | TL431AIDBZR + PC817 | Bus-voltage feedback |
| RT, CT, RD, C_SS | 4 sets | 17.4 kΩ 1 %, 1 nF C0G, 100 Ω, 10 µF | SG3525A timing and soft start |
| Divider | 4 sets | 2 × 200 kΩ 1 % 0.5 W (HV) + 4.99 kΩ 1 % | Bus sense |
| Heatsink | 4 | ≥ 200 × 100 × 40 mm extruded aluminium, ≤ 0.25 °C/W with fan | One per module; insulating pads such as Bergquist SP-400 |

### 6.3 Stage 2: H-bridge, filter and output

| Ref | Qty | Part | Description |
|---|---|---|---|
| Q1–Q4 | 8 | IKW75N65EH5 | IGBT 650 V 75 A with co-pack diode, TO-247 (2 in parallel per position) |
| U20–U23 | 4 | UCC21750DWR | Isolated gate driver with DESAT and soft turn-off |
| PS1–PS4 | 4 | Murata MGJ2D121505SC | Isolated DC-DC, +15 / −5 V for each gate driver |
| C20–C27 | 8 | 1000 µF 450 V snap-in, 105 °C | DC-link bulk capacitors |
| C28–C31 | 4 | 2 µF 630 V polypropylene film | DC-link high-frequency decoupling |
| R_bleed | 2 | 47 kΩ 5 W, in parallel | DC-link bleeder (τ ≈ 190 s; below 60 V in about 4 min, so always measure before touching) |
| R_DC | 1 | 2 mΩ 5 W, 4-terminal | DC-link short-circuit shunt |
| L1, L2 | 2 | 300 µH, 130 A peak | Output inductors, stacked sendust/Kool Mµ toroids (e.g. 3 × 0077908A7), 6 mm² wire |
| Cf | 2 | 10 µF 310 VAC MKP X2 | Output filter capacitors |
| K1 | 1 | 2-pole 150 A contactor, 12 V coil | Output disconnect |
| CB1 | 1 | 100 A 2-pole DC/AC-rated breaker | Output protection |
| MOV1 | 1 | V150LA20AP | Output surge suppressor |
| CS1 | 1 | ACS770LCB-200B-PFF-T | ±200 A Hall-effect current sensor |
| PT1 | 1 | 120 V : 9 V, 1 VA PCB transformer | Isolated output-voltage sense |
| Heatsink | 1 | ≥ 300 × 150 × 50 mm, ≤ 0.15 °C/W with fan | IGBT heatsink |

### 6.4 Protection, sensing and auxiliary parts

| Ref | Qty | Part | Description |
|---|---|---|---|
| U10 | 1 | LM393DR | Short-circuit (U10A) and instantaneous over-current (U10B) comparators |
| U11 | 1 | SN74HC74DR | Fault latch |
| U12 | 1 | SN74HC08DR | PWM gating (4 AND gates) |
| Q10 | 4 | 2N3904 | SG3525A SD drivers |
| NTC1–NTC4 | 4 | NTCLE100E3103JB0 | 10 kΩ NTC thermistor, B = 3977 |
| TS1–TS4 | 4 | KSD301 85 °C N.C. | Bimetal thermal cut-outs |
| FAN1–FAN4 | 4 | 120 mm 12 V ball-bearing fan, ≥ 100 CFM | Forced-air cooling |
| Q11 | 1 | IRLZ44N + 1N5819 | Fan PWM driver and flyback diode |
| Divider | 2 sets | 1 % resistors | V_batt and V_bus sense into the ADC |
| Misc. | — | 100 Ω, 1 kΩ, 4.7 kΩ, 9.1 kΩ resistors; 1 nF and 10 nF C0G capacitors | Filters, references and pull-ups |

### 6.5 Battery side, wiring and enclosure

| Item | Qty | Specification |
|---|---|---|
| Battery switch | 2 | Heavy-duty battery disconnect, ≥ 600 A continuous each (each feeds 2 modules) |
| Pre-charge | 1 | 10 Ω 25 W resistor + 12 V relay; 500 A bypass contactor (or one per switch) |
| F1–F4 | 4 | 400 A MEGA/AMI fuse + holder, 32 V DC (one per module) |
| Main battery cable | 4 + 4 | 4/0 AWG (107 mm²) fine-strand welding cable, ≤ 1.5 m, one positive and one negative per module |
| Lugs | 16 | 4/0 AWG tinned copper, 3/8" stud, crimped and heat-shrunk |
| DC busbar | 2 | Copper bar 50 × 6 mm, insulated, ≥ 1200 A |
| AC output wiring | — | 4 AWG THHN (L, N) + 6 AWG ground to the sub-panel |
| Enclosure | 1 | Steel or aluminium, ≥ 600 × 400 × 250 mm, IP20 indoors, with filtered air inlets |
| Battery bank | 1 | 12.8 V LiFePO4, ≥ 1000 Ah (≈ 12.8 kWh), BMS rated ≥ 1200 A continuous |

---

## 7. Battery, cabling and installation

- **Current is the main problem at 12 V.** At full load the battery delivers about 880–1,070 A. A 1 mΩ resistance anywhere in the path (a loose lug, for example) dissipates about 1 kW. Torque every connection to specification, and check them with a thermal camera at 25 %, 50 % and 100 % load.
- **Cable sizing.** With four separate 4/0 AWG runs of 1.5 m, each carrying ≈ 265 A, the drop is about 0.13 V. Keep the battery within 1.5 m of the inverter.
- **Battery chemistry.** Lead-acid cannot supply this current without severe voltage sag. Use LiFePO4 with a BMS rated above the peak current. If several batteries are paralleled, give each one its own fuse.
- **Grounding.** Bond the chassis to the battery negative and to the AC equipment ground. The 200 V DC bus floats, isolated from both. Connect to the house only through a listed transfer switch or interlock, never directly into a live utility circuit.

---

## 8. Efficiency and thermal budget

Estimated losses at 10 kW output:

| Block | Loss (W) | Notes |
|---|---|---|
| Primary MOSFETs (32×) | ≈ 250 | Conduction ≈ 5.4 W each, plus switching |
| Transformers (4×) | ≈ 120 | Core + copper |
| Rectifiers + chokes | ≈ 100 | |
| Battery-side copper (cable, shunt, fuse, busbar) | ≈ 200 | ≈ 0.2 mΩ total at ≈ 1000 A |
| IGBT bridge (8×) | ≈ 200 | V_ce(sat) ≈ 1.6 V + switching at 10 kHz |
| Output filter + sensing + fans + control | ≈ 100 | |
| **Total** | **≈ 1,000–1,250** | **Efficiency ≈ 89 %** |

All of this heat has to leave the enclosure through the four 120 mm fans. Size the heatsinks to keep junctions below 125 °C at an ambient temperature of 40 °C.

---

## 9. Build and test procedure

1. **Controller board alone.** Power J5 from a 12 V bench supply limited to 200 mA. Check the 5 V rail. Program the ATmega8 through the ISP header and confirm the SPWM on an oscilloscope (10 kHz carrier, 60.00 Hz modulation).
2. **One DC-DC module.** Use a 12 V supply limited to 10 A and a 100 W, 200 V-rated resistive load. Check the dead time (≥ 300 ns), drain ringing (< 50 V peak) and regulation at 200 V. Increase the load in steps while monitoring the heatsink NTC.
3. **Four modules.** Confirm the current is shared within ±10 %, measured on each module's shunt.
4. **H-bridge.** First run it from a 30 V bench supply instead of the 200 V bus, then use a variac-fed bus or a bulb-limited supply. Confirm the DESAT trip by switching into a deliberately shorted load at low voltage.
5. **Full system.** Load in steps of 1, 2.5, 5, 7.5 and 10 kW, using resistive heaters followed by a motor load. Record efficiency, THD (with a power analyser) and temperatures. Hold at 10 kW for 1 hour to verify thermal stability.
6. **Protection tests.** Overload (12 kW, which must trip at the expected time), short circuit (must clear within µs with no damage), over-temperature (block the fans, which must derate and then shut down), and battery under- and over-voltage.

---

## 10. Design review notes and known issues

These are findings from reviewing the Rev 1 controller board files in this repository:

1. **R11 is too small for LED1.** R11 is 10 Ω (ERJ-8ENF10R0V). From 5 V that pushes about 300 mA through LED1 (HSMS-C190, rated 20 mA), so the LED will fail. Change R11 to **150–220 Ω**.
2. **LM7805CT is marked *Obsolete* in the BOM,** and its line subtotal (370.28) implies about 300 pieces, which looks like a quantity error. Use **L7805CV** (ST) or **LM7805CT/NOPB**, which are both still in production.
3. **GRM1885C1H220JA01D** (C11/C12) is marked *Not Recommended for New Design*. A drop-in replacement is **GRM1885C1H220JA01J**.
4. **The ILD207T opto-couplers are slow.** They are phototransistor types with rise and fall times of several µs. They are fine as logic isolation feeding the UCC21750 drivers, but they should **not drive IGBT gates directly** at 10 kHz, because the switching losses and shoot-through risk would be too high. Keep the SPWM carrier at 10 kHz or below with this board, or switch to a high-speed opto/digital isolator (e.g. 6N137 or ISO7721) in Rev 2.
5. **ADC inputs are not connected yet.** In Rev 1, PC0–PC5, ADC6 and ADC7 on the ATmega8 are left unconnected. Rev 2 needs to route V_out, I_out, V_bus, V_batt and the four NTC channels (see [section 5](#5-safety-and-protection-features)), add the fault input on INT0 (PD2), and add the fan PWM output.
6. **12 V is a hard input voltage for 10 kW.** The design works, but every milliohm matters and the battery bank and cabling are large and expensive. If the system voltage can be changed, a **48 V** bank cuts every input-side current by 4× (to ≈ 260 A). It also allows 150 V MOSFETs in the DC-DC stage and greatly simplifies fusing and cabling. The architecture stays the same; only the transformer ratio (≈ 1:5.5) changes.

---

## 11. Repository contents

| Path | Contents |
|---|---|
| `H-Bridge Controller.PrjPcb` | Altium Designer project file |
| `H-Bridge Controller.SchDoc` / `.SchLib` | Controller schematic and symbol library |
| `H-Bridge Controller.PcbDoc` / `.PcbLib` | Controller PCB layout and footprint library |
| `H-Bridge Controller.BomDoc` | Altium ActiveBOM document |
| `CAMtastic1.Cam` | CAM / fabrication output |
| `Project Outputs for H-Bridge Controller/` | BOM (`.xlsx`), DRC report, net/component reports |
| `Project Logs for H-Bridge Controller/` | Altium ECO logs |
| `History/` | Altium local history backups |
| `docs/images/` | All schematic and diagram images used in this README |
| `docs/generate_schematics.py` | Script that draws the power-stage and protection schematics |

---

## 12. Regenerating the diagrams

The power-stage, protection and waveform images are generated from code, so they can be revised and versioned alongside the design:

```bash
pip install schemdraw matplotlib numpy
python docs/generate_schematics.py
```

The two controller-board images (`controller_schematic_altium.png` and `controller_pcb_layout_altium.png`) are screenshots taken from Altium Designer.

---

## 13. License

Released under the [Apache License 2.0](LICENSE).
