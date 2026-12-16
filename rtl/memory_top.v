`timescale 1ns/1ps
// =====================================================================
// Память верхнего уровня (Memory Top):
//  - ПЗУ программ 256 x 8 бит (загружается из PROG_HEX через $readmemh)
//  - ОЗУ данных 16 x 4 бита (нужно для задачи №17 на оценку «3»)
// Параметр PROG_HEX позволяет подменять прошивку в тестбенчах.
// =====================================================================
module memory_top #(
    parameter PROG_HEX = "firmware/program.hex"
) (
    input  wire        clk,
    input  wire [7:0]  pc,
    input  wire [3:0]  addr,       // Адрес RAM (поле Data команды LDM/STM)
    input  wire [3:0]  wdata,      // Данные записи в RAM (RegA)
    input  wire        ram_we,     // Строб записи в RAM
    output wire [7:0]  inst,       // Текущая команда из ПЗУ программ
    output wire [3:0]  ram_rdata   // Прочитанные данные из RAM[addr]
);
    reg [7:0] prog_rom [0:255];
    reg [3:0] data_ram [0:15];
    integer i;

    initial begin
        // Инициализация нулями, чтобы не было X в неиспользуемых ячейках
        for (i = 0; i < 256; i = i + 1)
            prog_rom[i] = 8'h00;
        for (i = 0; i < 16; i = i + 1)
            data_ram[i] = 4'h0;

        $readmemh(PROG_HEX, prog_rom);

        // Задача №17 (оценка «3»): исходное число 13 (1101b) в RAM[0]
        data_ram[0] = 4'b1101;
    end

    assign inst      = prog_rom[pc];
    assign ram_rdata = data_ram[addr];

    // Синхронная запись в ОЗУ данных
    always @(posedge clk) begin
        if (ram_we)
            data_ram[addr] <= wdata;
    end
endmodule
