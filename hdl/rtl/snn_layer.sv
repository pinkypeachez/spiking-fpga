module snn_layer
#(
   // Architektur
   parameter N_PRE = 4, N_POST = 1,  
  
  // Leaky Integrate and Fire Parameter
  // Membranpotential Vmem 
    parameter V_W = 16, //Bitbreite: Q2.14 inklusive Vorzeichenbit
    parameter V_FRAC = 14,
  // Threshold
    parameter int V_TH_RAW = 1 << V_FRAC, // Default Threshold = 1
    
  // Synapse Parameter
  // Gewichte 
  // ----------------------------------- TODO: PYTHON GOLDEN MODELL, PERFORMANCE ABHAENGIG VON BITBREITEN EVALUIEREN
    parameter int W_W = 8, // Bitbreite Q1.7 
    parameter int W_FRAC = 7,
  // Synaptic Current i_syn 
    parameter I_W = 16,  // Bitbreite: Q2.14 inklusive Vorzeichenbit
    parameter I_FRAC = 14
)
(
  // input logic          enable,
   input logic                     clk,
   input logic [N_PRE-1:0]         spikes_in,
   output logic [N_POST-1:0]         spikes_out // direkt als Bitvector --> Input in die naechste Schicht
    );

    // VERBINDUNG: Synapse -> LIF
    logic signed [I_W-1:0] synaptic_current[N_POST];
    
     synapse #(
        .N_PRE (N_PRE),
        .N_POST (N_POST),
        .W_W (W_W),
        .W_FRAC (W_FRAC),
        .I_W (I_W),
        .I_FRAC (I_FRAC)
    ) test_synapse (
        .bitvector     (spikes_in),
        .output_current (synaptic_current)
    );
 
 //generate Schleife: hier werden N_POST Leaky Integrate and Fire Neurone instanziert (wird erst bei Goal 3 relevant)
//    for (genvar post = 0; post < N_POST; post++) begin : g_lif
     lif_neuron #(
        .V_W (V_W),
        .V_FRAC(V_FRAC),
        .I_W (I_W),
        .I_FRAC (I_FRAC),
        .V_TH_RAW (V_TH_RAW)
    ) lif (
      .clk(clk),
      // .enable(enable),
      .input_current(synaptic_current[0]), // !!!! [0] wegen "cannot assign an unpacked type to a packed type" error
      .spike(spikes_out));
    
endmodule
