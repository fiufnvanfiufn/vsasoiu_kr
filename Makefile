# =====================================================================
# Курсовой проект ВС АСОИУ, группа ИУ5-51Б, вариант 19.
# Цели:
#   make asm     — сгенерировать microcode.hex и прошивки .hex/.bin
#   make verify  — cross-verification эталона и вывода ассемблера
#   make sim     — скомпилировать и прогнать оба самопроверяющих тестбенча
#   make interactive — интерактивный ввод X/V с реальной симуляцией
#   make all     — asm + verify + sim
#   make synth         — синтез через Yosys (если установлен)
#   make synth-xilinx  — синтез под Xilinx 7-series (оценка LUT/FF/RAM)
#   make clean         — удалить артефакты сборки
# =====================================================================
IVERILOG ?= iverilog
VVP      ?= vvp
PYTHON   ?= python3
BUILD    := build

.PHONY: all asm verify sim interactive synth synth-xilinx clean

all: asm verify sim

asm: $(BUILD)
	$(PYTHON) toolchain/assembler.py firmware/task3_binary.asm \
		-o firmware/task3_program --listing $(BUILD)/task3_listing.txt --quiet
	$(PYTHON) toolchain/assembler.py firmware/battery_monitor.asm \
		-o firmware/program --listing $(BUILD)/battery_listing.txt --quiet

verify: $(BUILD)
	$(PYTHON) toolchain/cross_verify.py | tee $(BUILD)/cross_verify.log

$(BUILD):
	mkdir -p $(BUILD)

sim: $(BUILD)
	$(IVERILOG) -g2005 -Wall -o $(BUILD)/tb_task3.vvp \
		rtl/alu_74381.v rtl/control_unit.v rtl/program_counter.v \
		rtl/memory_top.v rtl/register_file.v rtl/cpu_core.v \
		rtl/soc_top.v rtl/tb_task3.v
	$(VVP) $(BUILD)/tb_task3.vvp | tee $(BUILD)/tb_task3.log
	@grep -q "TB_TASK3: PASS" $(BUILD)/tb_task3.log
	$(IVERILOG) -g2005 -Wall -o $(BUILD)/tb_soc.vvp \
		rtl/alu_74381.v rtl/control_unit.v rtl/program_counter.v \
		rtl/memory_top.v rtl/register_file.v rtl/cpu_core.v \
		rtl/soc_top.v rtl/tb_soc.v
	$(VVP) $(BUILD)/tb_soc.vvp | tee $(BUILD)/tb_soc.log
	@grep -q "TB_SOC: PASS" $(BUILD)/tb_soc.log

interactive: asm
	$(PYTHON) toolchain/interactive_demo.py

synth: $(BUILD)
	@command -v yosys >/dev/null 2>&1 || \
		(echo "Yosys не установлен. Установите: sudo apt install yosys yosys-abc" && exit 1)
	yosys -s synth/synth.ys | tee $(BUILD)/synthesis.log

synth-xilinx: $(BUILD)
	@command -v yosys >/dev/null 2>&1 || \
		(echo "Yosys не установлен. Установите: sudo apt install yosys yosys-abc" && exit 1)
	yosys -s synth/synth_xilinx.ys | tee $(BUILD)/synthesis_xilinx.log

clean:
	rm -rf $(BUILD) *.vvp *.vcd
