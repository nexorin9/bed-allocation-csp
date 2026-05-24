# Inpatient Bed Multi-Constraint Intelligent Allocation and Cross-Department Coordination System

This project models inpatient bed allocation as a CP-SAT multi-constraint optimization problem, using the OR-Tools CP-SAT solver to intelligently recommend bed assignments under multiple constraints including patient priority, nursing level, department consultation, and gender restrictions. Nurses can scan a QR code to receive optimal department admission recommendations, reducing the manual cross-department coordination effort required to find available beds.

## Core Concepts

### CP-SAT Bed Allocation Model

This project models the inpatient bed allocation problem as a **CP-SAT (Constraint Programming - Satisfiability Theory)** multi-constraint optimization problem:

- **Decision Variables**: Each patient is assigned to a specific bed in a specific department (0/1 binary variables)
- **Hard Constraints**: Gender matching, nursing level limits, consultation mutual exclusion (must be satisfied)
- **Soft Constraints**: Higher priority patients get priority admission, cross-department consultation patients get priority proximity (optimization objectives)

### Why CP-SAT?

| Feature | CP-SAT | Traditional Linear Programming |
|---------|--------|-------------------------------|
| Constraint Expressiveness | Supports logical and set constraints | Linear constraints only |
| Problem Modeling | More intuitive | More complex |
| Solver Efficiency | Efficient for large-scale combinatorial problems | Slower for large-scale problems |
| Unsatisfiable Explanation | Can explain conflicting constraints | Difficult to explain |

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     User Interaction Layer                  │
├──────────────────────┬──────────────────────────────────────┤
│   Python CLI         │        TypeScript/Node.js CLI + Web  │
│   (Solver Core)      │        (Color Report + Web Visual)   │
├──────────────────────┴──────────────────────────────────────┤
│                     Core Engine Layer                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ Data Sim     │  │ Constraint   │  │ CP-SAT       │   │
│  │ Layer        │  │ Modeling     │  │ Solver       │   │
│  │ patient_     │  │ bed_         │  │ cp_model.    │   │
│  │ generator    │  │ allocation   │  │ CpSolver     │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
├─────────────────────────────────────────────────────────────┤
│                     Data Layer                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ Patient Data │  │ Bed Status   │  │ Constraint   │   │
│  │ CSV          │  │ CSV          │  │ Config JSON  │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Environment Requirements

- Python 3.10+
- Node.js 18+
- OR-Tools 9.0+

### Installation

#### Python Solver

```bash
cd bed-allocation-csp
pip install ortools pandas pytest
```

#### TypeScript CLI + Web

```bash
cd bed-allocation-csp
npm install
```

### Running Examples

#### Generate Test Data

```bash
# Generate patient data (50 patients)
python -m data.patient_generator --count 50 --seed 42

# Generate bed status data
python -m data.bed_status_generator --occupied-rate 0.75

# Generate default constraint config
python -m data.constraint_config_generator
```

#### Python CLI Solve

```bash
python -m src.cli --patients data/patients.csv --beds data/beds.csv --constraints data/constraints.json --solve_timeout 60
```

#### TypeScript CLI Solve

```bash
npx ts-node src/cli.ts solve --patients ../data/patients.csv --beds ../data/beds.csv
```

#### TypeScript CLI Interactive Mode

```bash
npx ts-node src/cli.ts interactive
```

#### Start Web Service

```bash
cd web
npm run start
# Access http://localhost:3000
```

## CLI Usage

### Python CLI Subcommands

```bash
python -m src.cli [subcommand] [options]
```

#### solve

```bash
python -m src.cli solve --patients data/patients.csv --beds data/beds.csv --constraints data/constraints.json
```

Options:
- `--patients`: Patient data file path
- `--beds`: Bed data file path
- `--constraints`: Constraint config file path
- `--solve_timeout`: Solve timeout in seconds, default 60
- `--output`: Output file path
- `--format`: Output format (json/table), default table
- `--verbose`: Verbose output

#### batch

