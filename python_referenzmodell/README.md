### Content
1. [top_level_sv_vergleich.py](top_level_sv_vergleich.py): fixed-point golden model for SystemVerilog lif.sv and synapse.sv modules. 

> It reproduces the neural dynamics of CUBA LIF neuron with exponential synapse from SystemVerilog implementation. Has been used to validate the SystemVerilog implementation of first toy-example of 4-to-1 architecture **(done)**

2. [masquelier2008.py](masquelier2008.py): single-script float Python Implementation of Masquelier et al Paper 2008 **(done)**

#### Refactored code for Masquelier 2008 **(work in progress)**
- [main.py](main.py): entry point. I plan to expand this code with other flags to be able to use is not only for float but also for fixpoint version

- [configs.py](configs.py): config classes 
> 1) DatasetConf: constants from Masquelier Paper 2008 for generation of dataset
> 2) SNNConf: also constants from Masquelier paper (LIF and STDP parameters)
- [dataset_generation.py](dataset_generation.py): as the name says - dataset generation
> generate_dataset(data_conf, seed) with seed for reproducibility
- [snn_dynamics.py](snn_dynamics.py): runs the LIF neuron & exponential synapse dynamics. Can be executed in inferency only or stdp mode.
- [analysis.py](analysis.py): helpfunction for evaluating the results

##### How to use main.py

```bash
python main.py [-m {stdp,inference}] [-i WEIGHTS.npy] [-o OUT.npy] [-s SEED]
```
##### main.py -help output:
```
Masquelier 2008: inference only / STDP learning

optional arguments:
  -h, --help            show this help message and exit
  -m {stdp,inference}, --mode {stdp,inference}
                        stdp: STDP learning, inference: input frozen weights with -i flag (default: stdp)
  -i INPUT, --input INPUT
                        Weight file (.npy). You cant start inference mode without a weight file!
  -s SEED, --seed SEED  You can specify a seed for dataset generation. Ignored in inference mode! In inference mode it is parsed from the weight file name

```

##### examples:

```bash
# STDP MODE: learn from scratch from dataset, generated with seed 0, weights will be saved to weights_float_0.npy
python main.py -m stdp -s 0

# INFERENCE MODE: inference with frozen weights
python main.py -m inference -i weights_float_0.npy
```
