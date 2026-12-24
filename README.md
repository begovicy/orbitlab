<p align="center">
  <img src="assets/cover.png" width="100%" alt="orbitlab research project cover" />
</p>

# ORBITLAB

**A reproducible numerical laboratory for idealized orbital dynamics.**

A dependency-free Python research prototype comparing fourth-order Runge–Kutta and velocity Verlet on the normalized planar two-body problem. Track conservation of energy and angular momentum, compare against a Kepler-equation reference along the entire trajectory, measure observed convergence order and export data for independent analysis.

## Interactive browser workbench

![Actual ORBITLAB workbench after a completed RK4 run](assets/workbench.png)

This is a screenshot of the running application, not a design mock-up. Start the optional local interface from the repository root:

```sh
python webapp.py
```

Open http://127.0.0.1:8765 in your browser. Select an integrator, eccentricity, step count and number of periods; run the simulation and inspect the numerical trajectory, analytical reference, position error, energy and angular momentum drift. Export the sampled trajectory and full-run summary as JSON. [Velocity Verlet screenshot](assets/workbench-verlet.png).

The application binds only to loopback and uses Python's standard library; no external web service, runtime package or account is required. Stop with Ctrl+C. It is not a production web server. Screenshots were captured from the real application with the optional Playwright script in tools/capture_workbench.py; Python and Playwright plus Chromium are required only to reproduce the screenshots.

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

## Validation results

For eccentricity 0.3 over one normalized period, the maximum position errors measured against the analytical reference were:

| Steps | Velocity Verlet | RK4 |
| ---: | ---: | ---: |
| 128 | 1.99949e-2 | 8.95916e-6 |
| 256 | 4.98723e-3 | 4.71483e-7 |
| 512 | 1.24606e-3 | 2.68678e-8 |
| 1024 | 3.11467e-4 | 1.60159e-9 |

The last refinement gives observed orders 2.0002 and 4.0683, respectively. These are measured local numerical results, not external verification. See [validation methodology](docs/validation.md) and the [benchmark data](benchmarks/).

## Limitations

Idealized 2D point-mass dynamics only. No real spacecraft, atmosphere, perturbations, maneuver planning, collision prediction or operational guidance. High eccentricity requires finer step sizes; conservation diagnostics alone do not establish trajectory accuracy. No safety-critical certification. Not affiliated with any space agency.

## Reproduce the results

```sh
python orbitlab.py benchmark --eccentricity 0.3 > results.json
```

Compare values within numerical tolerances across Python and hardware platforms. See the tests for the exact assertions. MIT licensed.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.

## Computational demonstration

![Normalized orbital trajectory, RK4, eccentricity 0.3.](assets/demo.gif)

Normalized orbital trajectory, RK4, eccentricity 0.3. This animation is generated from the implementation and its documented example, not a measured physical or clinical experiment. [MP4 video](assets/demo.mp4) | [Result still](assets/result.png) | [Open media generation source](https://github.com/begovicy/begovicy/blob/main/tools/render_media.py).

## Actual command-line output

![Captured output from a real execution of the CLI](assets/cli-preview.png)

This image renders an excerpt of actual output, not a separate graphical interface. [Full captured output](assets/cli-output.txt) · [Reproduction script and example fixtures](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py). The capture uses public or fabricated example inputs; temporary directory paths are redacted.
