# ORBITLAB

**A reproducible numerical laboratory for idealized orbital dynamics.**

A dependency-free Python research prototype comparing fourth-order Runge–Kutta and velocity Verlet on the normalized planar two-body problem. Track conservation of energy and angular momentum, measure convergence and export trajectory data for independent analysis.

## Run

Python 3.10+.

```sh
python -m unittest -v
python orbitlab.py benchmark --eccentricity 0.3
python orbitlab.py simulate --method verlet --eccentricity 0.3 --steps 2048 --csv trajectory.csv
```

## Mathematical model

The relative position satisfies r'' = -r / |r|^3, with gravitational parameter and semimajor axis normalized to 1. The initial state is at periapsis and the analytical period is 2π. Both algorithms use fixed steps; the benchmark compares return-to-start position error for integer periods and maximum relative invariant drift.

The benchmark is deterministic and produces JSON. The CSV output contains normalized time, position, velocity and diagnostics. The included benchmark results are numerical experiments, not real satellite observations.

## Limitations

Idealized 2D point-mass dynamics only. No real spacecraft, atmosphere, perturbations, maneuver planning, collision prediction or operational guidance. High eccentricity requires finer step sizes; conservation diagnostics alone do not establish trajectory accuracy. No safety-critical certification. Not affiliated with any space agency.

## Reproduce the results

```sh
python orbitlab.py benchmark --eccentricity 0.3 > results.json
```

Compare values within numerical tolerances across Python and hardware platforms. See the tests for the exact assertions. MIT licensed.
