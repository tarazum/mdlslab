# SC-001: Return to the current-coupled cooling hypothesis

**Scope.** Does net cold-side heat removal rise with the transport current when that current produces the magnetic field and the shell drive is coupled to it? Site and corridor economics are downstream applications, not inputs to this experiment.

## Additional numerical check

Reused the constant-coefficient DC conditions in [the original report](README.md): hot side 300 K, core radius 20 mm, outer radius 50 mm, core-surface field 12.6 T. Integrated [de' Medici's radial equations (2)–(4)](https://arxiv.org/pdf/1506.01674#page=3) with outward RK4, bisected for the inner temperature and searched the shell electric field in [0, 7] V/m for maximum cooling. Electrical input was evaluated separately as field times the integrated shell current. The 128- and 256-step runs differed by less than 0.0001 K and 0.05 W/m; absolute steady-state energy residuals were below 0.00001 W/m.

| Imposed cold-side heat load (W/m) | Temperature drop (K) | Shell electrical input (kW/m) |
| ---: | ---: | ---: |
| 10 | 29.167 | 3.3948 |
| 100 | 27.108 | 3.4321 |
| 500 | 17.952 | 3.6006 |

The 10 and 500 W/m cases extend the original operating-point check. The field of the core was fixed while the shell drive was re-optimized separately at each load. This tests consistency of the model; it does **not** test automatic cooling as core current rises or show that the core is superconducting.

## Proposed next DC test: freeze the coupling

1. Specify boundary temperatures and geometry. Sweep core transport current so it sets the field; compare zero shell drive, fixed shell current, and shell current proportional to core current with a **fixed** ratio. Obtain shell current by integrating the current-density equation; field drive and total shell current are not interchangeable. Do not re-optimize the ratio at each point.
2. At the same boundary temperatures report net removable cold-side heat and shell input in W/m; include conduction back into the core and electrical heating. Closing heat balance is a numerical check, not proof of an energy advantage. In the constant-coefficient weak-field approximation the useful transverse term can grow quadratically when both currents grow together, but so can Joule heating; the sign and size of the net effect are the actual question.
3. If no positive margin remains across a predeclared useful current interval, stop this coupling/geometry. If a margin survives, formulate the inverse problem: which combinations of measured Nernst coefficient, resistivity and thermal conductivity at the intended field and temperature would meet the cooling load and electrical budget? Treat missing material data as UNKNOWN. Keep AC, material selection and site economics out of this DC test.

[Measured thermoelectric cooling versus current (Chen et al., Fig. 4b)](https://www.nature.com/articles/s41467-023-40648-5.pdf#page=5) is a useful comparison for net-heat reporting. It measures a Peltier device, not the proposed self-field-driven Ettingshausen cable.
