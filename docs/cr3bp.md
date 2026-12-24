# Spatial restricted three-body research module

The original Orbitlab solver investigates two-body integration. This separate module propagates a massless particle in the spatial circular restricted three-body problem (CR3BP), using the rotating barycentric frame used in NASA/JPL's periodic-orbit catalog.

## Reproduction

```sh
python cr3bp.py examples/jpl-earth-moon.json --output halo.json
python cr3bp.py examples/jpl-saturn-titan.json --output butterfly.json
python tools/reproduce_cr3bp.py
python -m unittest -v
```

The two example files reproduce one record each from the **published example JSON** in [NASA/JPL's Three-Body Periodic Orbits API documentation](https://ssd-api.jpl.nasa.gov/doc/periodic_orbits.html), version 1.0. The table was reduced to one row and the count adjusted. These are catalog-computed initial conditions, not tracking measurements. No API request is made by the solver. To analyze a different catalog response, save the JSON locally and use `--index` to select a zero-based row. The input digest records the exact source bytes.

## Equations and diagnostics

Let the smaller mass fraction be μ. Primaries are fixed at (-μ,0,0) and (1-μ,0,0). The effective potential is U=(x²+y²)/2+(1-μ)/r₁+μ/r₂. Acceleration is ∇U+(2vy,-2vx,0). Jacobi constant is C=2U-|v|².

A Dormand-Prince embedded fifth/fourth order step uses the maximum componentwise normalized local error for adaptive control. Integration is clipped at each requested output time. With variational propagation, the analytic Hessian of U defines the Jacobian A of the first-order dynamics. The 6×6 transition matrix obeys Φ'=AΦ, Φ(0)=I, and is integrated at the same tolerances as the state.

The report includes full trajectory, return errors in normalized units and physical scaling supplied by the catalog, drift in C over accepted steps, and the maximum absolute symplectic defect of the transition matrix in rotating velocity coordinates. The canonical momentum is p=v+Ω×r. The transformed symplectic form is K=[[2B,I],[-I,0]], B=skew(0,0,1); the reported defect is max|ΦᵀKΦ−K|. Catalog stability index is recorded as metadata, not independently certified or recomputed. Local error control is not a global error bound. Position return error over one catalog period is a numerical closure diagnostic, not a prediction of navigation accuracy.

## Checks

Compare the two catalog constants and periodic closure; verify the state transition against centered finite differences; check an equilateral equilibrium, time reversal and tolerance refinement. The separate two-body tests remain in place.

![Computed catalog trajectories](cr3bp-catalog.svg)

The model assumes circular primary orbits and point masses; it has no physical body collision model, ephemerides, maneuver planning, finite spacecraft mass, thrust, navigation uncertainty, relativistic effects or operational certification. Near-singularity trial states are rejected. Long unstable integrations amplify round-off and input uncertainty. This research tool is not affiliated with NASA/JPL or suitable for operational spacecraft guidance without independent validation.
