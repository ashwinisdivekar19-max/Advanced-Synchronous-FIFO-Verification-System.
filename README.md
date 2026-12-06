# Advanced Synchronous FIFO — Digital Design & Verification Lab

A fresh, interactive Python desktop project for demonstrating a parameterized synchronous FIFO. The interface focuses on the digital-design concepts that were missing from the earlier test-runner UI: input signals, a simulated clock edge, the memory array, read/write pointers, occupancy, DATA_OUT, and live FULL/EMPTY/OVERFLOW/UNDERFLOW indicators.

> **Important academic scope:** This deliverable is a Python behavioral FIFO model and verification environment. It is not synthesizable Verilog/SystemVerilog RTL, does not generate an FPGA bitstream, and does not execute native SystemVerilog Assertions (SVA). It provides Python assertion-style invariant checks and an independent reference-queue scoreboard. Do not describe Python-model results as FPGA or silicon measurements.

## Folder structure

```text
Advanced_FIFO_Digital_Design_Lab/
│
├── app.py                         # Main Tkinter desktop application
├── README.md                      # This guide
├── requirements.txt               # No third-party dependencies
├── run_project.bat                # Windows app launcher
├── run_unit_tests.bat             # Windows unit-test launcher
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── fifo.py                    # Synchronous FIFO behavioral model
│   ├── verification.py             # Independent scoreboard + seven suites
│   └── reporting.py                # CSV and Power BI dataset exports
│
├── tests/
│   ├── __init__.py
│   └── test_fifo.py                # Automated unit tests
│
└── reports/
    ├── fifo_master_summary.csv    # Generated after a full campaign
    ├── power_bi_exports/           # Power BI-ready CSVs
    └── ...                         # Other generated results
```

## Requirements

- Windows 10/11 recommended.
- Python 3.10 or newer.
- Tkinter (normally included with the standard Windows Python installer).
- VS Code is recommended.
- Power BI Desktop is optional and is used later to visualize the exported CSV files.

No third-party Python packages are required. `requirements.txt` is intentionally empty apart from a note.

## Run the desktop application

1. Download and extract the ZIP to a normal folder, such as your Desktop.
2. Open the extracted `Advanced_FIFO_Digital_Design_Lab` folder in VS Code.
3. Open the integrated terminal.
4. Run:

```powershell
python app.py
```

On Windows, you can also double-click `run_project.bat`.

If `python` launches an older installation, use the Python executable that has Tkinter installed, for example:

```powershell
& "C:/Users/YOUR_USER/AppData/Local/Programs/Python/Python314/python.exe" app.py
```

## Use the FIFO Simulator tab

The default configuration is an 8-bit FIFO with 8 storage locations.

1. Select DATA WIDTH (4, 8, 16 or 32 bits) and enter a FIFO DEPTH between 1 and 64.
2. Click **APPLY CONFIGURATION / RESET** to create a fresh FIFO with those parameters.
3. Enter DATA_IN as decimal (e.g. `25`) or hexadecimal (e.g. `0x19`).
4. Assert WR_EN and/or RD_EN using the input checkboxes.
5. Click **APPLY RISING CLOCK EDGE** to apply one simulated active edge.
6. Use **WRITE ONE EDGE** or **READ ONE EDGE** for single-operation demonstrations.
7. Assert RESET and apply a clock edge, or use **SYNCHRONOUS RESET** for a reset edge.
8. Watch the memory array, RP/WP markers, COUNT, DATA_OUT and flags update.
9. The clock history records each manual operation. Use **EXPORT MANUAL SIMULATION TRACE** on the reports tab to save it as CSV.

### Simultaneous-operation policy

Acceptance is evaluated from the state immediately before the simulated edge:

- **EMPTY + simultaneous read/write:** write accepted; read rejected; UNDERFLOW event asserted.
- **FULL + simultaneous read/write:** read accepted; write rejected; OVERFLOW event asserted.
- **Partially occupied + simultaneous read/write:** both accepted.
- **RESET asserted:** reset has priority; neither read nor write is accepted.

A GUI clock-edge action represents one simulated rising edge. The application does not model analog timing, a falling edge, metastability or setup/hold timing.

## Verification Lab

Open the **VERIFICATION LAB** tab and click **RUN ALL 7 VERIFICATION SUITES**. You can also select and run one suite. The run executes in a background thread so the window remains responsive.

The seven suites are:

1. Basic FIFO testing — reset, FIFO order, full, empty, overflow and underflow.
2. Assertion-style verification — count range, flag consistency, pointer bounds, memory occupancy and scoreboard checks.
3. Randomized verification — seeded randomized traffic with directed coverage scenarios.
4. Parameterized verification — width/depth combinations including a non-power-of-two depth and depth one.
5. Multi-seed stress testing — ten deterministic seeds, random operations and reset during non-empty operation.
6. Performance analysis — write-heavy, read-heavy, balanced, burst and random workloads; occupancy, throughput and read residence latency.
7. Corner-case verification — simultaneous requests, reset priority, full/empty boundaries and depth-one behavior.

The reference scoreboard calculates expected acceptance using its own queue occupancy. It does not use the FIFO model's FULL or EMPTY flags to decide what the expected result should be.

Functional coverage is a measure of the selected scenarios exercised by the tests. It is not code coverage and is not proof of correctness by itself.

## Performance & Reports tab

After a full verification campaign, the application displays performance metrics and the generated report list. Use:

- **OPEN REPORTS FOLDER** to inspect all CSVs.
- **OPEN POWER BI EXPORTS** to open the flat import folder.
- **EXPORT MANUAL SIMULATION TRACE** to export the operations performed manually in the simulator.

Key Power BI export files include:

- `dashboard_kpis.csv`
- `suite_summary.csv`
- `all_cycle_trace.csv`
- `randomized_cycle_data.csv`
- `functional_coverage.csv`
- `parameter_results.csv`
- `stress_results.csv`
- `performance_summary.csv`
- `performance_trace.csv`
- `corner_case_results.csv`
- `data_dictionary.csv`

In Power BI Desktop, use **Home → Get data → Text/CSV** and import the datasets from `reports/power_bi_exports/`.

Throughput is accepted operations per simulated cycle. Read latency is measured in simulated cycles from acceptance of a write until acceptance of the corresponding read. These are behavioral-model measurements, not FPGA frequency, silicon timing or physical throughput.

## Run unit tests

In the project terminal:

```powershell
python -m unittest discover -s tests -v
```

Or double-click `run_unit_tests.bat`.

## Key concepts for the viva

- FIFO means First In, First Out.
- The write pointer identifies the next location for an accepted write.
- The read pointer identifies the oldest stored item.
- COUNT is the number of occupied entries.
- FULL is true when COUNT equals DEPTH.
- EMPTY is true when COUNT is zero.
- OVERFLOW and UNDERFLOW are event indicators for rejected requests on the most recent edge.
- The scoreboard is an independent reference queue that checks data order and expected acceptance.
- A synchronous reset clears storage state, pointers, count, flags and DATA_OUT.
- Pointer movement wraps around the configured depth, including non-power-of-two depths.

## Limitations and future extension

This project demonstrates FIFO behavior, verification strategy, test automation, data reporting and interactive visualization. It cannot establish RTL synthesizability, timing closure, setup/hold margins, metastability behavior, FPGA resource usage, power consumption or physical hardware performance. A hardware-oriented extension would implement the same interface in synthesizable SystemVerilog, run it in an HDL simulator, add native SVA, and compare RTL traces against this Python reference model.
