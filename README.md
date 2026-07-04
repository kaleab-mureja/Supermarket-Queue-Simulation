# Supermarket Checkout Simulation System

A discrete-event simulation system built using **Python** and **Flask** to model and analyze customer arrivals, cashier workloads, service times, and queue performance in a supermarket environment.  
The system supports **up to 10 cashiers** and **1,000 customers**, generating both **daily** and **weekly** analytical reports with peak-hour prediction.

---

## 📌 Features

- **Poisson-based customer arrival simulation**  
  Uses exponential interarrival times to model realistic customer flow.

- **Multiple cashier support**  
  Dynamically processes queue lengths, event timing, service progression, and idle states.

- **Realistic service-time modeling**  
  Service durations follow a normal distribution for variability.

- **Daily Report Generation**
  - Average waiting time  
  - Average service time  
  - Average queue length  
  - Cashier utilization rate  
  - **Peak hour prediction**

- **Weekly Report Generation**
  - 7-day aggregated simulation  
  - Day-by-day performance summary  
  - Weekly averages  
  - **Peak hour per day (visual + tabular)**

- **Interactive Web Interface**
  Built with Flask + Jinja2 to customize parameters and view results.

---

## 🧠 Technologies Used

- **Python 3.x**
- **Flask**
- **Jinja2**
- **NumPy**
- **Matplotlib**
- **Random / Statistics libraries**

---

## 🛠️ How It Works

The simulation follows a **discrete-event simulation model**, processing events such as:

1. **Customer Arrival Generation**  
   Generated using Poisson distribution (`expovariate`), producing realistic random arrival patterns.

2. **Queue Selection Algorithm**  
   Each arriving customer chooses the cashier with the shortest queue.

3. **Service Scheduling**  
   When a cashier becomes available, customers begin service immediately.

4. **Event Processing**  
   The system records:
   - Arrival time  
   - Start of service  
   - End of service  
   - Waiting time  
   - Service duration  
   - Cashier assignment  

5. **Performance Metrics Collection**  
   Key metrics are aggregated for daily and weekly reports.

6. **Report Visualization**  
   Matplotlib charts are embedded directly into HTML templates.

---

## 🚀 Getting Started

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

## 🚀 Run the Application

### 1. Start the Simulation Server
```bash
python app.py
```

### 2. Access the Interface
After running the server, open your browser and navigate to:
```
http://127.0.0.1:5000/
```

## 📊 Example Use Cases

- Determining the optimal number of cashiers to minimize waiting time
- Analyzing customer flow and checkout bottlenecks
- Predicting peak shopping hours using Poisson-based arrival modeling
- Academic study for system modeling and discrete-event simulation
- Evaluating operational efficiency in supermarkets and retail environments

---

## 📄 Documentation

A full, extended **IEEE-style project documentation** is included, covering:

- **System Design** – Architecture and process flow of the simulation
- **Mathematical Modeling** – Poisson arrivals, exponential interarrival times, service-time distributions
- **Simulation Logic** – Event scheduling, queue management, cashier utilization, performance metrics
- **Implementation Details** – Flask backend, random number generation, data structures, reporting engine
- **Verification & Validation** – Ensuring accuracy of simulation logic and statistical behavior
- **Daily & Weekly Performance Analysis** – Customer statistics, wait times, idle times, queue lengths
- **Peak Hour Identification** – Daily and weekly traffic pattern analysis
- **Visual Reports** – Embedded charts and data tables for interpretation



