# Advanced Synchronous FIFO Verification System

## 📌 Project Overview

The **Advanced Synchronous FIFO Verification System** is a Python-based project designed to simulate and verify the functionality of a Synchronous FIFO (First In First Out) architecture.

The project focuses on validating FIFO read and write operations, handling boundary conditions, performing randomized testing, and analyzing system performance through different verification techniques.

## 🎯 Project Objectives

- Understand the working of Synchronous FIFO architecture.
- Simulate FIFO read and write operations.
- Verify Full and Empty flag conditions.
- Detect Overflow and Underflow conditions.
- Perform randomized and parameterized testing.
- Evaluate functional coverage and performance.

## 🚀 Key Features

- FIFO Read and Write Operations
- Reset Functionality
- Full and Empty Flag Verification
- Overflow and Underflow Detection
- Randomized Verification
- Parameterized Testing
- Stress Testing
- Corner-Case Verification
- Performance Analysis
- CSV-Based Verification Reports

## 🛠️ Technologies Used

- Python
- VS Code
- CSV
- Power BI (for visualization, if applicable)

## 🧪 Verification Methodology

The system includes multiple verification modules:

| Verification Module | Purpose |
|---|---|
| Basic Testing | Checks basic FIFO operations |
| Randomized Testing | Tests different random input sequences |
| Parameterized Testing | Tests different FIFO widths and depths |
| Stress Testing | Evaluates behavior under repeated operations |
| Performance Testing | Measures throughput, latency and occupancy |
| Corner-Case Testing | Checks boundary and exceptional conditions |

## 📊 Verification Results

The project achieved the following results:

| Test Category | Result |
|---|---|
| Randomized Verification | 1019/1019 Passed |
| Parameterized Testing | 4 configurations passed |
| Stress Testing | 100% Pass Rate |
| Performance Testing | 5005/5005 Passed |
| Corner-Case Testing | 23/23 Passed |

### Parameter Configurations

- Width 4, Depth 4
- Width 8, Depth 8
- Width 16, Depth 16
- Width 32, Depth 32

## 📁 Project Structure

```text
Advanced-Synchronous-FIFO-Verification-System/
│
├── main.py
├── project_panel.py
│
├── test/
│   ├── test.py
│   ├── parameter_test.py
│   ├── stress_test.py
│   ├── performance_test.py
│   └── corner_case_test.py
│
├── reports/
│   ├── fifo_cycle_results.csv
│   └── fifo_coverage.csv
│
└── README.md
```

## ▶️ How to Run the Project

**Step 1:** Clone the repository.

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

**Step 2:** Navigate to the project directory.

```bash
cd Advanced-Synchronous-FIFO-Verification-System
```

**Step 3:** Run the main verification program.

```bash
python main.py
```

**Note:** Install any required dependencies before running the project.

## 📈 Learning Outcomes

- Understanding Synchronous FIFO architecture.
- Learning memory management and pointer operations.
- Understanding digital verification concepts.
- Implementing randomized and parameterized testing.
- Analyzing functional coverage and performance metrics.
- Developing Python-based verification solutions.

## 👩‍💻 Author

**Ashwini S. Divekar**

Electronics Engineering | VLSI Design and Technology

## ⭐ Acknowledgement

This project was developed as part of my final-year academic project to strengthen my knowledge of digital design, FIFO architecture, and verification methodologies.
