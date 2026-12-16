// =====================================================================
// Самопроверяющий тестбенч для задачи №17 (оценка «3»):
// перевод числа X из RAM[0] в двоичный массив RAM[1..4].
// Загружает прошивку firmware/task3_program.hex, для нескольких X
// сбрасывает процессор, задаёт RAM[0] и проверяет RAM[1..4].
// =====================================================================
`timescale 1ns/1ps
module tb_task3;
    reg        clk = 0;
    reg        rst = 0;
    reg  [3:0] mmio_adc_in = 4'd0;
    wire [3:0] reg_out;
    wire [4:0] led_bar;

    reg  [3:0] test_values [0:6];
    reg  [3:0] x;
    integer    i;
    integer    errors;

    // Удобные для просмотра в GTKWave/VCD псевдонимы ячеек RAM[0..4]
    wire [3:0] ram0 = dut.u_cpu.u_memory.data_ram[0];
    wire [3:0] ram1 = dut.u_cpu.u_memory.data_ram[1];
    wire [3:0] ram2 = dut.u_cpu.u_memory.data_ram[2];
    wire [3:0] ram3 = dut.u_cpu.u_memory.data_ram[3];
    wire [3:0] ram4 = dut.u_cpu.u_memory.data_ram[4];

    soc_top #(.PROG_HEX("firmware/task3_program.hex")) dut (
        .clk         (clk),
        .rst         (rst),
        .mmio_adc_in (mmio_adc_in),
        .reg_out     (reg_out),
        .led_bar     (led_bar)
    );

    always #5 clk = ~clk; // 100 МГц

    initial begin
        $dumpfile("task3_binary.vcd");
        $dumpvars(0, tb_task3);

        test_values[0] = 4'd0;
        test_values[1] = 4'd1;
        test_values[2] = 4'd5;
        test_values[3] = 4'd8;
        test_values[4] = 4'd10;
        test_values[5] = 4'd13;
        test_values[6] = 4'd15;

        errors = 0;

        for (i = 0; i < 7; i = i + 1) begin
            x = test_values[i];

            // Сброс и подача исходного числа в RAM[0]
            rst = 1;
            #20;
            dut.u_cpu.u_memory.data_ram[0] = x;
            rst = 0;

            // Программа ~31 команда, ждём выхода в цикл DONE
            #10000;

            if (dut.u_cpu.u_memory.data_ram[1] !== {3'b000, x[3]} ||
                dut.u_cpu.u_memory.data_ram[2] !== {3'b000, x[2]} ||
                dut.u_cpu.u_memory.data_ram[3] !== {3'b000, x[1]} ||
                dut.u_cpu.u_memory.data_ram[4] !== {3'b000, x[0]}) begin
                $display("[FAIL] X=%2d (%b): RAM[1..4]=%0d%0d%0d%0d, ожидалось %b%b%b%b",
                         x, x,
                         dut.u_cpu.u_memory.data_ram[1],
                         dut.u_cpu.u_memory.data_ram[2],
                         dut.u_cpu.u_memory.data_ram[3],
                         dut.u_cpu.u_memory.data_ram[4],
                         x[3], x[2], x[1], x[0]);
                errors = errors + 1;
            end else begin
                $display("[ OK ] X=%2d (%b) -> RAM[1..4]=%0d%0d%0d%0d",
                         x, x,
                         dut.u_cpu.u_memory.data_ram[1],
                         dut.u_cpu.u_memory.data_ram[2],
                         dut.u_cpu.u_memory.data_ram[3],
                         dut.u_cpu.u_memory.data_ram[4]);
            end
        end

        if (errors == 0) begin
            $display("TB_TASK3: PASS — все 7 тестовых значений корректны");
        end else begin
            $display("TB_TASK3: FAIL — ошибок: %0d", errors);
        end
        $finish;
    end
endmodule
