# SC-001 · Single-layer cable self-cooling under DC

[Українська версія](README.uk.md)

**Question:** Can a numerical model of the cooling layer reproduce the published results, and how much electrical power does it draw under a specified thermal load? This is a computational experiment, not a test on a physical sample.

**Source:** [L. de’ Medici, arXiv:1506.01674](https://arxiv.org/pdf/1506.01674#page=4), equations (2)–(5), Figure 2, and supplementary equations (10)–(16). The constant coefficients from Figure 2 in SI units are electrical resistivity 2.5×10⁻⁵ Ω·m, thermal conductivity 6.2 W/(m·K), and Nernst coefficient 35 µV/(K·T), with B₀=12.6 T and r₀=0.02 m. We assume Tₕ=300 K for the numerical comparison; the Figure 2 caption does not explicitly specify this temperature.

## Reproduction

Tested with Python 3.12.16 on Linux x86_64 using only the standard library. From the experiment directory:

```sh
python -m unittest -v
python solver.py
```

We solve equations (2)–(4) with B(r)=B₀r₀/r. Starting at the inner boundary, RK4 integrates temperature and radial heat flow per unit length, H(r)=2πr qᵣ(r). Bisection finds the inner temperature Tₗ that gives 300 K at the outer boundary. The inner heat load H(r₀) is specified in W/m. We independently calculate the shell’s electrical input E·I by integrating current density from equation (2) and check it against H(R)−H(r₀). Acceptance tolerances: change in Tₗ between 128 and 256 steps <0.01 K, outer-temperature residual <10⁻⁷ K, and relative energy-balance residual <10⁻⁶. See [results.json](results.json) for the data.

## Figure 2: three zero-load points

We digitized the square markers for B∝1/r from PDF page 4 at 224 dpi using crop (180,174,952,654). Within the crop, y=18 corresponds to 0.35 and y=310 to 0.10; marker centers are at y=233, 301, and 335. Estimated reading uncertainty is ±0.0015 in ΔT/Tₗ. We set the comparison tolerance of 0.012 before calculating the result.

| R/r₀ | Digitized | Numerical search over E | Absolute difference |
|---:|---:|---:|---:|
| 1.5 | 0.16592 | 0.16712 | 0.00120 |
| 2.5 | 0.10771 | 0.10863 | 0.00092 |
| 3.5 | 0.07860 | 0.07932 | 0.00072 |

All three points are within tolerance. This check does not cover the entire curve, the thin-layer limit, or the two-layer model in Figure 3.

## Similar temperature drops, different electrical inputs

For R/r₀=2.5 at zero load, setting E by equation (5) gives ΔT=29.26 K and 2.912 kW/m. Direct numerical minimization of Tₗ using the full radial equations gives ΔT=29.40 K and 3.391 kW/m. At 100 W/m the corresponding results are 26.97 K / 2.943 kW/m and 27.11 K / 3.432 kW/m. The supplement describes equations (5)/(14) as exact for the model; in our implementation of the full radial system, the settings differ. This is a reproducibility observation, not a claim that the paper is wrong.

At the same load of 100 W/m, if the target is only Tₗ=275 K, the lower-field branch draws 1.773 kW/m and rejects 1.873 kW/m of heat. This is 48.35% less shell electricity than the maximum-cooling setting, which reaches a different Tₗ; it is not a comparison between two transmission lines. It is the lower input of the two settings found for that target, not a system-wide optimum. Even before adding other costs for this configuration, conventional-line losses at equivalent service would need to exceed 1.77 kW/m for K>1 to remain possible.

**Limits:** The model does not include a real line load, power supplies, contacts, external heat rejection, or core material; K is undetermined. The next comparison should hold delivered power and allowable core temperature fixed across both lines. Reject the configuration if even an optimistic balance cannot give K>1; leave the result open if parameters are missing.

## Follow-up

- [Matched DC service and corridor value](DC-SERVICE-AND-CORRIDOR.md): physical feasibility, a conventional line reference, and a separate lifecycle break-even screen.
- [Current-coupled net cooling](CURRENT-COUPLING.md): additional DC model checks and the next physical test, before site economics.
