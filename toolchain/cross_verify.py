#!/usr/bin/env python3
"""
Cross-verification: сравнение машинного кода, сгенерированного ассемблером,
с эталонным (вручную составленным по ISA) машинным кодом, а также проверка
соответствия файлов .hex / .bin / microcode.hex на диске.

Запуск из корня проекта:
    python3 toolchain/cross_verify.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLCHAIN = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLCHAIN))

from assembler import assemble_program, generate_microcode_rom  # noqa: E402

CASES = [
    {
        "name": "Задача №17 (оценка 3): task3_binary",
        "asm": ROOT / "firmware" / "task3_binary.asm",
        "ref": TOOLCHAIN / "reference" / "task3_binary.hex",
        "hex": ROOT / "firmware" / "task3_program.hex",
        "bin": ROOT / "firmware" / "task3_program.bin",
    },
    {
        "name": "Задача №24 (оценка 4): battery_monitor",
        "asm": ROOT / "firmware" / "battery_monitor.asm",
        "ref": TOOLCHAIN / "reference" / "battery_monitor.hex",
        "hex": ROOT / "firmware" / "program.hex",
        "bin": ROOT / "firmware" / "program.bin",
    },
]


def read_hex_lines(path: Path):
    values = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        values.append(int(line, 16))
    return values


def read_hex_file(path: Path):
    return read_hex_lines(path)


def read_bin_file(path: Path):
    values = []
    for line in path.read_text(encoding="ascii").splitlines():
        line = line.strip()
        if line:
            values.append(int(line, 2))
    return values


def compare_bytes(expected, actual, label):
    errors = 0
    max_len = max(len(expected), len(actual))
    for i in range(max_len):
        exp = expected[i] if i < len(expected) else 0
        act = actual[i] if i < len(actual) else 0
        if exp != act:
            if errors < 10:
                print(
                    f"  [FAIL] {label}: адрес 0x{i:02X}: "
                    f"ожидалось 0x{exp:02X}, получено 0x{act:02X}"
                )
            errors += 1
    return errors


def main():
    total_errors = 0

    print("=" * 72)
    print("CROSS-VERIFICATION: эталонный машинный код <-> ассемблер <-> файлы")
    print("=" * 72)

    # Проверка ПЗУ микропрограмм на диске
    ucode_path = ROOT / "firmware" / "microcode.hex"
    if ucode_path.exists():
        expected_u = generate_microcode_rom()
        actual_u = read_hex_file(ucode_path)
        err = compare_bytes(expected_u, actual_u, "microcode.hex")
        if err:
            total_errors += err
            print(f"[FAIL] microcode.hex: найдено расхождений: {err}")
        else:
            print(f"[ OK ] microcode.hex совпадает с генератором ({len(expected_u)} слов)")
    else:
        print("[FAIL] firmware/microcode.hex отсутствует")
        total_errors += 1

    # Проверка программ
    for case in CASES:
        print("-" * 72)
        print(case["name"])

        if not case["asm"].exists():
            print(f"  [FAIL] нет исходника {case['asm']}")
            total_errors += 1
            continue
        if not case["ref"].exists():
            print(f"  [FAIL] нет эталона {case['ref']}")
            total_errors += 1
            continue

        reference = read_hex_lines(case["ref"])
        generated, listing, _symbols = assemble_program(
            case["asm"].read_text(encoding="utf-8")
        )

        err = compare_bytes(reference, generated, "asm vs reference")
        if err:
            total_errors += err
            print(f"  [FAIL] ассемблер: расхождений с эталоном: {err}")
        else:
            print(f"  [ OK ] ассемблер: {len(listing)} команд совпали с эталоном "
                  f"(байт: {len(reference)})")

        if case["hex"].exists():
            disk_hex = read_hex_file(case["hex"])
            err_hex = compare_bytes(reference, disk_hex, case["hex"].name)
            if err_hex:
                total_errors += err_hex
                print(f"  [FAIL] {case['hex'].name}: расхождений: {err_hex}")
            else:
                print(f"  [ OK ] {case['hex'].name} совпадает с эталоном")
        else:
            print(f"  [FAIL] отсутствует {case['hex']}")
            total_errors += 1

        if case["bin"].exists():
            disk_bin = read_bin_file(case["bin"])
            err_bin = compare_bytes(reference, disk_bin, case["bin"].name)
            if err_bin:
                total_errors += err_bin
                print(f"  [FAIL] {case['bin'].name}: расхождений: {err_bin}")
            else:
                print(f"  [ OK ] {case['bin'].name} (8-битные строки) совпадает с эталоном")
        else:
            print(f"  [FAIL] отсутствует {case['bin']}")
            total_errors += 1

        # Дополнительная проверка: hex и bin на диске эквивалентны
        if case["hex"].exists() and case["bin"].exists():
            disk_hex = read_hex_file(case["hex"])
            disk_bin = read_bin_file(case["bin"])
            if disk_hex != disk_bin:
                print("  [FAIL] .hex и .bin на диске не эквивалентны")
                total_errors += 1
            else:
                print("  [ OK ] .hex и .bin на диске эквивалентны")

    print("=" * 72)
    if total_errors == 0:
        print("CROSS-VERIFICATION: PASS — все проверки пройдены")
        return 0
    print(f"CROSS-VERIFICATION: FAIL — ошибок: {total_errors}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
