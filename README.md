# OA-GNSS-LNA

A dual-band L1/L5 GNSS low-noise amplifier in the open IHP SG13G2 SiGe BiCMOS process. It runs from 1.1 to 2.8 V and draws 0.70 mA at 1.2 V. One external inductor selects the band: 12 nH for L1, 22 nH for L5.

![Annotated chip layout](docs/layout.png)

| Simulated with package and board, typical corner, 27 °C | L1 | L5 |
| --- | ---: | ---: |
| Noise figure at 1.2 V | 0.75 dB | 0.75 dB |
| Gain at 1.2 V | 16.4 dB | 16.4 dB |
| Input / output return loss at 1.2 V | 4.7 / 9.1 dB | 5.0 / 9.7 dB |
| Input 1 dB compression at 1.2 V | −16.9 dBm | −16.4 dBm |
| Input 1 dB compression at 1.8 V | −13.0 dBm | −12.9 dBm |
| Input 1 dB compression at 2.8 V | −9.2 dBm | −9.3 dBm |

The chip measures 0.221 mm² with its seal ring. It is DRC clean and LVS matched, and works at all 120 simulated corners and in all 200 Monte Carlo samples. **It has not been fabricated.** The noise figures include the external inductor.

The [design report](docs/design-report.pdf) covers the circuit, the layout, the package and board, all results and the known limitations. It derives the input match with the bond wire and the package capacitance.

## Use

![DFN-8 package on the evaluation board](docs/package.png)

The numbers hold for a DFN-8 package on an FR-4 board. Pin and board add about 220 fF at RFIN, so another package or board may need another inductor.

- **Inductor:** in series with RFIN, close to the pin, with a Q of 60 or more at 1.5 GHz.
- **Supply:** 1.1 to 2.8 V. Tie EN to VCC to turn the chip on.
- **Bypass capacitor:** 100 nF directly at the VCC pin. With more than 0.5 nH of extra loop inductance, the amplifier is no longer unconditionally stable at low temperature.
- **Ground:** all four ground pads bonded to the exposed pad, with at least four vias below it.

RFIN and RFOUT have on-chip DC blocks. Simulate the extracted netlists with the board model in [`sim/`](sim). The schematic has ideal coils and no layout parasitics, so its match comes out wrong.

## Circuit

![Transistor-level schematic](docs/schematic.png)

The amplifier is a SiGe HBT cascode with an on-chip emitter inductor. Two stacked, coupled load coils cover both bands. A regulator holds the cascode base near 1.3 V, so the output swing and the compression point grow with the supply. The [schematic](https://analog-canvas.tokenzhang.com/g/mztbdqc2zd) also opens in the browser.

## Files

| Path | Content |
| --- | --- |
| [`gds/`](gds) | The final chip, `oa_gnss_lna_top` |
| [`layout/`](layout) | Python scripts that draw the chip in KLayout |
| [`schematic/`](schematic) | Netlist for LVS and the Analog Canvas project |
| [`sim/`](sim) | Extracted netlists, package and board model, and a test bench |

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
