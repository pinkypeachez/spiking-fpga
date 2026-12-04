### Content
- [top_level_sv_vergleich.py](top_level_sv_vergleich.py): fixed-point golden model for SystemVerilog neuron and synapse modules. It reproduces the neural dynamics of CUBA LIF neuron with exponential synapse. Has been used to validate the SystemVerilog implementation of first toy-example of 4-to-1 architecture **(done)**
- [masquelier2008.py](masquelier2008.py): single-script float Python Implementation of Masquelier et al Paper 2008 **(done)**
- [masq_multiple_runs.py](masq_multiple_runs.py):  refactored version of masquelier2008.py, split into `generate_dataset()`, `run_simulation()` and `hit_rate()`. 
Used for 1) multiple runs with different seeds to see when learning occurs 2) as the futher basis for inference-only tests and the fixed-point version **(work in progress)**
- playground.ipynb: dont mind this existing (scratch notebook)