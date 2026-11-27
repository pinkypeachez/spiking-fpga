// noch voll parallel aber parametrisiert

module synapse
#(
  parameter N_PRE = 4, N_POST = 1,
  parameter W_W = 8, W_FRAC = 7,
  parameter I_W = 16, //inklusive Vorzeichenbit
  parameter I_FRAC = 14
)
(
   input logic unsigned [N_PRE-1:0]          bitvector,
   output logic signed [I_W-1 :0]            output_current [N_POST]
    );
    
    localparam int FORMAT_SHIFT = I_FRAC - W_FRAC; // Q1.7 -> Q2.14
    
    // Weight matrix
    // TODO: fuer Inferenz-Teil die Gewichte ueber $readmemh laden!!! 
    logic signed [W_W-1:0] weight_matrix [N_PRE*N_POST];
    
    
    initial begin
    for (int i = 0; i < N_PRE*N_POST; i++)
      weight_matrix[i] = 8'sb0_1111111;  
    end 

    logic signed [W_W-1:0] current_weight;
    logic signed [I_W-1:0] acc;
    logic signed [I_W-1:0] shifted_w;
    logic signed [I_W:0]   sum_ext; // 1 bit mehr fuer overflow Erkennung
    
    // overflow Schutz Konstanten (Saettigung)
    localparam logic signed [I_W-1:0] I_MAX = {1'b0, {(I_W-1){1'b1}}};
    localparam logic signed [I_W-1:0] I_MIN = {1'b1, {(I_W-1){1'b0}}}; 
    
    // auf I_W+ 1 bit erweiterte Saettigungsgrenzen (vorzeichen wird erweitert)
     localparam logic signed [I_W:0] I_MAX_EXT = {I_MAX[I_W-1], I_MAX};
     localparam logic signed [I_W:0] I_MIN_EXT = {I_MIN[I_W-1], I_MIN};
    
    always_comb begin
     current_weight = '0;
     acc = '0;
     shifted_w = '0;
     sum_ext = '0;
  
     for (int post = 0; post < N_POST; post++) begin
       acc = '0;
       for (int pre = 0; pre < N_PRE; pre++) 
        if (bitvector[pre]) begin // wenn PRE Neuron gefeuert hat, addiere sein GEwicht auf Akkumulator
          current_weight = (weight_matrix[pre*N_POST + post] ) ;
          
          // Vorzeichenrichtige Erweiterung auf I_W und Ausrichtung auf I_FRAC
          shifted_w = ($signed({{(I_W-W_W){current_weight[W_W-1]}}, current_weight})) <<< FORMAT_SHIFT;

          // Addition mit guard Bit gegen Ueberlauf
          sum_ext = $signed({acc[I_W-1], acc}) + $signed({shifted_w[I_W-1], shifted_w});

          if (sum_ext > I_MAX_EXT) begin
            acc = I_MAX;
          end else if (sum_ext < I_MIN_EXT) begin
            acc = I_MIN;
          end else begin
            acc = sum_ext[I_W-1:0];
          end
        end
      
      output_current[post] = acc;
      end 

     end
   
endmodule
