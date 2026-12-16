`timescale 1ns/1ps
// =====================================================================
// Ядро процессора (CPU Core): связывает ALU 74381, блок управления,
// счётчик команд, память и регистры в единый конвейер выполнения.
// =====================================================================
module cpu_core #(
    parameter PROG_HEX = "firmware/program.hex"
) (
    input  wire       clk,
    input  wire       rst,
    input  wire [3:0] mmio_adc_in,   // MMIO-вход: "напряжение" (0..15)
    output wire [3:0] reg_out        // Выходной регистр RegOUT
);
    // Шины между модулями
    wire [7:0]  pc;
    wire [3:0]  smt;
    wire [7:0]  inst;
    wire [3:0]  kop;
    wire [3:0]  imm_data;
    wire [3:0]  reg_a;
    wire [3:0]  reg_b;
    wire        flag_le;
    wire [3:0]  alu_f;
    wire        alu_le;
    wire [3:0]  ram_rdata;
    wire [3:0]  mux_b_in;

    // Управляющие сигналы из блока управления
    wire [2:0] alu_s;
    wire       alu_cn;
    wire       ld_a;
    wire       ld_b;
    wire       ld_out;
    wire       ld_pc;
    wire       ld_pc_le;
    wire       ld_flag;
    wire [1:0] src_sel;
    wire       ram_we;

    // Поля команды
    assign kop      = inst[7:4];
    assign imm_data = inst[3:0];

    // Строб перехода: безусловный JMP или условный JLE по флагу LE
    wire do_jump = ld_pc | (ld_pc_le & flag_le);

    // Выбор источника для загрузки в RegB:
    //   00 - константа из команды, 01 - MMIO_ADC, 10 - Data RAM, 11 - 0
    assign mux_b_in = (src_sel == 2'b01) ? mmio_adc_in :
                      (src_sel == 2'b10) ? ram_rdata   :
                      (src_sel == 2'b11) ? 4'b0000     :
                                           imm_data;

    control_unit u_control (
        .kop      (kop),
        .smt      (smt),
        .alu_s    (alu_s),
        .alu_cn   (alu_cn),
        .ld_a     (ld_a),
        .ld_b     (ld_b),
        .ld_out   (ld_out),
        .ld_pc    (ld_pc),
        .ld_pc_le (ld_pc_le),
        .ld_flag  (ld_flag),
        .src_sel  (src_sel),
        .ram_we   (ram_we)
    );

    program_counter u_pc (
        .clk      (clk),
        .rst      (rst),
        .do_jump  (do_jump),
        .jump_imm (imm_data),
        .pc       (pc),
        .smt      (smt)
    );

    memory_top #(.PROG_HEX(PROG_HEX)) u_memory (
        .clk       (clk),
        .pc        (pc),
        .addr      (imm_data),
        .wdata     (reg_a),
        .ram_we    (ram_we),
        .inst      (inst),
        .ram_rdata (ram_rdata)
    );

    alu_74381 u_alu (
        .a  (reg_a),
        .b  (reg_b),
        .s  (alu_s),
        .cn (alu_cn),
        .f  (alu_f),
        .le (alu_le)
    );

    register_file u_regs (
        .clk     (clk),
        .rst     (rst),
        .ld_a    (ld_a),
        .ld_b    (ld_b),
        .ld_out  (ld_out),
        .ld_flag (ld_flag),
        .alu_f   (alu_f),
        .b_in    (mux_b_in),
        .alu_le  (alu_le),
        .reg_a   (reg_a),
        .reg_b   (reg_b),
        .reg_out (reg_out),
        .flag_le (flag_le)
    );
endmodule
