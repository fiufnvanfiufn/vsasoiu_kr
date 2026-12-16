# -*- coding: utf-8 -*-
"""Генерация рисунков для РПЗ: структурная схема и временные диаграммы из VCD."""
from pathlib import Path
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


# ---------------------------------------------------------------------------
# 1. Структурная схема SoC
# ---------------------------------------------------------------------------
def draw_scheme():
    fig, ax = plt.subplots(figsize=(10.2, 5.3), dpi=220)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 52)
    ax.axis("off")

    def box(x, y, w, h, text, fs=7.5, fill="#f7f7f7", lw=1.1, dashed=False):
        p = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.25,rounding_size=0.8",
            facecolor=fill, edgecolor="black", linewidth=lw,
            linestyle="--" if dashed else "-", zorder=2,
        )
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, zorder=3, linespacing=1.25)
        return x, y, w, h

    def arrow(x1, y1, x2, y2, text="", fs=6.6, rad=0.0, style="-|>", lw=1.0, ls="-"):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle=style, mutation_scale=9, linewidth=lw,
            color="black", connectionstyle=f"arc3,rad={rad}",
            linestyle=ls, zorder=4,
        )
        ax.add_patch(arr)
        if text:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.2, text,
                    ha="center", va="bottom", fontsize=fs, zorder=5,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.5))

    # Корпуса
    box(1.5, 1.5, 99, 49, "", fill="white", lw=1.2)
    ax.text(3.0, 48.3, "soc_top", fontsize=8.5, fontweight="bold", va="top")
    box(4.5, 5.5, 76.5, 39.5, "", fill="white", lw=1.0, dashed=True)
    ax.text(6.0, 43.2, "cpu_core", fontsize=8.0, fontweight="bold", va="top", style="italic")

    # Модули
    box(6.5, 29.5, 18.5, 10.0, "program_counter\nPC (8 бит)\nSMT (4 бита)")
    box(29.5, 29.5, 21.5, 10.0, "memory_top\nПЗУ программ 256×8\nОЗУ данных 16×4")
    box(55.5, 29.5, 21.5, 10.0, "control_unit\nПЗУ микрокоманд 256×16")
    box(8.0, 11.0, 21.0, 11.0, "alu_74381\nАЛУ 4 бита\n(8 функций, флаг LE)")
    box(34.5, 11.0, 32.5, 11.0, "register_file\nRegA, RegB, RegOut, FlagLE")

    # Тракт данных
    arrow(25.2, 34.5, 29.3, 34.5, "pc[7:0]")
    arrow(51.2, 34.5, 55.3, 34.5, "inst[7:0]")
    arrow(34.4, 17.8, 29.3, 17.8, "A, B")
    arrow(29.3, 14.2, 34.4, 14.2, "F, LE")

    # Шина управления
    ax.plot([66.0, 66.0, 15.0], [29.3, 26.0, 26.0], color="black", lw=1.0, zorder=1)
    arrow(15.0, 26.0, 15.0, 29.3, "")
    arrow(41.0, 26.0, 41.0, 29.3, "")
    arrow(22.0, 26.0, 22.0, 22.3, "")
    arrow(61.0, 26.0, 61.0, 22.3, "")
    ax.text(42.8, 25.3, "управляющие сигналы: alu_s, cn, ld_*, src_sel, ram_we",
            ha="center", va="center", fontsize=6.4,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    ax.text(8.0, 27.3, "ld_pc,\nld_pc_le", fontsize=5.8, ha="left", va="center", linespacing=1.0)
    ax.text(23.0, 24.4, "alu_s, cn", fontsize=5.8, ha="left", va="center")
    ax.text(62.0, 24.4, "ld_a, ld_b,\nld_out, ld_flag", fontsize=5.8, ha="left", va="center", linespacing=1.0)

    # Внешний ввод MMIO и выход LED
    arrow(0.5, 8.0, 40.0, 8.0, "mmio_adc_in[3:0]  (MMIO_ADC, 0..15)")
    arrow(40.0, 8.0, 40.0, 10.8, "")

    box(83.5, 17.0, 15.0, 10.5, "Декодер\nLED-шкалы", fs=7.2)
    arrow(67.2, 17.0, 83.3, 22.2, "reg_out[3:0]", rad=-0.12)
    arrow(98.7, 22.2, 101.2, 22.2, "")
    ax.text(101.3, 22.2, "led_bar[4:0]", fontsize=6.6, va="center", ha="left")
    ax.text(6.0, 3.4, "clk, rst — синхронизация и сброс", fontsize=6.4,
            style="italic", va="center")

    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / "fig1_scheme.png", dpi=220, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# VCD parser
# ---------------------------------------------------------------------------
def parse_vcd(path, wanted):
    """Возвращает dict full_path -> list[(time_ns, int|None)] для нужных сигналов."""
    scope = []
    id_to_paths = defaultdict(list)
    path_to_id = {}
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    idx = 0
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("$scope"):
            parts = s.split()
            scope.append(parts[2])
        elif s.startswith("$upscope"):
            scope.pop()
        elif s.startswith("$var"):
            parts = s.split()
            # $var wire 4 ! reg_out [3:0] $end
            width = int(parts[2])
            vid = parts[3]
            name = parts[4]
            full = ".".join(scope + [name])
            if full in wanted:
                id_to_paths[vid].append(full)
                path_to_id[full] = vid
        elif s.startswith("$enddefinitions"):
            idx = i + 1
            break

    events = {name: [] for name in wanted}
    time_ps = 0
    last = {}
    pending = {}

    def commit(t, vid, raw):
        v = raw
        if all(ch in "01" for ch in v) and v != "":
            val = int(v, 2)
        else:
            val = None
        if last.get(vid) != val:
            last[vid] = val
            for full in id_to_paths.get(vid, []):
                events[full].append((t / 1000.0, val))

    for line in lines[idx:]:
        s = line.strip()
        if not s or s.startswith("$"):
            continue
        if s.startswith("#"):
            # применяем накопленные значения к предыдущему времени
            for vid, raw in pending.items():
                commit(time_ps, vid, raw)
            pending = {}
            time_ps = int(s[1:])
            continue
        if s.startswith("b"):
            parts = s.split()
            if len(parts) == 2:
                pending[parts[1]] = parts[0][1:]
        elif len(s) >= 2 and s[0] in "01xz":
            pending[s[1:]] = s[0]
    for vid, raw in pending.items():
        commit(time_ps, vid, raw)
    return events


def value_at(events, t):
    val = None
    for tt, v in events:
        if tt <= t + 1e-9:
            val = v
        else:
            break
    return val


OPC = {0: "NOP", 1: "LOAD", 2: "ADD", 3: "SUB", 4: "POST", 5: "OUT",
       6: "JMP", 7: "JLE", 8: "IN_ADC", 9: "AND", 10: "LDM", 11: "STM"}


def fmt_inst(v):
    if v is None:
        return "?"
    op = v >> 4
    arg = v & 0xF
    name = OPC.get(op, f"?{op:X}")
    if name in ("NOP", "POST", "OUT", "IN_ADC"):
        return name
    if name in ("JMP", "JLE"):
        return f"{name} {arg * 2}"  # абсолютный адрес перехода
    return f"{name} {arg}"


def draw_digital_figure(filename, events_list, labels, fmts, kinds, t0, t1, title,
                        figsize=(10.2, 5.0), tick_step=None, mark_ranges=None):
    n = len(events_list)
    fig, axes = plt.subplots(n, 1, figsize=figsize, dpi=220, sharex=True,
                             gridspec_kw={"hspace": 0.14})
    if n == 1:
        axes = [axes]
    for k, (ax, ev, label, fmt, kind) in enumerate(zip(axes, events_list, labels, fmts, kinds)):
        # отрезки внутри окна
        pts = [(tt, vv) for tt, vv in ev if tt <= t0]
        start_val = pts[-1][1] if pts else None
        inside = [(tt, vv) for tt, vv in ev if t0 < tt <= t1]
        segs = []
        cur_t, cur_v = t0, start_val
        for tt, vv in inside:
            segs.append((cur_t, tt, cur_v))
            cur_t, cur_v = tt, vv
        segs.append((cur_t, t1, cur_v))

        if kind == "bus":
            # Шинная диаграмма: верхняя и нижняя границы + крест на смене
            for a, b, v in segs:
                ax.plot([a, b], [1.0, 1.0], color="black", lw=1.0, zorder=2)
                ax.plot([a, b], [0.0, 0.0], color="black", lw=1.0, zorder=2)
            dw = min((t1 - t0) * 0.008, 25.0 if t1 - t0 < 5000 else 100.0)
            for idx in range(1, len(segs)):
                tx = segs[idx][0]
                if segs[idx][2] != segs[idx - 1][2]:
                    ax.plot([tx - dw, tx + dw], [0.0, 1.0], color="black", lw=1.0, zorder=3)
                    ax.plot([tx - dw, tx + dw], [1.0, 0.0], color="black", lw=1.0, zorder=3)
            label_y = 0.5
        else:
            ts, ys = [], []
            for a, b, v in segs:
                ts.extend([a, b])
                ys.extend([1 if v else 0, 1 if v else 0])
            ax.step(ts, ys, where="post", color="black", linewidth=1.15)
            label_y = 1.24

        ax.set_ylim(-0.25, 1.55)
        ax.set_yticks([])
        ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=8.0,
                      labelpad=10)
        ax.tick_params(axis="x", labelsize=7.5)
        for sp in ["top", "right", "left"]:
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color("#666666")
        ax.grid(axis="x", color="#d0d0d0", linewidth=0.5, linestyle=":")

        # подписи значений
        for a, b, v in segs:
            txt = "X" if v is None else fmt(v)
            if b - a >= (t1 - t0) * 0.018:
                fs = 6.4 if len(txt) <= 3 else 5.9
                ax.text((a + b) / 2, label_y, txt, ha="center", va="center",
                        fontsize=fs, color="#111111", zorder=4)

    axes[-1].set_xlim(t0, t1)
    axes[-1].set_xlabel("Время, нс", fontsize=8.0)
    if tick_step:
        start = (int(t0) // tick_step + 1) * tick_step
        ticks = []
        t = start
        while t < t1:
            ticks.append(t)
            t += tick_step
        axes[-1].set_xticks(ticks)

    if mark_ranges:
        for (a, b, txt) in mark_ranges:
            for ax in axes:
                ax.axvspan(a, b, color="#ffe9b0", alpha=0.35, zorder=0)
            axes[0].text((a + b) / 2, 1.40, txt, ha="center", va="bottom",
                         fontsize=6.0, color="#6b4e00")

    fig.suptitle(title, fontsize=9.5, y=0.985)
    fig.subplots_adjust(left=0.13, right=0.985, top=0.91, bottom=0.15)
    fig.savefig(OUT / filename, dpi=220, facecolor="white")
    plt.close(fig)


def draw_task3_waveform():
    wanted = [
        "tb_task3.dut.u_cpu.pc",
        "tb_task3.dut.u_cpu.inst",
        "tb_task3.dut.u_cpu.reg_a",
        "tb_task3.dut.u_cpu.flag_le",
        "tb_task3.ram3",
    ]
    ev = parse_vcd(ROOT / "task3_binary.vcd", wanted)

    # Ищем в 6-м тесте (X=13, старт ~50120 нс) окно от pc=0x12 до pc=0x1E
    start_search = 49000.0
    pc = ev["tb_task3.dut.u_cpu.pc"]
    t_start = None
    for tt, v in pc:
        if tt >= start_search and v == 0x12:
            t_start = tt
            break
    t_end = None
    for tt, v in pc:
        if t_start is not None and tt > t_start and v == 0x1E:
            t_end = tt
            break
    if t_start is None or t_end is None:
        t_start, t_end = start_search, start_search + 1600.0
    t0 = max(0.0, t_start - 25.0)
    t1 = t_end + 180.0

    labels = ["PC", "Команда", "RegA", "FlagLE", "RAM[3]"]
    evs = [ev[w] for w in wanted]
    fmts = [
        lambda v: f"{v}",
        fmt_inst,
        lambda v: f"{v:X}",
        lambda v: f"{v}",
        lambda v: f"{v}",
    ]
    kinds = ["bus", "bus", "bus", "bit", "bus"]
    draw_digital_figure(
        "fig2_task3_wave.png", evs, labels, fmts, kinds, t0, t1,
        "Выполнение проверки бита 1 и обнуления RAM[3] (X = 13, 1101b)",
        figsize=(10.2, 4.6), tick_step=100,
    )


def draw_battery_waveform():
    wanted = [
        "tb_soc.mmio_adc_in",
        "tb_soc.reg_out",
        "tb_soc.led_bar",
    ]
    ev = parse_vcd(ROOT / "battery_monitor.vcd", wanted)
    # Фрагмент перебора кодов 2..8: V=k начинается в 1020 + 4000*k нс
    t0 = 1020.0 + 4000.0 * 2 - 100.216
    t1 = 1020.0 + 4000.0 * 9 - 100.216
    labels = ["MMIO_ADC", "RegOUT", "LED_BAR"]
    evs = [ev[w] for w in wanted]
    fmts = [
        lambda v: f"{v}",
        lambda v: f"{v}",
        lambda v: format(v, "05b"),
    ]
    kinds = ["bus", "bus", "bus"]
    draw_digital_figure(
        "fig3_battery_wave.png", evs, labels, fmts, kinds, t0, t1,
        "Изменение показаний LED-шкалы при переборе кодов 2..8",
        figsize=(10.2, 4.2), tick_step=4000,
    )


if __name__ == "__main__":
    draw_scheme()
    draw_task3_waveform()
    draw_battery_waveform()
    for p in sorted(OUT.glob("*.png")):
        print("OK", p, p.stat().st_size)
