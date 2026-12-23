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

## Result: fixed current coupling at a 25 K lift (2026-12-22)

**Outcome: negative for this specified configuration and interval.** As transport current increases, both the field-dependent cooling contribution and the shell's electrical input can increase. But the proportional and fixed-current arms cannot maintain a 25 K temperature lift without external cooling. Even with zero additional imposed thermal load, heat flows into the core. This closes the screened configuration, not the general hypothesis.

### Configuration and procedure

The numerical diagnostic uses the constant coefficients of the original Figure 2 reproduction, not measured material curves: resistivity 2.5e-5 Ω·m, conductivity 6.2 W/(m·K), Nernst coefficient 35e-6 V/(K·T), radii 20 and 50 mm. The core and outer boundary temperatures are clamped to 275 and 300 K. For the ideal long cylindrical DC conductor, the surface field is B₀ = μ₀ Icore/(2πr₀) = 1e-5 T/A × Icore. This is only 10 mT at 1 kA, rather than the independently prescribed 12.6 T in the original reproduction. The core temperature here is a diagnostic boundary condition, not a superconducting transition claim.

The exploratory fixture uses a fixed grid of 0, 250, 500, 555.56, 750 and 1,000 A. For each point compare:

- Open shell: I_shell = 0, not E = 0.
- Fixed current: I_shell = 0.4199812225 A.
- Proportional current: I_shell = 0.0007559662005 × I_core.

The ratio comes from the weak-field, equal-temperature optimum evaluated at the midpoint temperature of 287.5 K, then mapped to total shell current at the fixed temperature lift. The fixed arm matches the proportional arm at 555.56 A. Neither drive is tuned at individual test points. The grid and settings are an exploratory diagnostic, not a new preregistered material experiment.

Let a = N B₀ r₀, A = π(R²−r₀²), and ΔT = Th−Tc. From the integrated electrical equation, E = (ρ I_shell − 2πaΔT)/A. We solved the radial equations by shooting on the signed cold-side heat flow Qc with fixed boundary temperatures, using RK4 at 128 and 256 mesh steps, and compared heat-balance closure against E·I_shell. Positive Qc would be cold-side heat removal; negative Qc indicates heat entering the core. No separate cold load was imposed (the most favorable case for positive margin). Electrical input is shell-only, excluding conversion, the core and other system costs.

### Numerical evidence

| I_core (A) | Open Qc (W/m) | Fixed minus open (mW/m) | Proportional minus open (mW/m) | Fixed electricity (mW/m) | Proportional electricity (mW/m) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.00 | -1062.865408033 | -0.237414 | 0.000000 | 0.668391 | 0.000000 |
| 250.00 | -1062.865406404 | -0.032491 | 0.044139 | 0.650892 | 0.127475 |
| 500.00 | -1062.865401517 | 0.172432 | 0.176556 | 0.633393 | 0.509898 |
| 555.56 | -1062.865399988 | 0.217970 | 0.217970 | 0.629504 | 0.629504 |
| 750.00 | -1062.865393371 | 0.377355 | 0.397251 | 0.615893 | 1.147271 |
| 1000.00 | -1062.865381968 | 0.582278 | 0.706224 | 0.598394 | 2.039592 |

All 18 points are negative. At 1 kA the proportional arm improves Qc by 0.706224 mW/m compared with open shell while drawing 2.039592 mW/m. Actual Qc is still −1062.864676 W/m. The fixed arm improves Qc by 0.582278 mW/m. The change between 128 and 256 steps is below 4.2e-8 W/m for all points, and the heat balance residual is below 3.1e-12 W/m. A separate sign control at equal boundary temperatures (300 K, ±10 mT, ±2.5 mV/m) gave Qc = +0.733621 mW/m for matching signs and −1.905317 mW/m for opposite signs, both at 1.649336 mW/m shell input. Reversing both signs restores the first result. Equal input under reversal is specific to the zero-lift fixture; it cannot be assumed at finite lift.

### Continuous bound over the screened interval

This failure is not just the result of a poor choice of proportionality ratio. With L = ln(R/r₀), g = (R²−r₀²)/(2L)−r₀², integrating the same steady-state equations and eliminating the radial heat flow gives

    Qc = −2πkΔT/L + (2πa²/(ρL)) ∫[r₀,R] T T'/r² dr
         + 2πa Tc E/ρ − πg E²/ρ.

