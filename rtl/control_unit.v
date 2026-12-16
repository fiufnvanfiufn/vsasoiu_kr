`timescale 1ns/1ps
// =====================================================================
// Блок управления (Control Unit) на базе ПЗУ микропрограмм 256x16.
// Формат микрокоманды (16 бит):
//   [2:0]  ALU_S    - код операции АЛУ 74381 (S2..S0)
//   [3]    ALU_CN   - вход переноса Cn АЛУ
//   [4]    LD_A     - запись результата АЛУ в RegA
//   [5]    LD_B     - запись выбранного источника в RegB
//   [6]    LD_OUT   - запись результата АЛУ в RegOUT
//   [7]    LD_PC    - безусловная загрузка PC (JMP)
//   [8]    LD_PC_LE - условная загрузка PC по флагу LE (JLE)
//   [9]    LD_FLAG  - защёлка флага LE
//   [11:10] SRC_SEL - источник RegB: 00=Imm, 01=MMIO_ADC, 10=DataRAM, 11=0
//   [12]   RAM_WE   - запись RegA в Data RAM
// =====================================================================
module control_unit (
    input  wire [3:0] kop,      // КОП текущей команды из ПЗУ программ
    input  wire [3:0] smt,      // Счётчик микротактов (0..15)
    output wire [2:0] alu_s,
    output wire       alu_cn,
    output wire       ld_a,
    output wire       ld_b,
    output wire       ld_out,
    output wire       ld_pc,
    output wire       ld_pc_le,
    output wire       ld_flag,
    output wire [1:0] src_sel,
    output wire       ram_we
);
    // ПЗУ микропрограмм: 16 КОП x 16 микротактов = 256 слов по 16 бит
    reg [15:0] ucode_rom [0:255];

    initial begin
        $readmemh("firmware/microcode.hex", ucode_rom);
    end

    // Двухуровневый адрес микрокоманды: {КОП, СМТ}
    wire [7:0]  uaddr = {kop, smt};
    wire [15:0] uword = ucode_rom[uaddr];

    assign alu_s    = uword[2:0];
    assign alu_cn   = uword[3];
    assign ld_a     = uword[4];
    assign ld_b     = uword[5];
    assign ld_out   = uword[6];
    assign ld_pc    = uword[7];
    assign ld_pc_le = uword[8];
    assign ld_flag  = uword[9];
    assign src_sel  = uword[11:10];
    assign ram_we   = uword[12];
endmodule
