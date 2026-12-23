# OA-GNSS-LNA

A dual-band L1/L5 GNSS low-noise amplifier in the open IHP SG13G2 SiGe BiCMOS process. It runs from 1.1 to 2.8 V and draws 0.70 mA at 1.2 V. One external inductor selects the band: 15 nH for L1, 27 nH for L5.

![Annotated chip layout](docs/layout.png)

| Post-layout simulation, typical corner, 27 °C | L1 | L5 |
| --- | ---: | ---: |
| Noise figure at 1.2 V | 0.75 dB | 0.82 dB |
| Gain at 1.2 V | 16.6 dB | 17.4 dB |
| Input / output return loss at 1.2 V | 7.9 / 8.7 dB | 9.4 / 10.1 dB |
| Input 1 dB compression at 1.2 V | −17.3 dBm | −17.4 dBm |
| Input 1 dB compression at 1.8 V | −13.3 dBm | −13.8 dBm |
| Input 1 dB compression at 2.8 V | −9.5 dBm | −10.1 dBm |

The chip measures 0.221 mm² with its seal ring. It is DRC clean and LVS matched, and works at all 120 simulated corners and in all 200 Monte Carlo samples. **It has not been fabricated.** The noise figures include the external inductor.

The [design report](docs/design-report.pdf) covers the circuit, the layout, all results and the known limitations.

## Use

RFIN needs a series inductor, 15 nH for L1 or 27 nH for L5. Without it the input is not matched: S11 is about −0.5 dB and the gain is 8 to 10 dB lower. Keep the supply between 1.1 and 2.8 V, and tie EN to VCC to turn the chip on. RFIN and RFOUT have on-chip DC blocks.

Simulate the extracted netlists in [`sim/`](sim), not the schematic. The layout adds about 0.27 pF at the input and the coils have loss. A schematic with ideal coils lacks both, so its match comes out wrong.

The simulations include the extracted wiring, coils from 3D EM simulation, assumed bond wires and the losses of the external inductor. They do not yet include package leads, coupling between bond wires, board traces, vias and the supply decoupling network.

## Circuit

![Transistor-level schematic](docs/schematic.png)

The amplifier is a SiGe HBT cascode with an on-chip emitter inductor. Two stacked, coupled load coils cover both bands. A regulator holds the cascode base near 1.3 V, so the output swing and the compression point grow with the supply. The [schematic](https://analog-canvas.tokenzhang.com/g/mztbdqc2zd) also opens in the browser.

## Files

| Path | Content |
| --- | --- |
| [`gds/`](gds) | The final chip, `oa_gnss_lna_top` |
| [`layout/`](layout) | Python scripts that draw the chip in KLayout |
| [`schematic/`](schematic) | Netlist for LVS and the Analog Canvas project |
| [`sim/`](sim) | Extracted netlists with EM-fitted coils, and a test bench |

## Rebuild

Run inside [IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) with the SG13G2 PDK selected.

```sh
make            # draw build/oa_gnss_lna.gds
make drc lvs    # check it with the PDK decks
make sim        # gain, noise figure and matching at 1.2 V
```

`sim/run.py --help` lists supply, temperature and process corners. Use `--fast` for sweeps.

## License

Copyright 2026 Zhishuai Zhang. [Apache-2.0](LICENSE), like the IHP Open PDK whose cells the layout uses.
