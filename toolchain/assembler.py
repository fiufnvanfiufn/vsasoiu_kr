#!/usr/bin/env python3
"""
Универсальный кросс-ассемблер и генератор ПЗУ микропрограмм.
Курсовой проект ВС АСОИУ, группа ИУ5-51Б, вариант 19.

Поддерживает:
  - Задачу на «3» (№17: перевод числа в двоичный массив в RAM)
  - Задачу на «4» (№24: Battery Monitor через MMIO)

Архитектура: АЛУ 74381 + двухуровневая дешифрация команд (ПЗУ программ +
ПЗУ микропрограмм), 4-битные данные, 8-битные команды.
"""
import argparse
import re
import sys
from pathlib import Path

# Коды операций (КОП, 4 бита — старшая тетрада команды)
OPCODES = {
    "NOP":    0x0,  # 0000: Пустая операция (16 безопасных микротактов)
    "LOAD":   0x1,  # 0001: RegA <= Data
    "ADD":    0x2,  # 0010: RegA <= RegA + Data (АЛУ 74381: S=011, Cn=0)
    "SUB":    0x3,  # 0011: RegA <= RegA - Data, флаг LE = (A <= Data)
    "POST":   0x4,  # 0100: Самотестирование АЛУ 74381 при старте
    "OUT":    0x5,  # 0101: RegOUT <= RegA
    "JMP":    0x6,  # 0110: Безусловный переход на чётный адрес (Addr * 2)
    "JLE":    0x7,  # 0111: Переход, если flag_le == 1 (Addr * 2)
    "IN_ADC": 0x8,  # 1000: RegA <= MMIO_ADC (задача №24)
    "AND":    0x9,  # 1001: RegA <= RegA & Data, flag_le = (результат == 0)
    "LDM":    0xA,  # 1010: RegA <= RAM[Addr] (задача №17)
    "STM":    0xB,  # 1011: RAM[Addr] <= RegA (задача №17)
}

MASK4 = 0xF
MAX_JUMP_TARGET = 30  # {3'b000, 4-битный операнд, 1'b0} => максимум 30


def uword(s=0, cn=0, ld_a=0, ld_b=0, ld_out=0, ld_pc=0, ld_pc_le=0,
          ld_flag=0, src_sel=0, ram_we=0):
    """Формирует 16-разрядное управляющее слово ПЗУ микропрограмм."""
    return (
        (s & 0b111)                 # [2:0]   ALU_S
        | ((cn & 1) << 3)           # [3]     ALU_CN
        | ((ld_a & 1) << 4)         # [4]     LD_A
        | ((ld_b & 1) << 5)         # [5]     LD_B
        | ((ld_out & 1) << 6)       # [6]     LD_OUT
        | ((ld_pc & 1) << 7)        # [7]     LD_PC (JMP)
        | ((ld_pc_le & 1) << 8)     # [8]     LD_PC_LE (JLE)
        | ((ld_flag & 1) << 9)      # [9]     LD_FLAG
        | ((src_sel & 0b11) << 10)  # [11:10] SRC_SEL
        | ((ram_we & 1) << 12)      # [12]    RAM_WE
    )


SAFE_UWORD = uword()  # 0x0000 — безопасная микрокоманда


