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
# 1. Детализированная структурная схема SoC
# ---------------------------------------------------------------------------
def draw_scheme():
    from matplotlib.patches import Rectangle

    fig, ax = plt.subplots(figsize=(8.8, 4.63), dpi=300)
    ax.set_xlim(0, 122)
    ax.set_ylim(0, 64)
    ax.axis("off")

    def box(x, y, w, h, title, body="", fs_t=8.5, fs_b=7.2):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor="black",
                               linewidth=1.05, zorder=2))
        if body:
            ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center",
                    fontsize=fs_t, fontweight="bold", zorder=3)
            ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                    fontsize=fs_b, zorder=3, linespacing=1.22)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                    fontsize=fs_t, fontweight="bold", zorder=3, linespacing=1.2)

    def inner_box(x, y, w, h, text, fs=7.3):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#fafafa", edgecolor="black",
                               linewidth=0.8, zorder=3))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, zorder=4)

    def wire(points, arrow=True, lw=1.0, ls="-"):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        if arrow and len(points) >= 2:
            ax.plot(xs[:-1], ys[:-1], color="black", lw=lw, linestyle=ls, zorder=1,
                    solid_capstyle="butt")
            arr = FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>",
                                  mutation_scale=7.5, linewidth=lw, color="black",
                                  linestyle=ls, shrinkA=0, shrinkB=0, zorder=4)
            ax.add_patch(arr)
        else:
            ax.plot(xs, ys, color="black", lw=lw, linestyle=ls, zorder=1,
                    solid_capstyle="butt")

    def label(x, y, text, fs=6.4, ha="center", va="center", rot=0):
        ax.text(x, y, text, ha=ha, va=va, fontsize=fs, rotation=rot, zorder=6,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5))

    def dot(x, y):
        ax.plot([x], [y], marker="o", markersize=2.4, color="black", zorder=5)

    # Внешняя рамка SoC
    ax.add_patch(Rectangle((1, 1), 120, 61, facecolor="none", edgecolor="#333333",
                           linewidth=1.25, zorder=0))
    ax.text(118.5, 60.3, "soc_top", fontsize=9.5, fontweight="bold",
            va="center", ha="right")

    # Блоки верхнего уровня
    box(5, 47, 16, 10, "program_counter", "PC[7:0]   SMT[3:0]\nclk / rst")
    box(30, 47, 19, 10, "ПЗУ программ", "256 × 8\nmemory_top.prog_rom")
    box(66, 47, 26, 10, "control_unit",
        "ПЗУ микрокоманд 256×16\nадрес {КОП[7:4], SMT[3:0]}")

    # Блоки среднего уровня
    box(5, 32, 20, 9, "Логика перехода",
        "do_jump = ld_pc |\n(ld_pc_le & flag_le)")
    box(31, 30, 22, 11, "MUX RegB",
        "00  imm_data[3:0]\n01  mmio_adc_in[3:0]\n10  ram_rdata[3:0]\n11  0000")

    # register_file с четырьмя регистрами внутри
    ax.add_patch(Rectangle((64, 29.5), 28, 14.5, facecolor="white", edgecolor="black",
                           linewidth=1.05, zorder=2))
    ax.text(78, 42.55, "register_file", ha="center", va="center", fontsize=9.0,
            fontweight="bold", zorder=4)
    inner_box(65.5, 36.2, 12, 4.8, "RegA[3:0]")
    inner_box(78.5, 36.2, 12, 4.8, "RegB[3:0]")
    inner_box(65.5, 30.6, 12, 4.8, "RegOut[3:0]")
    inner_box(78.5, 30.6, 12, 4.8, "FlagLE")

    # Нижние блоки
    box(64, 7, 28, 12, "ALU 74381",
        "4 бита, 8 функций\na = RegA,  b = RegB\nf[3:0] = op(a, b, cn)\nle = (a ≤ b)")
    box(31, 7, 22, 11, "ОЗУ данных", "16 × 4\nmemory_top.data_ram\naddr · wdata · ram_we")
    box(5, 15, 20, 9, "MMIO_ADC", "mmio_adc_in[3:0]\nвход: 0..15")
    box(96, 20, 16, 11, "Декодер LED", "reg_out[3:0] →\nled_bar[4:0]\n(1..5 делений)")

    # --- Тракт команд и PC ---
    wire([(21, 52), (30, 52)])
    label(25.5, 53.0, "pc[7:0]")

    # smt -> control_unit (верхний маршрут)
    wire([(13, 57), (13, 58.8), (79, 58.8), (79, 57)])
    label(43, 59.45, "smt[3:0]")

    # inst: ROM -> control_unit + ветви КОП / imm_data / jump_imm
    wire([(49, 52), (66, 52)])
    label(57.5, 53.0, "inst[7:0]  (КОП[7:4])")
    dot(57, 52)
    # jump_imm в PC
    wire([(57, 52), (57, 60.6), (9, 60.6), (9, 57)])
    label(32, 61.35, "jump_imm[3:0]")
    # imm_data в MUX и ОЗУ
    wire([(57, 52), (57, 25), (46, 25)], arrow=False)
    dot(46, 25)
    wire([(46, 25), (46, 30)])
    wire([(46, 25), (46, 18)])
    label(51.5, 25.85, "imm_data[3:0]")

    # --- MUX RegB -> register_file ---
    wire([(53, 36), (64, 36)])
    label(58.5, 36.95, "mux_b_in[3:0]")

    # --- Регистры <-> АЛУ ---
    wire([(68, 29.5), (68, 19)])
    label(67.3, 24.2, "RegA[3:0]", rot=90, fs=6.0)
    wire([(74, 29.5), (74, 19)])
    label(73.3, 24.2, "RegB[3:0]", rot=90, fs=6.0)
    wire([(80, 19), (80, 29.5)])
    label(80.7, 24.2, "alu_f[3:0]", rot=90, fs=6.0)
    wire([(88, 19), (88, 29.5)])
    label(88.7, 24.2, "le", rot=90, fs=6.0)

    # --- reg_out -> декодер LED -> led_bar ---
    wire([(92, 33), (94, 33), (94, 25.5), (96, 25.5)])
    label(94.5, 34.1, "reg_out[3:0]")
    wire([(112, 25.5), (119, 25.5)])
    label(115.5, 26.8, "led_bar[4:0]")

    # --- MMIO_ADC -> MUX ---
    wire([(18, 24), (18, 27.2), (41, 27.2), (41, 30)])
    label(29.5, 28.05, "mmio_adc_in[3:0]")

    # --- ОЗУ: ram_rdata -> MUX, addr/wdata/ram_we ---
    wire([(34, 18), (34, 30)])
    label(36.8, 23.6, "ram_rdata[3:0]", ha="left", fs=6.0)
    wire([(64, 32), (60, 32), (60, 21), (50, 21), (50, 18)])
    label(55.2, 21.8, "wdata[3:0] = RegA", fs=6.0)
    label(44.8, 21.8, "addr[3:0]", rot=90, fs=6.0)

    # --- flag_le -> логика перехода ---
    wire([(64, 31.5), (59, 31.5), (59, 26.5), (27, 26.5), (27, 36), (25, 36)])
    label(42, 27.25, "flag_le")

    # --- Логика перехода -> PC ---
    wire([(10, 41), (10, 47)])
    label(11.0, 43.8, "do_jump", ha="left")

    # --- Шина управления из control_unit ---
    wire([(79, 47), (79, 45.5)], arrow=False)
    ax.plot([20, 88], [45.5, 45.5], color="black", lw=1.25, zorder=1)
    # ветви управления
    wire([(20, 45.5), (20, 41)])
    label(20.2, 43.1, "ld_pc, ld_pc_le", ha="left")
    wire([(40, 45.5), (40, 41)])
    label(40.8, 43.1, "src_sel[1:0]", ha="left")
    wire([(86, 45.5), (86, 44)])
    label(78.0, 46.25, "ld_a, ld_b, ld_out, ld_flag", fs=6.1)
    wire([(61, 45.5), (61, 13.5), (64, 13.5)])
    label(56.0, 14.4, "alu_s[2:0], cn", fs=6.1)
    wire([(28, 45.5), (28, 14.5), (31, 14.5)])
    label(29.2, 22.5, "ram_we", ha="left", fs=6.1)

    # Примечание
    ax.text(4, 3.3,
            "Точка — соединение цепей; пересечение без точки — разные цепи.  "
            "clk / rst — общие сигналы синхронизации и сброса для всех регистров и памяти.",
            fontsize=6.3, style="italic", va="center")

    fig.tight_layout(pad=0.15)
    fig.savefig(OUT / "fig1_scheme.png", dpi=300, facecolor="white")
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


OPC = {0: "NOP", 1: "LOAD", 2: "ADD", 3: "SUB", 5: "OUT",
       6: "JMP", 7: "JLE", 8: "IN_ADC", 9: "AND", 10: "LDM", 11: "STM"}


def fmt_inst(v):
    if v is None:
        return "?"
    op = v >> 4
    arg = v & 0xF
    name = OPC.get(op, f"?{op:X}")
    if name in ("NOP", "OUT", "IN_ADC"):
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

    # Ищем в тесте X=5 (старт ~20040 нс) окно от pc=0x12 до pc=0x1E
    start_search = 19000.0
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
        "Выполнение проверки бита 1 и обнуления RAM[3] (X = 5, 0101b)",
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
