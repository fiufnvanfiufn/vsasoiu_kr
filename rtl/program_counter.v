`timescale 1ns/1ps
// =====================================================================
// Счётчик команд (PC) и счётчик микротактов (СМТ).
// Синхронная логика по фронту clk: в каждом такте выполняется один
// микротакт команды (smt = 0..15), после 15-го PC увеличивается на 1.
// При переходе PC <= {3'b000, jump_imm, 1'b0} (target_addr = imm * 2)
// и smt сбрасывается в 0, поэтому новая команда начинает выполнение
// с микротакта 0 без пропусков.
// =====================================================================
module program_counter (
    input  wire       clk,
    input  wire       rst,
    input  wire       do_jump,   // Строб перехода (JMP или JLE при LE=1)
    input  wire [3:0] jump_imm,  // Поле операнда команды перехода
    output reg  [7:0] pc,
    output reg  [3:0] smt
);
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            pc  <= 8'h00;
            smt <= 4'h0;
        end else if (do_jump) begin
            pc  <= {3'b000, jump_imm, 1'b0};
            smt <= 4'h0;
        end else if (smt == 4'hF) begin
            pc  <= pc + 8'd1;
            smt <= 4'h0;
        end else begin
            smt <= smt + 4'd1;
        end
    end
endmodule
