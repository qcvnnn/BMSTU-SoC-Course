module Speed_Accel(input [31:0] score,output [31:0] delay_ms);
wire [31:0] scaled=score>>2;
assign delay_ms=(scaled>180) ? 32'd20 : 32'd200-scaled;
endmodule
