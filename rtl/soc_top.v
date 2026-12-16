`timescale 1ns/1ps
// =====================================================================
// Верхний уровень SoC.
// Поддерживает:
//  - Задачу №17 (оценка «3»): перевод числа в двоичный массив в RAM
//  - Задачу №24 (оценка «4»): Battery Monitor (MMIO_ADC -> LED-шкала 1..5)
// =====================================================================
module soc_top #(
    parameter PROG_HEX = "firmware/program.hex"
) (
    input  wire       clk,
    input  wire       rst,
    input  wire [3:0] mmio_adc_in,   // Вход MMIO: "напряжение" батареи (0..15)
    output wire [3:0] reg_out,       // Выходной регистр RegOUT (уровень 1..5)
    output reg  [4:0] led_bar        // 5-сегментная светодиодная шкала
);
    cpu_core #(.PROG_HEX(PROG_HEX)) u_cpu (
        .clk         (clk),
        .rst         (rst),
        .mmio_adc_in (mmio_adc_in),
        .reg_out     (reg_out)
    );

    // Декодер 5-сегментной шкалы заряда батареи (от 1 до 5 делений)
    always @(*) begin
        case (reg_out)
            4'd1:    led_bar = 5'b00001; // 1 деление  (V = 0..3)
            4'd2:    led_bar = 5'b00011; // 2 деления  (V = 4..6)
            4'd3:    led_bar = 5'b00111; // 3 деления  (V = 7..9)
            4'd4:    led_bar = 5'b01111; // 4 деления  (V = 10..12)
            4'd5:    led_bar = 5'b11111; // 5 делений  (V = 13..15)
            default: led_bar = 5'b00000;
        endcase
    end
endmodule