def generate_microcode_rom():
    """Генерирует ПЗУ микропрограмм: 256 слов по 16 бит."""
    rom = [SAFE_UWORD] * 256

    def set_uprog(kop, steps):
        for step, word in steps.items():
            rom[(kop << 4) | (step & 0xF)] = word

    # 0x1 LOAD Data: RegA <= Data (через RegB и АЛУ)
    set_uprog(OPCODES["LOAD"], {
        0: uword(s=0b000, ld_a=1, ld_b=1, src_sel=0),
        1: uword(s=0b011, cn=0),
        2: uword(s=0b011, cn=0, ld_a=1),
    })

    # 0x2 ADD Data: RegA <= RegA + Data
    set_uprog(OPCODES["ADD"], {
        0: uword(ld_b=1, src_sel=0),
        1: uword(s=0b011, cn=0),
        2: uword(s=0b011, cn=0, ld_a=1),
    })

    # 0x3 SUB Data: flag_le = (RegA <= Data), затем RegA <= RegA - Data
    set_uprog(OPCODES["SUB"], {
        0: uword(ld_b=1, src_sel=0),
        1: uword(s=0b010, cn=1, ld_flag=1),
        2: uword(s=0b010, cn=1, ld_a=1),
    })

    # 0x4 POST: самотестирование АЛУ 74381 (вывод 0 -> 1 -> F -> E в RegOUT)
    set_uprog(OPCODES["POST"], {
        0:  uword(s=0b000, ld_a=1, ld_b=1),
        1:  uword(s=0b000, ld_out=1),
        4:  uword(s=0b011, cn=1, ld_a=1),
        5:  uword(s=0b011, cn=0, ld_out=1),
        8:  uword(s=0b111, ld_a=1),
        9:  uword(s=0b111, ld_out=1),
        12: uword(s=0b010, cn=0, ld_a=1),
        13: uword(s=0b011, cn=0, ld_out=1),
    })

    # 0x5 OUT: RegOUT <= RegA (RegB <= 0, RegOUT <= RegA + 0)
    set_uprog(OPCODES["OUT"], {
        0: uword(ld_b=1, src_sel=0),
        1: uword(s=0b011, cn=0, ld_out=1),
    })

    # 0x6 JMP Addr: безусловный переход на 0-м микротакте
    set_uprog(OPCODES["JMP"], {
        0: uword(ld_pc=1),
    })

    # 0x7 JLE Addr: условный переход при flag_le == 1 на 0-м микротакте
    set_uprog(OPCODES["JLE"], {
        0: uword(ld_pc_le=1),
    })

    # 0x8 IN_ADC: RegA <= MMIO_ADC (источник RegB = 01)
    set_uprog(OPCODES["IN_ADC"], {
        0: uword(s=0b000, ld_a=1, ld_b=1, src_sel=1),
        1: uword(s=0b011, cn=0),
        2: uword(s=0b011, cn=0, ld_a=1),
    })

    # 0x9 AND Mask: RegA <= RegA & Mask; flag_le = (результат == 0).
    # Для сравнения результата с нулём обнуляем RegB (src_sel=11 -> 0),
    # затем АЛУ вычисляет LE = (RegA <= 0), что равносильно RegA == 0.
    set_uprog(OPCODES["AND"], {
        0: uword(ld_b=1, src_sel=0),          # RegB <= Mask
        1: uword(s=0b110, ld_a=1),            # RegA <= RegA & RegB
        2: uword(ld_b=1, src_sel=3),          # RegB <= 0
        3: uword(s=0b010, cn=1, ld_flag=1),   # flag_le <= (RegA <= 0)
    })

    # 0xA LDM Addr: RegA <= RAM[Addr] (src_sel=10 -> Data RAM)
    set_uprog(OPCODES["LDM"], {
        0: uword(s=0b000, ld_a=1, ld_b=1, src_sel=2),
        1: uword(s=0b011, cn=0),
        2: uword(s=0b011, cn=0, ld_a=1),
    })

    # 0xB STM Addr: RAM[Addr] <= RegA
    set_uprog(OPCODES["STM"], {
        0: uword(ram_we=1),
    })

    return rom


def _resolve_operand(op_str, symbols, line_no):
    if op_str in symbols:
        return symbols[op_str]
    try:
        return int(op_str, 0)
    except ValueError as exc:
        raise ValueError(
            f"Строка {line_no}: неизвестный операнд/метка '{op_str}'"
        ) from exc


