#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Интерактивная демонстрация курсового проекта:
  - задача №17: ввод X (0..15) -> двоичный массив RAM[1..4];
  - задача №24: ввод V (0..15) -> уровень 1..5 и LED-шкала.
Запускает реальную симуляцию Icarus Verilog через rtl/tb_interactive.v.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
VVP = BUILD / "tb_interactive.vvp"

RTL_FILES = [
    "rtl/alu_74381.v",
    "rtl/control_unit.v",
    "rtl/program_counter.v",
    "rtl/memory_top.v",
    "rtl/register_file.v",
    "rtl/cpu_core.v",
    "rtl/soc_top.v",
    "rtl/tb_interactive.v",
]


def compile_sim():
    BUILD.mkdir(exist_ok=True)
    cmd = ["iverilog", "-g2005", "-Wall", "-o", str(VVP)] + RTL_FILES
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        print("Ошибка компиляции:")
        print(res.stderr or res.stdout)
        sys.exit(1)


def run_sim(plusarg):
    res = subprocess.run(
        ["vvp", str(VVP), plusarg],
        cwd=ROOT, capture_output=True, text=True,
    )
    if res.returncode != 0:
        print("Ошибка симуляции:")
        print(res.stderr or res.stdout)
        sys.exit(1)
    return res.stdout


def parse_result(output, prefix="RESULT "):
    for line in output.splitlines():
        line = line.strip()
        if line.startswith(prefix):
            result = {}
            for part in line[len(prefix):].split():
                if "=" in part:
                    k, v = part.split("=", 1)
                    result[k] = v
            return result
    raise RuntimeError("Не найден результат симуляции:\n" + output)


def demo_task17(x):
    out = run_sim(f"+X={x}")
    r = parse_result(out)
    bits = f"{r['RAM1']}{r['RAM2']}{r['RAM3']}{r['RAM4']}"
    print()
    print(f"Задача №17: X = {x}  (двоичная запись: {x:04b})")
    print("  ┌────────┬────────┬────────┬────────┐")
    print("  │ RAM[1] │ RAM[2] │ RAM[3] │ RAM[4] │")
    print("  │  X[3]  │  X[2]  │  X[1]  │  X[0]  │")
    print("  ├────────┼────────┼────────┼────────┤")
    print(f"  │   {r['RAM1']}    │   {r['RAM2']}    │   {r['RAM3']}    │   {r['RAM4']}    │")
    print("  └────────┴────────┴────────┴────────┘")
    print(f"  Результат в RAM[1..4]: {bits}")
    print()


def demo_task24(v):
    out = run_sim(f"+V={v}")
    r = parse_result(out)
    level = int(r["LEVEL"])
    led = r["LED"]
    bar = "".join("▮" if c == "1" else "▯" for c in led)
    print()
    print(f"Задача №24: V = {v}  (MMIO_ADC)")
    print(f"  Уровень заряда: {level}")
    print(f"  LED-шкала: {bar}  ({led})")
    print()


def main():
    parser = argparse.ArgumentParser(description="Интерактивная демонстрация SoC")
    parser.add_argument("--x", type=int, help="сразу выполнить задачу №17 для X (0..15)")
    parser.add_argument("--v", type=int, help="сразу выполнить задачу №24 для V (0..15)")
    args = parser.parse_args()

    compile_sim()

    if args.x is not None or args.v is not None:
        if args.x is not None:
            if not 0 <= args.x <= 15:
                print("X должен быть в диапазоне 0..15")
                return 1
            demo_task17(args.x)
        if args.v is not None:
            if not 0 <= args.v <= 15:
                print("V должен быть в диапазоне 0..15")
                return 1
            demo_task24(args.v)
        return 0

    print("=" * 62)
    print("  Интерактивная демонстрация курсового проекта (ИУ5-51Б, вар. 19)")
    print("=" * 62)
    print("  1 — Задача №17: перевод X (0..15) в двоичный массив RAM[1..4]")
    print("  2 — Задача №24: Battery Monitor (V 0..15 -> уровень и LED-шкала)")
    print("  q — выход")
    print()

    while True:
        try:
            choice = input("Выберите задачу [1/2/q]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if choice in ("q", "quit", "exit", "выход"):
            break
        if choice not in ("1", "2"):
            print("Введите 1, 2 или q.")
            continue
        try:
            value_str = input(
                "Введите X (0..15): " if choice == "1" else "Введите V (0..15): "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        try:
            value = int(value_str)
        except ValueError:
            print("Нужно ввести целое число от 0 до 15.")
            continue
        if not 0 <= value <= 15:
            print("Число должно быть в диапазоне 0..15.")
            continue
        if choice == "1":
            demo_task17(value)
        else:
            demo_task24(value)
    print("До встречи!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
