// =====================================================================
// Самопроверяющий тестбенч для задачи №24 (Battery Monitor, оценка «4»).
// Перебирает все 16 значений MMIO_ADC (0..15), проверяет reg_out (1..5)
// и led_bar, выводит лог и пишет временную диаграмму battery_monitor.vcd.
// =====================================================================
`timescale 1ns/1ps
module tb_soc;
    reg        clk = 0;
    reg        rst = 0;
    reg  [3:0] mmio_adc_in = 4'd0;
    wire [3:0] reg_out;
    wire [4:0] led_bar;

    integer    v;
    integer    errors;
    reg  [3:0] exp_level;
    reg  [4:0] exp_led;

    soc_top #(.PROG_HEX("firmware/program.hex")) dut (
        .clk         (clk),
        .rst         (rst),
        .mmio_adc_in (mmio_adc_in),
        .reg_out     (reg_out),
        .led_bar     (led_bar)
    );

    always #5 clk = ~clk; // Тактовая частота 100 МГц (период 10 нс)

    initial begin
        $dumpfile("battery_monitor.vcd");
        $dumpvars(0, tb_soc);

        errors = 0;
        rst = 1;
        #20;
        rst = 0;

        // Даём программе выполнить первый цикл мониторинга
        #1000;

        // Перебираем все возможные значения "напряжения" 0..15
        for (v = 0; v < 16; v = v + 1) begin
            mmio_adc_in = v;
            #4000; // Достаточно для прохождения цикла мониторинга

            if (v <= 3) begin
                exp_level = 4'd1; exp_led = 5'b00001;
            end else if (v <= 6) begin
                exp_level = 4'd2; exp_led = 5'b00011;
            end else if (v <= 9) begin
                exp_level = 4'd3; exp_led = 5'b00111;
            end else if (v <= 12) begin
                exp_level = 4'd4; exp_led = 5'b01111;
            end else begin
                exp_level = 4'd5; exp_led = 5'b11111;
            end

            if (reg_out !== exp_level || led_bar !== exp_led) begin
                $display("[FAIL] V=%2d: reg_out=%0d (ожидалось %0d), led_bar=%b (ожидалось %b)",
                         v, reg_out, exp_level, led_bar, exp_led);
                errors = errors + 1;
            end else begin
                $display("[ OK ] V=%2d -> reg_out=%0d, led_bar=%b", v, reg_out, led_bar);
            end
        end

        if (errors == 0) begin
            $display("TB_SOC: PASS — все 16 значений обработаны корректно");
        end else begin
            $display("TB_SOC: FAIL — ошибок: %0d", errors);
        end
        $finish;
    end
endmodule
