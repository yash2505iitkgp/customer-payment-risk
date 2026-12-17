# Consumer Payment Risk Prediction & Collection Strategy

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Scikit--Learn-orange)
![Dashboard](https://img.shields.io/badge/Dashboard-Streamlit-red)
![Data Analysis](https://img.shields.io/badge/Data%20Analysis-Pandas-green)

## Project Overview

This project develops a machine learning-based decision support system for
Electricity Distribution Companies (DISCOMs) to predict consumer payment
behaviour and recommend appropriate collection actions.

The system combines payment risk prediction with business rules to help
collection teams prioritise consumers, manage operational resources and
reduce unnecessary interventions.

The application provides an interactive Streamlit dashboard for reviewing
consumer-level predictions, collection recommendations and squad priorities.

## Problem Statement

Electricity distribution companies face challenges in identifying consumers
who are likely to delay payments or leave their electricity bills unpaid.

Applying the same collection strategy to every consumer can increase
operational costs and lead to unnecessary customer contact.

The objective of this project is to answer three key questions.

- Will the consumer pay the bill by its due date?
- Will the bill remain unpaid 60 days after its due date?
- Which collection action should be recommended based on payment risk,
  outstanding balance and operational constraints?

## Key Features

- Consumer payment risk prediction
- Bill-level payment behaviour analysis
- Data quality assessment and validation
- Time-based model training and evaluation
- Probability calibration analysis
- Rule-based collection recommendations
- Enforcement squad prioritisation
- Consumer and bill-level lookup
- Fairness and bias assessment
- Shadow-mode comparison
- Controlled pilot design and outcome tracking
- Interactive Streamlit dashboard
- Downloadable recommendation reports

## Technology Stack

| Technology | Purpose |
|-----------|---------|
| Python | Application development |
| Pandas | Data processing and analysis |
| NumPy | Numerical computation |
| Scikit-learn | Machine learning and evaluation |
| Joblib | Model persistence |
| Streamlit | Interactive dashboard |
| Jupyter Notebook | Exploratory analysis and experimentation |

## Dataset

The project uses historical electricity billing, payment and consumer
information supplied for the analysis.

| Dataset | Description |
|---------|-------------|
| consumer_master.csv | Consumer and connection information |
| bills.csv | Historical electricity bills |
| payments.csv | Payment transactions |
| disputes.csv | Consumer dispute records |
| status_history.csv | Connection status history |
| bill_eligibility.csv | Bill eligibility and exclusion reasons |
| supervised_train.csv | Historical labelled modelling dataset |
| scoring_pending.csv | Bills requiring risk prediction |
| audit_only.csv | Attributes used for fairness assessment |
| pending_truth.csv | Payment outcomes for offline evaluation |

Evaluation labels are stored separately from the model training inputs.

### Dataset Summary

| Description | Records |
|-------------|--------:|
| Historical labelled bills | 142,270 |
| Time-safe training bills | 93,049 |
| Validation bills | 18,510 |
| Test bills | 18,693 |
| Bills scored for offline evaluation | 11,637 |
| Historical payment transactions | 174,677 |

## Machine Learning Approach

Two independent prediction models are used to estimate different aspects
of consumer payment behaviour.

### 1. Unpaid at 60 Days

**Model — Logistic Regression**

Predicts the probability that a bill will remain unpaid 60 days after
its due date.

This prediction supports collection prioritisation and long-term
payment risk assessment.

### 2. Paid by Due Date

**Model — Histogram Gradient Boosting Classifier**

Predicts the probability that a consumer will fully pay a bill by
its due date.

This prediction supports early payment reminders and preventive
collection actions.

### Model Input Features

The selected models use the following features.

- Arrears amount
- Current electricity charges
- Units billed
- Number of previous bills

Geographical and socio-economic attributes are excluded from model
training and used separately for fairness assessment.

## Model Evaluation

The models were evaluated using time-based data splits to reduce the
risk of information leakage.

The evaluation includes model comparison, probability calibration,
threshold analysis and retrospective evaluation on the supplied
payment outcomes.

### Revised Model Performance

Results from the retrospective evaluation of 11,637 bills.

| Prediction Target | Average Precision | Brier Score |
|-------------------|------------------:|------------:|
| Unpaid at 60 days | 0.9776 | 0.1369 |
| Paid by due date | 0.8751 | 0.0288 |

Higher Average Precision indicates better positive-class ranking.

Lower Brier Score indicates lower probability prediction error.

These results represent offline evaluation on the supplied dataset.
A fresh billing cycle is required for independent prospective validation.

## Collection Recommendation System

The system combines predicted payment probabilities, outstanding balances,
payment records and eligibility rules to recommend collection actions.

| Recommendation | Purpose |
|----------------|---------|
| No Action | No immediate collection intervention |
| SMS | Payment reminder |
| Call | Direct payment follow-up |
| SMS + Call | Combined reminder and telephone follow-up |
| Squad Visit | Prioritised field visit recommendation |
| Squad Waitlist | Eligible cases awaiting visit capacity |
| Contact Review | Missing or invalid contact information |
| Balance Review | Uncertain payment allocation |
| Eligibility Review | Cases requiring additional verification |
| Linked Case | Older or related bills requiring coordinated handling |

### Default Decision Parameters

| Parameter | Default Value |
|-----------|--------------:|
| High-risk probability threshold | 30% |
| Paid-by-due probability threshold | 50% |
| Minimum overdue balance | INR 2,000 |
| Estimated cost per squad visit | INR 200 |
| Available squad visit slots | 50 |
| SMS follow-up period | 5 days |

These parameters are provisional assumptions for offline analysis.
Operational thresholds require DISCOM approval.

## Squad Prioritisation

The system identifies high-risk consumers with significant outstanding
balances that remain unpaid after the due date.

Eligible cases are ranked using the following formula.

```text
Squad Priority Score =
    (Probability of Non-Payment × Outstanding Overdue Balance)
    / Estimated Visit Cost
```

The ranking helps allocate limited field collection resources.

The current approach assumes equal visit effectiveness across consumers.
Actual intervention effectiveness requires historical action and outcome
records.

### Offline Squad Analysis

Under the default dashboard settings, using the review date of
16 December 2025.

| Description | Count |
|-------------|------:|
| Bills evaluated | 11,637 |
| Squad candidates | 1,721 |
| Prioritised squad visits | 50 |
| Waitlisted candidates | 1,671 |

All field visit recommendations require human verification and approval.

## Streamlit Dashboard

The dashboard provides four main sections.

### Overview

- Collection action distribution
- Recommended collection workload
- Billing month filters
- Configurable operational parameters
- Downloadable recommendation reports

### Bill Lookup

- Search by Bill ID or Consumer ID
- Original bill-issue recommendation
- Updated collection recommendation
- Payment risk probabilities
- Outstanding balance
- Days overdue
- Recommendation explanation

### Squad Visits

- Ranked squad candidates
- Available visit capacity
- Outstanding overdue balances
- Priority scores
- Shortlisted and waitlisted consumers

### Shadow Comparison

- Model recommendations
- Historical payment outcomes
- Staff action coverage
- Recommendation comparison
- Model performance monitoring

## Example Bill IDs

The following bill IDs can be used to explore the dashboard with
the default settings.

| Bill ID | Expected Recommendation |
|---------|-------------------------|
| C004602-36 | Squad Visit |
| C000003-36 | Call |
| C000009-36 | SMS |
| C000123-36 | SMS + Call |
| C000007-35 | No Action |

Recommendations may change when the review date or operational
parameters are modified.

## Project Structure

```text
Customer-Payment-Risk/
│
├── README.md
│
└── Consumer_Payment_Risk/
    │
    ├── data/
    │   ├── raw/
    │   └── hidden_truth/
    │
    ├── notebooks/
    │   └── data_reading.ipynb
    │
    ├── reports/
    │   ├── Consumer_Payment_Risk_Final_Report.docx
    │   ├── data_audit.md
    │   ├── model_card.md
    │   ├── fairness_audit.csv
    │   ├── frozen_models_revised.joblib
    │   ├── pending_predictions_revised.csv
    │   ├── revised_zip_evaluation.csv
    │   ├── shadow_comparison.csv
    │   ├── shadow_summary.csv
    │   ├── domestic_pilot_tracking_draft.csv
    │   └── Additional evaluation reports
    │
    ├── src/
    │   ├── collection_actions.py
    │   ├── squad_ranking.py
    │   ├── compare_shadow_actions.py
    │   └── analyze_controlled_pilot.py
    │
    ├── dashboard.py
    └── requirements.txt
```

## Installation and Setup

### 1. Download the Repository

Download and extract the repository or clone it using Git.

Open the repository in VS Code.

### 2. Navigate to the Project Directory

```powershell
cd Consumer_Payment_Risk
```

### 3. Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate the virtual environment on Windows.

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Run the Streamlit Dashboard

```powershell
python -m streamlit run dashboard.py
```

Open the local application in your browser.

```text
http://localhost:8501
```

## Reproducing the Analysis

Open the following Jupyter Notebook.

```text
notebooks/data_reading.ipynb
```

Run the notebook cells sequentially using the configured Python
environment.

The notebook covers data validation, exploratory data analysis,
feature selection, model training, evaluation, calibration,
recommendation generation and pilot preparation.

The dashboard uses the supplied shadow comparison report and raw
transaction records to generate the decision replay.

## Fairness and Responsible AI

The project includes checks to support responsible collection decisions.

- Exclusion of sensitive attributes from model training
- Rural and urban performance comparisons
- Socio-economic group analysis
- False-positive and missed-payment analysis
- Payment and eligibility verification
- Human oversight for enforcement decisions

Consumer protection and operational eligibility must be verified
before field intervention.

## Shadow Mode and Controlled Pilot

The project includes a framework for comparing model recommendations
with actual collection actions.

A controlled pilot structure is also provided to support future
measurement of intervention effectiveness.

The supplied dataset contains payment outcomes but does not include
verified historical staff collection actions.

Consequently, live action agreement, intervention response and
incremental payment recovery remain pending until operational
records are collected.

## Future Enhancements

- Integration with live DISCOM billing systems
- Automated collection action logging
- Intervention response modelling
- Uplift modelling
- Dynamic squad resource allocation
- Continuous model monitoring and retraining
- Real-time payment status updates

## Conclusion

This project demonstrates how machine learning and operational rules
can support electricity payment risk assessment and collection planning.

The system provides an integrated workflow covering data analysis,
risk prediction, collection recommendations, squad prioritisation
and operational monitoring.

---

**Project Domain:** Electricity Distribution and Revenue Collection

**Application:** Machine Learning and Decision Support Systems