Integration by parts bounds the integral by

    U = (Th²/R² − Tc²/r₀² + 330²(1/r₀²−1/R²))/2

for any temperature profile within 0–330 K. This bound does not require a monotone temperature profile. The last two terms are bounded above by πa²Tc²/(ρg) by completing the square in E. Consequently, for B₀ ≤ 10 mT in magnitude, the two positive correction bounds total at most 0.001132497 W/m, compared with 1062.865408 W/m of passive inward conduction. Thus Qc ≤ −1062.864275 W/m (rounded upward) for any constant shell field satisfying these constant-coefficient model assumptions and the temperature cap. This conditional analytical bound is not a theorem about other materials, geometries, lifts, ranges or external fields.

### Reproduction

The following self-contained JavaScript was run in a V8 runtime, with no model calls or hardware dependencies. It evaluates all 18 points, checks boundary/mesh/energy consistency, and calculates the continuous bound. The prior Python solver and its frozen results are unchanged.

```js
console.log((() => {
const r0=.02, R=.05, rho=2.5e-5, k=6.2, N=35e-6;
const Tc=275, Th=300, L=Math.log(R/r0), p=Math.PI;
const A=p*(R*R-r0*r0), g=(R*R-r0*r0)/(2*L)-r0*r0;
const ratio=(A*N*1e-5*r0*287.5/g+2*p*N*1e-5*r0*(Th-Tc))/rho;
const fixed=ratio*(10000/18);
function solve(core, shell, n) {
  const a=N*1e-5*core*r0, E=(rho*shell-2*p*a*(Th-Tc))/A;
  const h=(R-r0)/n;
  function f(r,t,q) {
    const nb=a/r, d=nb*nb*t/rho-k;
    if (!(d<0)) throw Error("invalid local coefficient");
    const dt=(q/(2*p*r)-nb*t*E/rho)/d;
    return [dt, 2*p*r*E*(E+nb*dt)/rho];
  }
  function shoot(q) {
    let t=Tc;
    for(let i=0;i<n;i++) {
      const r=r0+i*h, u=f(r,t,q);
      const v=f(r+h/2,t+h*u[0]/2,q+h*u[1]/2);
      const w=f(r+h/2,t+h*v[0]/2,q+h*v[1]/2);
      const z=f(r+h,t+h*w[0],q+h*w[1]);
      t+=h*(u[0]+2*v[0]+2*w[0]+z[0])/6;
      q+=h*(u[1]+2*v[1]+2*w[1]+z[1])/6;
    }
    return [t,q];
  }
  let lo=-1100, hi=-1000;
  if(!(shoot(lo)[0]>=Th && shoot(hi)[0]<=Th)) throw Error("not bracketed");
  for(let i=0;i<55;i++) {
    const m=(lo+hi)/2;
    if(shoot(m)[0]>Th) lo=m; else hi=m;
  }
  const Q=(lo+hi)/2, [hot,out]=shoot(Q), P=E*shell;
  return {Q,P,hot,heatResidual:out-Q-P};
}
const table=[];
for(const I of [0,250,500,10000/18,750,1000]) {
  const arms=[0,fixed,ratio*I].map(shell=>{
    const x=solve(I,shell,128), y=solve(I,shell,256);
    if(Math.abs(y.Q-x.Q)>1e-6 || Math.abs(y.heatResidual)>1e-8 ||
       Math.abs(y.hot-Th)>1e-8) throw Error("numerical check failed");
    return y;
  });
  table.push({I,arms});
}
const aMax=N*.01*r0;
const U=(Th**2/R**2-Tc**2/r0**2+330**2*(1/r0**2-1/R**2))/2;
const bound=-2*p*k*(Th-Tc)/L+2*p*aMax*aMax*U/(rho*L)+
            p*aMax*aMax*Tc*Tc/(rho*g);
return {ratio,fixed,table,bound};
})());
```

### Exit and limits

Do not continue tuning the same shell at this temperature lift and current interval: even zero extra load cannot be cooled. This screen does not rule out a thermomagnetic pumping effect at much smaller temperature lifts or other measured coefficients and geometries. It does not establish a room-temperature superconductor. A different candidate requires its own defensible parameters and a new acceptance interval; energy economics and AC operation remain outside this result. No physical cable was constructed or measured.
