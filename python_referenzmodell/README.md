
#### Content of this README.md:
- [Folder structure](#folder-structure)
- [Implementation details](#implementation-details)
- [Usage](#usage)
  - [run_float.py](#how-to-use-run_floatpy)

### Folder structure

```text
python_referenzmodell/
├── common/           # general functions for both float and fixpoint (configs, dataset generation..)
├── float_implementation/       # only float relevant code
├── fixpoint_implementation/    # fixed-point relevant code AND golden model for SystemVerilog
├── archive/                    # original implementation of Masquelier paper (..and old stuff)
│
├── run_float.py     # runs STDP learning OR inference mode (after Masquelier Paper), usage is explained below
└── run_bitwidth_sweep.py       # fixpoint inference for different bitwidths (imports the frozen weights learned from run_float.py script)
```

----------------------------------------------------------------------------------------
### Implementation details
Some additional information about the code files. I decided to describe them in the chonological order as they were developed, because they build on each other

#### THE FIRST STEP: float implementation of Masquelier 2008 **(done)**
- [masquelier2008.py](archive/masquelier2008.py): single-script float Python Implementation of Masquelier et al Paper 2008 
This code is basically the fundament for the restructured code in /common and /float_implementation folders. 

#### Float implementation **(done)**
- [run_float.py](run_float.py): entry point 

- [configs.py](common/configs.py): config classes 
> 1) DatasetConf: constants from Masquelier Paper 2008 for generation of dataset
> 2) SNNConf: also constraints from Masquelier paper (LIF and STDP parameters)
- [dataset_generation.py](common/dataset_generation.py): as the name says - dataset generation
> generate_dataset(data_conf, seed) with seed for reproducibility
- [snn_dynamics.py](float_implementation/snn_dynamics.py): runs the LIF neuron & exponential synapse dynamics. Can be executed in inferency only or stdp mode.
- [analysis.py](common/analysis.py): helpfunction for evaluating the results

#### Fixed-Point Implementation **(done...I guess)**
1. [fpga_validation.py](fixpoint_implementation/fpga_validation.py): fixed-point golden model for SystemVerilog lif.sv and synapse.sv modules. 

> It reproduces the neural dynamics of CUBA LIF neuron with exponential synapse from SystemVerilog implementation. Has been used to validate the SystemVerilog implementation of first toy-example of 4-to-1 architecture **(done)**

- [run_bitwidth_sweep.py](run_bitwidth_sweep.py): inference only with frozen weights from float implementation
______________________________________________________________________
### Usage
##### How to use run_float.py

```bash
python run_float.py [-m {stdp,inference}] [-i WEIGHTS.npy] [-o OUT.npy] [-s SEED]
```

<details>
<summary>run_float.py --help output</summary>
 
```text
Masquelier 2008: inference only / STDP learning
 
optional arguments:
  -h, --help            show this help message and exit
  -m {stdp,inference}, --mode {stdp,inference}
                        stdp: STDP learning, inference: input frozen weights with -i flag (default: stdp)
  -i INPUT, --input INPUT
                        Weight file (.npy). You cant start inference mode without a weight file!
  -s SEED, --seed SEED  You can specify a seed for dataset generation. Ignored in inference mode! In inference mode it is parsed from the weight file name
```
 
</details>
 

##### examples:

```bash
# STDP MODE: learn from scratch from dataset, generated with seed 0, weights will be saved to weights_float_0.npy
python run_float.py -m stdp -s 0

# INFERENCE MODE: inference with frozen weights
python run_float.py -m inference -i weights_float_0.npy
```
