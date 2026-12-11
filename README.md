**Movement Analytics Pipeline**
An end-to-end data pipeline that ingests, cleans, and models real patient session data from game-based upper-limb therapy (Beable Armable), then turns it into movement metrics and muscle-level insights on weakness and recovery over time.

**Overview**
Patients with upper-body paralysis perform therapy through interactive games on the Beable Armable system. Each session generates high-frequency movement data. This project converts that raw, noisy data into a structured, analysis-ready form and uses it to answer three questions:

**How is each patient's movement quality changing session over session?
Which muscles or muscle groups are weak?
Which muscles show measurable improvement over the course of therapy?**

**Pipeline Stages**
1 Designed and built the ingestion, cleaning, and transformation pipeline for live patient data
2 Defined schemas and structured raw session logs into consistent, queryable datasets
3 Implemented validation and quality checks for missing, corrupt, and outlier readings
4 Built the feature layer that computes movement parameters per session
5 Mapped movement data to a pre-defined muscle dataset to enable muscle-level analysis
6 Produced longitudinal outputs for tracking progress over time

**1. Ingestion**
Collects session data generated during game-based therapy for multiple patients. Handles varying file formats, session lengths, and sampling irregularities. [source format: CSV / JSON / DB]

**2. Cleaning & Validation**
Removal of duplicates and corrupted records
Handling of missing values and sensor dropouts
Outlier detection and filtering
Timestamp alignment and normalisation across sessions
Data quality checks before downstream processing

**3. Structuring**
Raw logs are reorganised into a consistent schema keyed by patient, session, game, and timestamp, enabling reliable joins and time-series analysis. 

**4. Feature Engineering**
Movement parameters computed per session to quantify performance, for example [range of motion, speed, smoothness, accuracy, reaction time, ...]

**5. Muscle Mapping**
Movement features are joined with a pre-mapped muscle dataset that links movements to the muscles involved, so results can be reported at the muscle level rather than only the game level.

**6. Progress Analysis**
Metrics are compared across sessions to:
Identify weak muscles (consistently low performance)
Identify improving muscles (positive trend over time)
Summarise overall patient progress


**Tech Stack**
[Python] [Pandas] [NumPy] [SciPy]
[CSV] [SQL] [PKL]
[Matplotlib] [Seaborn] [Plotly]
[Jupyter] [VS Code] [Git]


# data_analytics_rev
1. Clone the repository
2. Create environment:
   conda env create -f environment.yml
3. Activate environment:
   conda activate myenv
