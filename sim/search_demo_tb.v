`timescale 1ns/1ps
module search_demo_tb;
reg clk=0,reset=1;
wire halted,fault;
wire [31:0] retired;
integer cycles=0;
soc_top #("firmware/search_manual.hex",100) dut(
 .clk(clk),.reset(reset),.buttons(5'd0),.debug_index(4'd0),
 .halted(halted),.fault(fault),.retired(retired));
always #5 clk=~clk;
always @(posedge clk) if(!reset) cycles<=cycles+1;
initial begin
 repeat(2) @(negedge clk);
 reset=0;
 $readmemb("firmware/search_data.bin",dut.mem.ram);
 wait(halted);#1;
 if(fault) $fatal(1,"CPU fault");
 $display("RESULT %0d %0d %0d",dut.mem.ram[64],retired,cycles);
 $finish;
end
initial begin #1000000;$fatal(1,"CPU timeout");end
endmodule
