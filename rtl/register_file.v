`timescale 1ns/1ps
// =====================================================================
// Блок регистров процессора (Register File):
//  - RegA   (аккумулятор, 4 бита)
//  - RegB   (буферный регистр операнда, 4 бита)
//  - RegOut (выходной регистр, 4 бита)
//  - FlagLE (флаг сравнения A <= B, 1 бит)
// =====================================================================
module register_file (
    input  wire       clk,
    input  wire       rst,
    input  wire       ld_a,
    input  wire       ld_b,
    input  wire       ld_out,
    input  wire       ld_flag,
    input  wire [3:0] alu_f,
    input  wire [3:0] b_in,
    input  wire       alu_le,
    output reg  [3:0] reg_a,
    output reg  [3:0] reg_b,
    output reg  [3:0] reg_out,
    output reg        flag_le
);
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            reg_a   <= 4'h0;
            reg_b   <= 4'h0;
            reg_out <= 4'h0;
            flag_le <= 1'b0;
        end else begin
            if (ld_a)    reg_a   <= alu_f;
            if (ld_b)    reg_b   <= b_in;
            if (ld_out)  reg_out <= alu_f;
            if (ld_flag) flag_le <= alu_le;
        end
    end
endmodule
