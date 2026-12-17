`timescale 1ns/1ps
// =====================================================================
// Интерактивный тестбенч для демонстрации обеих задач.
// Запуск:
//   vvp build/tb_interactive.vvp +X=5   — задача №17 (X = 0..15)
//   vvp build/tb_interactive.vvp +V=8   — задача №24 (V = 0..15)
// =====================================================================
module tb_interactive;
    reg        clk = 0;
    reg        rst_x = 0;
    reg        rst_v = 0;
    reg  [3:0] mmio_adc_in = 4'd0;

    wire [3:0] reg_out_x, reg_out_v;
    wire [4:0] led_bar_x, led_bar_v;

    integer xval, vval;
    reg [3:0] x4, v4;

    soc_top #(.PROG_HEX("firmware/task3_program.hex")) dut_x (
        .clk         (clk),
        .rst         (rst_x),
        .mmio_adc_in (mmio_adc_in),
        .reg_out     (reg_out_x),
        .led_bar     (led_bar_x)
    );

    soc_top #(.PROG_HEX("firmware/program.hex")) dut_v (
        .clk         (clk),
        .rst         (rst_v),
        .mmio_adc_in (mmio_adc_in),
        .reg_out     (reg_out_v),
        .led_bar     (led_bar_v)
    );

    always #5 clk = ~clk;

    initial begin
        if ($value$plusargs("X=%d", xval)) begin
            x4 = xval[3:0];
            rst_x = 1;
            #20;
            dut_x.u_cpu.u_memory.data_ram[0] = x4;
            rst_x = 0;
            #10000;
            $display("RESULT X=%0d RAM1=%0d RAM2=%0d RAM3=%0d RAM4=%0d",
                     x4,
                     dut_x.u_cpu.u_memory.data_ram[1],
                     dut_x.u_cpu.u_memory.data_ram[2],
                     dut_x.u_cpu.u_memory.data_ram[3],
                     dut_x.u_cpu.u_memory.data_ram[4]);
            $finish;
        end else if ($value$plusargs("V=%d", vval)) begin
            v4 = vval[3:0];
            mmio_adc_in = v4;
            rst_v = 1;
            #20;
            rst_v = 0;
            #4000;
            $display("RESULT V=%0d LEVEL=%0d LED=%05b", v4, reg_out_v, led_bar_v);
            $finish;
        end else begin
            $display("NO_INPUT: use +X=<0..15> or +V=<0..15>");
            $finish;
        end
    end
endmodule
