### Welcome to my journey in learning about Spiking Neural Networks and implementing them on FPGA!
------------------
This is a self-chosen university project running from November 2026 to March 2027.

In this time I would like to accomplish following goals:

> All 3 steps will be implemented in **Python** (float and fixpoint) and then in 
> **SystemVerilog** and tested on the **FPGA** with the same data.

**MUST** (core goals):
1. first, implement an **inference-only SNN** on a synthetic dataset from Masquelier Paper (2008)*, with 2000 to 1 Architecture using CUBA LIF neuron (exp synapse)

   I chose this synthetic data because of known ground truth: I know exactly where the pattern is and it lets me measure success (hits, false alarms, latency) and directly see whether my learning works

2. second, implement **Pair Based STDP** with reduced symmetric nearest-neighbor spike pairing (because it's the type of pairing used in the Paper) for **on-device** learning

*Since debugging on FPGA can take much more time than planned, I have split the goals into core goals and a stretch goal*

**SHOULD** (stretch goal):

3. third, extend the project with further features from Masquelier Paper of 2009** -  **winner-take-all (WTA) and lateral inhibition** and extend the Architecture to 2000 to 3 
<details>
   <summary><b>References</b></summary>

*Masquelier T, Guyonneau R, Thorpe SJ (2008) Spike Timing Dependent Plasticity Finds the Start of Repeating Patterns in Continuous Spike Trains. PLoS ONE 3(1): e1377. 

**Masquelier T, Guyonneau R, Thorpe SJ. Competitive STDP-based spike pattern learning. Neural Comput. 2009 May;21(5):1259-76. doi: 10.1162/neco.2008.06-08-804. PMID: 19718815.
</details>


### Tracking my progress (presentations from meetings):

<details>
   <summary><b>1. Meeting: 19. November 2026</b></summary>

<br>

<a href="./project_diary/meetings/meeting1.pdf">
  <img src="./project_diary/meetings/meeting1.gif" alt="Meeting Slides" width="400">
</a>

[Presentation in .pdf](./project_diary/meetings/meeting1.pdf)
</details>

<details>
<summary><b>2. Meeting: 3. Dezember 2026</b></summary>

<br>

<a href="./project_diary/meetings/meeting2.pdf">
  <img src="./project_diary/meetings/meeting2.gif" alt="Meeting Slides" width="400">
</a>

[Presentation in .pdf](./project_diary/meetings/meeting2.pdf)
</details>

<summary><b>3. Meeting: 17. Dezember 2026</b></summary>

<br>

<a href="./project_diary/meetings/meeting3.pdf">
  <img src="./project_diary/meetings/meeting3.gif" alt="Meeting Slides" width="400">
</a>

[Presentation in .pdf](./project_diary/meetings/meeting3.pdf)


### Roadmap:
#### Phase 1: 4-to-1 prototype 
- [X]  RTL building blocks in SystemVerilog: LIF Neuron + synapse + top layer (test on 4 to 1 Architecture,preliminary bitwidths from papers, update after finalized fixed point model)
- [X]  Verification of previous TODO (SystemVerilog Testbench +  bit-exact comparison against fixpoint python version, 4 to 1 Architecture)

#### Phase 2: Implementing Python Golden Model following Masquelier et al 2008 (2000-to-1 architecture)
- [X]  Python Golden Model (float)
- [X]  Python Golden Model (fixed point): quantize the float model + define bit widths for futher RTL implementation

#### Phase 3: scale to 2000-to-1 on FPGA (inference only) 
- [ ] Adapt RTL to final design (bitwidths from frozen fixed point model) 
- [ ] Refactor the synapse core for 2000 neuron inputs + AXI Stream
- [ ] Time Muliplexed Core (?)
- [ ] Inference only run on FPGA with the same data as the Python model

#### Phase 4: on device STDP learning
- [ ] RTL implementation of pair-based STDP

*End of MUST goals*