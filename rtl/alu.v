// Combinational ALU. Unsigned arithmetic wraps modulo 2^32.
module ALU(input [7:0] op, input [31:0] a,b, input [4:0] shift,
           output reg [31:0] result);
always @* begin
  case(op)
    3: result=a+b; 4: result=a-b; 5: result=a&b;
    6: result=a|b; 7: result=a^b; 8: result=~a;
    9: result=a<<shift; 10: result=a>>shift;
    default: result=0;
  endcase
end
endmodule
