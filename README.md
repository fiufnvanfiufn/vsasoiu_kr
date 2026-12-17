# Курсовой проект ВС АСОИУ — группа ИУ5-51Б, вариант 19

## Вариант

Скрипт из `variants.md` (`2026-ИУ5-51Б-19-kursovik`):

| Уровень | Номер задачи | Задание | Статус |
|---|---|---|---|
| Оценка «3» | №17 | Перевод числа из RAM[0] в двоичный массив RAM[1..4] | выполнено |
| Оценка «4» | №24 | Battery Monitor: чтение «напряжения» с MMIO (0..15), вывод уровня заряда 1..5 на LED-шкалу | выполнено |
| Оценка «5» | №24 | Marquee (бегущая строка) с аппаратным ускорением | не требуется для оценки 4 |

**Цель проекта — оценка «4»:** процессор на Verilog с MMIO, собственный ассемблер, программы на ассемблере для задач №17 и №24, cross-verification, самопроверяющие тестбенчи, временные диаграммы и отчёт.

## Структура проекта

```
rtl/
  alu_74381.v         - АЛУ ИС 74381, флаг LE (A <= B)
  control_unit.v      - блок управления на ПЗУ микропрограмм 256x16
  program_counter.v   - счётчик команд PC и счётчик микротактов SMT
  memory_top.v        - ПЗУ программ 256x8 + ОЗУ данных 16x4
  register_file.v     - регистры RegA, RegB, RegOut, FlagLE
  cpu_core.v          - соединение блоков процессора
  soc_top.v           - верхний уровень SoC + декодер LED-шкалы (MMIO)
  tb_task3.v          - самопроверяющий тестбенч задачи №17
  tb_soc.v            - самопроверяющий тестбенч задачи №24
toolchain/
  assembler.py        - кросс-ассемблер + генератор микрокода
  cross_verify.py     - cross-verification эталона и вывода ассемблера
  reference/
    task3_binary.hex  - эталонный машинный код задачи №17
    battery_monitor.hex - эталонный машинный код задачи №24
firmware/
  task3_binary.asm    - исходник задачи №17
  battery_monitor.asm - исходник задачи №24
  microcode.hex       - ПЗУ микропрограмм (генерируется ассемблером)
  task3_program.hex/.bin - прошивка задачи №17 (hex и 8-битные строки)
  program.hex/.bin       - прошивка задачи №24 (hex и 8-битные строки)
synth/
  synth.ys            - синтез Yosys (generic)
  synth_xilinx.ys     - синтез Yosys под Xilinx 7-series
reports/
  cross_verify.log    - лог cross-verification
  tb_task3.log        - лог симуляции задачи №17
  tb_soc.log          - лог симуляции задачи №24
  synthesis_*.txt     - отчёты синтеза Yosys
docs/
  REPORT.md           - отчёт по курсовой работе (ISA, схема, коды, тесты, синтез)
  РПЗ_ИУ5-51Б_вариант19.docx - оформленный РПЗ по шаблону МГТУ (титульник, аннотация, содержание, разделы, приложение с кодами)
  РПЗ_ИУ5-51Б_вариант19.pdf  - PDF-версия РПЗ
  Презентация_ИУ5-51Б_вариант19.pptx - презентация к защите (14 слайдов, с заметками докладчика)
  Презентация_ИУ5-51Б_вариант19.pdf  - PDF-версия презентации
  figures/            - рисунки для РПЗ и презентации (структурная схема и временные диаграммы)
Makefile              - сборка, проверка, симуляция, синтез
```

## Быстрый старт

Требуется: `python3`, `iverilog`/`vvp` (Icarus Verilog 12), опционально `gtkwave` и `yosys`.

```bash
# 1. Сгенерировать микрокод и прошивки обеих задач
make asm

# 2. Проверить соответствие прошивок эталонному машинному коду
make verify

# 3. Прогнать оба самопроверяющих тестбенча (создаст .vcd диаграммы)
make sim

# Всё сразу
make all

# Интерактивный ввод X / V (реальная симуляция)
make interactive

# Открыть временные диаграммы в GTKWave
gtkwave task3_binary.vcd
gtkwave battery_monitor.vcd
```

### Интерактивная демонстрация

```bash
make interactive
# или
python3 toolchain/interactive_demo.py
```

В меню выбирается задача:
- **1** — ввести `X` от 0 до 15, процессор выполнит задачу №17 и выведет биты в `RAM[1..4]`;
- **2** — ввести `V` от 0 до 15, программа Battery Monitor выведет уровень 1..5 и ASCII-шкалу светодиодов;
- **q** — выход.

Также можно запустить без меню: `python3 toolchain/interactive_demo.py --x 5` или `--v 8`.

## Ассемблер

```bash
python3 toolchain/assembler.py firmware/task3_binary.asm \
    -o firmware/task3_program --listing build/task3_listing.txt
python3 toolchain/assembler.py firmware/battery_monitor.asm \
    -o firmware/program --listing build/battery_listing.txt
```

Поддерживаются: метки, комментарии (`;` и `#`), `.EQU`, автоматическое выравнивание меток по чётным адресам (вставка `NOP`), проверка диапазонов операндов и адресов перехода. На выходе: `*.hex` (для `$readmemh`), `*.bin` (8-битные строки для `$readmemb`), общий `firmware/microcode.hex`.

## Результаты проверки

- `cross_verify.py`: **PASS** — обе прошивки (31 и 22 байта) и `microcode.hex` совпадают с эталоном, `.hex` и `.bin` эквивалентны.
- `tb_task3.v`: **PASS** — задача №17 проверена на X = 0, 1, 5, 8, 10, 13, 15.
- `tb_soc.v`: **PASS** — задача №24 проверена на всех 16 значениях MMIO_ADC (0..15).
- Синтез Yosys 0.33 (Xilinx 7-series): 78 LUT, 25 FDCE, 1 RAM32M (подробно в `docs/REPORT.md`).

## Синтез

```bash
# Если Yosys ещё не установлен:
sudo apt install yosys yosys-abc

make synth          # generic-синтез, статистика по ячейкам
make synth-xilinx   # оценка ресурсов LUT/FF/RAM под Xilinx 7-series
```

## Git: привязка удалённого репозитория

```bash
git init -b main
git add .
git commit -m "Курсовой проект: SoC, ассемблер, задачи 17 и 24, верификация"

# Создайте пустой репозиторий на GitHub и привяжите его:
git remote add origin https://github.com/fiufnvanfiufn/vsasoiu_vkr.git
git branch -M main
git push -u origin main
```

Проверить привязку: `git remote -v`. Если remote уже был настроен и нужно изменить URL:
`git remote set-url origin https://github.com/fiufnvanfiufn/vsasoiu_vkr.git`.
