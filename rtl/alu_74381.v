`timescale 1ns/1ps
// 4-разрядное АЛУ ИС 74381 (из ЛР1-ЛР2)
module alu_74381 (
    input  wire [3:0] a,
    input  wire [3:0] b,
    input  wire [2:0] s,   // Код операции S2..S0
    input  wire       cn,  // Вход переноса Cn
    output reg  [3:0] f,   // 4-битный выход результата
    output wire       le   // Флаг (A <= B) для порогового сравнения напряжения
);
    always @(*) begin
        case (s)
            3'b000: f = 4'b0000;               // Очистка (0)
            3'b001: f = b - a - 4'd1 + cn;     // B - A - 1 + Cn
            3'b010: f = a - b - 4'd1 + cn;     // A - B - 1 + Cn (при Cn=1: A - B)
            3'b011: f = a + b + cn;            // A + B + Cn     (при Cn=0: A + B)
            3'b100: f = a ^ b;                 // A XOR B
            3'b101: f = a | b;                 // A OR B
            3'b110: f = a & b;                 // A AND B
            3'b111: f = 4'b1111;               // Все единицы (F)
            default: f = 4'b0000;
        endcase
    end

    assign le = (a <= b);
endmodule