def assemble_program(source_text):
    """Двухпроходный ассемблер с метками, комментариями, .EQU и
    автоматическим выравниванием меток по чётным адресам."""
    symbols = {}
    ir_lines = []
    pc = 0

    # ПРОХОД 1: сбор меток и разбор строк
    for line_no, raw in enumerate(source_text.splitlines(), 1):
        clean = re.split(r"[;#]", raw)[0].strip()
        if not clean:
            continue

        if clean.upper().startswith(".EQU"):
            parts = clean.split()
            if len(parts) != 3:
                raise SyntaxError(
                    f"Строка {line_no}: ожидается '.EQU имя значение'"
                )
            symbols[parts[1]] = int(parts[2], 0)
            continue

        if ":" in clean:
            label, rest = clean.split(":", 1)
            label = label.strip()
            if not label:
                raise SyntaxError(f"Строка {line_no}: пустая метка")
            if pc % 2 != 0:
                ir_lines.append(
                    (line_no, pc, "NOP", "0", "; [Auto-Align NOP]")
                )
                pc += 1
            if label in symbols:
                raise SyntaxError(f"Строка {line_no}: метка '{label}' уже задана")
            symbols[label] = pc
            clean = rest.strip()
            if not clean:
                continue

        parts = clean.split()
        mnem = parts[0].upper()
        if mnem not in OPCODES:
            raise SyntaxError(f"Строка {line_no}: неизвестная мнемоника '{mnem}'")
        op_str = parts[1] if len(parts) > 1 else "0"
        if len(parts) > 2:
            raise SyntaxError(f"Строка {line_no}: лишние операнды")
        if pc >= 256:
            raise ValueError(f"Строка {line_no}: программа не помещается в ПЗУ (256 байт)")
        ir_lines.append((line_no, pc, mnem, op_str, clean))
        pc += 1

    # ПРОХОД 2: генерация 8-разрядного машинного кода [КОП 7..4][Операнд 3..0]
    prog_rom = [0x00] * 256
    listing = []

    for line_no, addr, mnem, op_str, orig in ir_lines:
        kop = OPCODES[mnem]

        if mnem in ("JMP", "JLE"):
            target = _resolve_operand(op_str, symbols, line_no)
            if target % 2 != 0:
                raise ValueError(
                    f"Строка {line_no}: целевой адрес {target} должен быть чётным"
                )
            if target < 0 or target > MAX_JUMP_TARGET:
                raise ValueError(
                    f"Строка {line_no}: адрес перехода {target} вне диапазона "
                    f"0..{MAX_JUMP_TARGET} (4-битный операнд хранит target/2)"
                )
            operand = (target // 2) & MASK4
        elif mnem in ("NOP", "POST", "OUT", "IN_ADC"):
            operand = 0
        elif mnem in ("LDM", "STM"):
            val = _resolve_operand(op_str, symbols, line_no)
            if not 0 <= val <= 15:
                raise ValueError(
                    f"Строка {line_no}: адрес RAM {val} вне диапазона 0..15"
                )
            operand = val & MASK4
        else:
            val = _resolve_operand(op_str, symbols, line_no)
            if not 0 <= val <= 15:
                raise ValueError(
                    f"Строка {line_no}: значение {val} вне диапазона 4-битного операнда 0..15"
                )
            operand = val & MASK4

        byte_code = (kop << 4) | operand
        prog_rom[addr] = byte_code
        listing.append((addr, byte_code, orig))

    return prog_rom, listing, symbols


def format_listing(listing):
    lines = [
        "Addr | HEX  | BIN (КОП_Data) | Исходная строка",
        "-" * 60,
    ]
    for addr, code, orig in listing:
        lines.append(
            f"0x{addr:02X} | 0x{code:02X} | {code >> 4:04b}_{code & 0xF:04b}      | {orig}"
        )
    return "\n".join(lines)


def write_outputs(prog_rom, base_path, listing, listing_path=None,
                  ucode_path="firmware/microcode.hex"):
    base_path = Path(base_path)
    base_path.parent.mkdir(parents=True, exist_ok=True)
    ucode_path = Path(ucode_path)
    ucode_path.parent.mkdir(parents=True, exist_ok=True)

    with open(ucode_path, "w", encoding="ascii") as f:
        for w in generate_microcode_rom():
            f.write(f"{w:04x}\n")

    with open(base_path.with_suffix(".hex"), "w", encoding="ascii") as f:
        for b in prog_rom:
            f.write(f"{b:02x}\n")

    with open(base_path.with_suffix(".bin"), "w", encoding="ascii") as f:
        for b in prog_rom:
            f.write(f"{b:08b}\n")

    if listing_path:
        listing_path = Path(listing_path)
        listing_path.parent.mkdir(parents=True, exist_ok=True)
        listing_path.write_text(format_listing(listing) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Кросс-ассемблер и генератор микрокода для SoC ИУ5-51Б, вариант 19"
    )
    parser.add_argument("asm", nargs="?", help="исходный файл .asm")
    parser.add_argument(
        "-o", "--output", default="firmware/program",
        help="базовый путь выходных .hex/.bin (по умолчанию firmware/program)"
    )
    parser.add_argument(
        "--ucode-out", default="firmware/microcode.hex",
        help="путь для ПЗУ микропрограмм (по умолчанию firmware/microcode.hex)"
    )
    parser.add_argument("--listing", default=None, help="сохранить листинг в файл")
    parser.add_argument("--quiet", action="store_true", help="не выводить листинг")
    args = parser.parse_args(argv)

    if args.asm is None:
        ucode_path = Path(args.ucode_out)
        ucode_path.parent.mkdir(parents=True, exist_ok=True)
        with open(ucode_path, "w", encoding="ascii") as f:
            for w in generate_microcode_rom():
                f.write(f"{w:04x}\n")
        print(f"[OK] Сгенерировано ПЗУ микропрограмм: {ucode_path}")
        return 0

    asm_path = Path(args.asm)
    source = asm_path.read_text(encoding="utf-8")
    prog_rom, listing, _symbols = assemble_program(source)
    write_outputs(
        prog_rom, args.output, listing,
        listing_path=args.listing, ucode_path=args.ucode_out,
    )
    out_base = Path(args.output)
    print(f"[OK] {asm_path} -> {out_base.with_suffix('.hex')}, "
          f"{out_base.with_suffix('.bin')}, {args.ucode_out}")
    if not args.quiet:
        print(format_listing(listing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
