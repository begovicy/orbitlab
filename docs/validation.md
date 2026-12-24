# Numerical validation

## Reference model

For the normalized planar elliptic problem, the mean anomaly is M = t (modulo 2 pi). Solve E - e sin(E) = M for eccentric anomaly E. With a = mu = 1, the exact state is

- x = cos(E) - e
- y = sqrt(1-e^2) sin(E)
- vx = -sin(E)/(1-e cos(E))
- vy = sqrt(1-e^2) cos(E)/(1-e cos(E))

The solver uses Newton iteration safeguarded by a bracket on [-pi, pi]. Residual tolerance is 2e-15; this is a floating-point reference, not an arbitrary precision oracle.

## Diagnostics

Compare the integrator against the reference at every output time. Position and velocity errors are Euclidean distances in normalized units. RMS position error gives equal weight to the uniformly spaced samples, including endpoints. The observed position convergence order is log(error_coarse/error_fine)/log(N_fine/N_coarse); it uses maximum trajectory position error. Expected asymptotic orders are two for velocity Verlet and four for classical RK4, subject to timestep, orbit eccentricity and floating-point error.

## Reproduction

Run the unit suite, then generate benchmark data:

```sh
python -m unittest -v
python orbitlab.py benchmark --eccentricity 0.3
python orbitlab.py benchmark --eccentricity 0.7
```

The tests include circular and elliptic analytical checks, periodicity, finite-difference velocity checks, energy/angular momentum identities and convergence-order checks. These are internal numerical checks for an idealized model. They do not validate spacecraft trajectories, certify software, or establish independent peer review. For large eccentricities or long integrations, choose finer steps and verify convergence; a coarse method may leave the physical elliptic solution.
