# Run inside IIC-OSIC-TOOLS with the IHP SG13G2 PDK selected (PDK_ROOT, PDK).
TECH := $(PDK_ROOT)/$(PDK)/libs.tech/klayout/tech
KLAYOUT := klayout -n sg13g2 -zz
CHIP := build/oa_gnss_lna.gds

$(CHIP): layout/chip.py layout/coils.py layout/ground.py build/core.gds
	$(KLAYOUT) -rd core=build/core.gds -rd out=$@ -r $<

build/core.gds: layout/core.py layout/coils.py layout/draw.py layout/ground.py
	mkdir -p build
	$(KLAYOUT) -rd out=$@ -r $<

.PHONY: drc lvs sim clean
drc: $(CHIP)
	python3 $(TECH)/drc/run_drc.py --path=$< --topcell=oa_gnss_lna_top --run_dir=build/drc --mp=8 --density_thr=4 --antenna

lvs: $(CHIP)
	python3 $(TECH)/lvs/run_lvs.py --layout=$< --netlist=schematic/oa_gnss_lna.cdl --topcell=oa_gnss_lna_top \
		--run_dir=build/lvs --run_mode=deep --disable_tap_extraction

sim:
	python3 sim/run.py

clean:
	rm -rf build