```bash
python -m src.cli batch --input-dir data/batch/ --output-dir results/
```

### TypeScript CLI Subcommands

```bash
npx ts-node src/cli.ts [subcommand] [options]
```

#### solve

```bash
npx ts-node src/cli.ts solve --patients ../data/patients.csv --beds ../data/beds.csv
```

#### interactive

```bash
npx ts-node src/cli.ts interactive
# Input patient ID → System query → Output recommended department + reason → Nurse confirm/reject
```

#### status

```bash
npx ts-node src/cli.ts status
```

#### history

```bash
npx ts-node src/cli.ts history
```

## API Documentation

Web service default port **3000**.

### Bed Status API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/beds` | GET | Get all department bed statuses |
| `/api/beds/:deptId` | GET | Get specific department bed details |

### Patient API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/patients/pending` | GET | Get list of patients pending allocation |

### Solve API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/solve` | POST | Execute bed allocation solver |

Request example:

```json
{
  "patients": [
    {"patient_id": "P001", "gender": "M", "priority": 3, "nursing_level": 2}
  ],
  "timeout": 60
}
```

Response example:

```json
{
  "status": "OPTIMAL",
  "allocations": [
    {"patient_id": "P001", "dept_id": "D003", "bed_id": "B012", "reason": "Priority recommendation: Urology, nursing level matched, consultation department nearby"}
  ],
  "statistics": {
    "solve_time": 0.23,
    "objective": 156.5
  }
}
```

## Constraint Configuration

### Hard Constraints (Must be Satisfied)

1. **Gender Matching**: Male and female patients cannot share the same ward
2. **Nursing Level Limit**: Each bed has a maximum nursing level restriction
3. **Consultation Mutual Exclusion**: Departments required for simultaneous consultation cannot be the same department

### Soft Constraints (Optimization Objectives)

1. **Patient Priority**: Higher priority (larger value) patients get priority allocation
2. **Proximity Principle**: Patients with consultation needs get priority for beds near the consultation department

### Constraint Configuration Example (constraints.json)

```json
{
  "hard_constraints": {
    "gender_match": true,
    "nursing_level_limit": true,
    "consult_mutual_exclusion": true
  },
  "soft_constraints": {
    "priority_weight": 10.0,
    "proximity_weight": 5.0
  }
}
```

## Extension Methods

### 1. Adding New Constraints

Add new constraint methods in `src/bed_allocation_model.py`:

```python
def add_custom_constraint(self, model, variables):
    # Add custom constraint logic
    pass
```

### 2. Adding New Data Sources

Add new data loaders in `src/data_loader.py`:

```python
class CustomLoader:
    def load(self, path):
        # Custom data loading logic
        pass
```

### 3. Multi-Objective Optimization

Use multi-objective optimization extension in `src/bed_allocation_model.py`:

```bash
python -m src.cli solve --multi-objective --objective1 distance --objective2 priority
```

## Project Structure

```
bed-allocation-csp/
├── src/                    # Python source code
│   ├── bed_allocation_model.py  # Constraint model
│   ├── bed_solver.py           # CP-SAT solver
│   ├── constraint_explainer.py # Conflict explainer
│   ├── recommendation_generator.py # Recommendation reason generator
│   ├── data_loader.py        # Data loader
│   ├── cli.py               # CLI entry point
│   └── logger.py            # Logging system
├── data/                   # Data directory
│   ├── patient_generator.py      # Patient data generator
│   ├── bed_status_generator.py   # Bed status generator
│   ├── constraint_config_generator.py # Constraint config generator
│   └── examples/            # Example data
├── web/                    # TypeScript Web
│   ├── src/
│   │   ├── index.ts        # Express service
│   │   └── routes/        # API routes
│   └── public/            # Static pages
├── tests/                 # Python tests
└── scripts/               # Utility scripts
```

## Tech Stack

- **Python**: OR-Tools CP-SAT, pandas, pytest
- **TypeScript/Node.js**: Express, chalk, commander
- **Frontend**: Vanilla JS + CSS

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
