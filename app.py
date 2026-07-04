from flask import Flask, render_template, request, redirect, url_for
from datetime import timedelta
import random
import matplotlib.pyplot as plt
import io
import base64
import math

app = Flask(__name__)

SIM_HOURS = 12  # 8 AM to 8 PM
OPEN_TIME = 8   # 8 AM

# --- Helpers ---
def satisfaction_from_wait_min(wait_min):
    if wait_min <= 5:
        return 5
    if wait_min <= 15:
        return 4
    if wait_min <= 30:
        return 3
    if wait_min <= 60:
        return 2
    return 1

# --- Poisson Arrival Generator ---
def generate_customers(total_customers):
    """
    Generate customers using a Poisson Arrival Process.
    Inter-arrival times follow an Exponential distribution:
        T = -ln(U) / λ
    where λ is the mean arrival rate per minute.
    """
    customers = []

    total_minutes = SIM_HOURS * 60
    # avoid division by zero
    lambda_rate = total_customers / total_minutes if total_minutes > 0 else 0.000001

    current_time = 0.0  # minutes since opening

    for i in range(1, total_customers + 1):
        u = random.random()
        # guard if lambda_rate is zero (very unlikely), fallback to small value
        if lambda_rate <= 0:
            inter_arrival = 1.0
        else:
            inter_arrival = -math.log(u) / lambda_rate
        current_time += inter_arrival

        # cap arrival at last minute index
        arrival_min = min(int(current_time), total_minutes - 1)

        customers.append({
            'id': i,
            'arrival_minute': arrival_min
        })

    customers = sorted(customers, key=lambda x: x['arrival_minute'])

    if customers:
        # First customer arrives exactly at opening time for consistency
        customers[0]['arrival_minute'] = 0
        customers = sorted(customers, key=lambda x: x['arrival_minute'])

        # Reassign IDs based on sorted arrival sequence
        for idx, c in enumerate(customers, start=1):
            c['id'] = idx

    return customers

# --- Simulation functions ---
def simulate_day(cashiers, total_customers):
    customers = generate_customers(total_customers)

    # Build per-minute arrival counts for analytics
    total_minutes = SIM_HOURS * 60
    minute_counts = [0] * total_minutes
    for c in customers:
        m = c.get('arrival_minute', 0)
        if 0 <= m < total_minutes:
            minute_counts[m] += 1
        else:
            # safety cap
            minute_counts[-1] += 1

    # compute hourly arrivals (12 bins)
    arrival_by_hour = []
    for h in range(SIM_HOURS):
        start = h * 60
        end = start + 60
        arrival_by_hour.append(sum(minute_counts[start:end]))

    # compute peak 60-minute window
    window_size = 60  # minutes
    max_sum = 0
    max_start = 0
    if total_minutes >= window_size:
        # initial window
        current_sum = sum(minute_counts[0:window_size])
        max_sum = current_sum
        max_start = 0
        for i in range(1, total_minutes - window_size + 1):
            # slide window: subtract minute_counts[i-1], add minute_counts[i+window_size-1]
            current_sum = current_sum - minute_counts[i - 1] + minute_counts[i + window_size - 1]
            if current_sum > max_sum:
                max_sum = current_sum
                max_start = i
    else:
        # fallback: whole day
        max_sum = sum(minute_counts)
        max_start = 0

    peak_start_min = max_start  # minutes after opening
    peak_end_min = min(max_start + window_size - 1, total_minutes - 1)

    # format human-readable times (HH:MM)
    def fmt_minute(m):
        total_minutes_since_midnight = (OPEN_TIME * 60) + m
        hh = total_minutes_since_midnight // 60
        mm = total_minutes_since_midnight % 60
        return f"{int(hh):02d}:{int(mm):02d}"

    peak_start = fmt_minute(peak_start_min)
    peak_end = fmt_minute(peak_end_min)
    peak_count = int(max_sum)

    # generate arrivals-by-hour chart (bar)
    fig_a, ax_a = plt.subplots(figsize=(8, 3.5))
    hours_labels = []
    for h in range(SIM_HOURS):
        start_hour = OPEN_TIME + h
        end_hour = start_hour + 1
        hours_labels.append(f"{start_hour}:00\n-{end_hour}:00")
    ax_a.bar(hours_labels, arrival_by_hour, edgecolor='black')
    ax_a.set_xlabel("Hour")
    ax_a.set_ylabel("Number of Arrivals")
    ax_a.set_title("Arrivals by Hour (8:00 - 20:00)")
    plt.xticks(rotation=0)
    plt.tight_layout()
    buf_a = io.BytesIO()
    plt.savefig(buf_a, format='png')
    plt.close(fig_a)
    arrival_chart_base64 = base64.b64encode(buf_a.getvalue()).decode('utf-8')

    # --- continue with original serving simulation (unchanged logic) ---
    cashier_end_times = [0.0] * cashiers
    cashier_idle_times = [0.0] * cashiers
    customer_logs = []

    closing_time_seconds = SIM_HOURS * 60 * 60
    block_unserved = False

    for customer in customers:
        arrival_sec = customer['arrival_minute'] * 60

        served = False
        start_str = "-"
        end_str = "-"
        wait_time_seconds = "-"
        service_time_seconds = "-"
        total_time_seconds = "-"
        cashier_assigned = "-"
        items = "-"

        if not block_unserved:
            earliest_cashier = min(range(cashiers), key=lambda i: cashier_end_times[i])
            start_service_sec = max(arrival_sec, cashier_end_times[earliest_cashier])

            items_random = random.randint(5, 10)
            service_time = items_random * 30
            end_service_sec = start_service_sec + service_time

            if end_service_sec <= closing_time_seconds:
                served = True
                idle_time = max(0.0, arrival_sec - cashier_end_times[earliest_cashier])
                cashier_idle_times[earliest_cashier] += idle_time

                cashier_end_times[earliest_cashier] = end_service_sec

                start_str = str(timedelta(seconds=int(start_service_sec + OPEN_TIME * 3600)))[:-3]
                end_str = str(timedelta(seconds=int(end_service_sec + OPEN_TIME * 3600)))[:-3]

                wait_time_seconds = int(start_service_sec - arrival_sec)
                service_time_seconds = int(service_time)
                total_time_seconds = wait_time_seconds + service_time_seconds
                cashier_assigned = earliest_cashier + 1
                items = service_time_seconds // 30

            else:
                block_unserved = True
                idle_time = max(0.0, arrival_sec - cashier_end_times[earliest_cashier])
                cashier_idle_times[earliest_cashier] += idle_time

        customer_logs.append({
            'id': customer['id'],
            'arrival_time': str(timedelta(seconds=int(arrival_sec + OPEN_TIME * 3600)))[:-3],
            'start_service_time': start_str,
            'end_service_time': end_str,
            'items': items,
            'wait_time': wait_time_seconds,
            'service_time': service_time_seconds,
            'total_time': total_time_seconds,
            'cashier': cashier_assigned,
            'served': served,
            'satisfaction': satisfaction_from_wait_min(wait_time_seconds / 60) if served else 0
        })

    customers_served = sum(1 for c in customer_logs if c['served'])
    customers_not_served = len(customer_logs) - customers_served

    if customers_served:
        total_wait_sec = sum(c['wait_time'] for c in customer_logs if c['served'])
        avg_wait_min = (total_wait_sec / customers_served) / 60.0
        avg_satisfaction = sum(c['satisfaction'] for c in customer_logs if c['served']) / customers_served
    else:
        avg_wait_min = 0.0
        avg_satisfaction = 0.0

    total_idle_min = sum(cashier_idle_times) / 60.0

    wait_min_list = [c['wait_time'] / 60.0 for c in customer_logs if c['served']]

    fig, ax = plt.subplots()
    if wait_min_list:
        ax.hist(wait_min_list, bins=10, edgecolor='black')
    ax.set_xlabel("Wait Time (minutes)")
    ax.set_ylabel("Number of Customers")
    ax.set_title("Customer Wait Time Distribution")
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png')
    plt.close(fig)
    chart_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    return {
        'cashiers': cashiers,
        'total_customers': total_customers,
        'customers_served': customers_served,
        'customers_not_served': customers_not_served,
        'avg_wait_min': avg_wait_min,
        'total_idle_min': total_idle_min,
        'avg_satisfaction': avg_satisfaction,
        'customer_logs': customer_logs,
        'chart_base64': chart_base64,
        # predictive analytics outputs:
        'peak_start': peak_start,
        'peak_end': peak_end,
        'peak_count': peak_count,
        'arrival_by_hour': arrival_by_hour,
        'arrival_chart_base64': arrival_chart_base64
    }

def simulate_week(cashiers, min_customers=150, max_customers=200):
    weekly_data = []
    peak_hours_week = []

    for day in range(7):
        total_customers = random.randint(min_customers, max_customers)
        day_data = simulate_day(cashiers, total_customers)
        weekly_data.append(day_data)

        # Add peak info for this day
        peak_hours_week.append({
            "hour_range": f"{day_data['peak_start']} - {day_data['peak_end']}",
            "count": day_data['peak_count']
        })

    total_served_week = sum(d['customers_served'] for d in weekly_data)
    total_not_served_week = sum(d['customers_not_served'] for d in weekly_data)

    if total_served_week:
        avg_wait_week = sum(d['avg_wait_min'] * d['customers_served'] for d in weekly_data) / total_served_week
        avg_satisfaction_week = sum(d['avg_satisfaction'] * d['customers_served'] for d in weekly_data) / total_served_week
    else:
        avg_wait_week = 0.0
        avg_satisfaction_week = 0.0

    days = list(range(1, 8))
    avg_waits = [d['avg_wait_min'] for d in weekly_data]
    avg_sats = [d['avg_satisfaction'] for d in weekly_data]

    # --- Chart: Average Wait Time per Day ---
    fig1, ax1 = plt.subplots()
    ax1.plot(days, avg_waits, marker='o')
    ax1.set_xlabel("Day")
    ax1.set_ylabel("Avg Wait (min)")
    ax1.set_title("Average Wait Time per Day")
    buf1 = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf1, format='png')
    plt.close(fig1)
    chart_avg_wait = base64.b64encode(buf1.getvalue()).decode('utf-8')

    # --- Chart: Customer Satisfaction per Day ---
    fig2, ax2 = plt.subplots()
    ax2.plot(days, avg_sats, marker='o', color='green')
    ax2.set_xlabel("Day")
    ax2.set_ylabel("Avg Satisfaction")
    ax2.set_title("Customer Satisfaction per Day")
    buf2 = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf2, format='png')
    plt.close(fig2)
    chart_satisfaction = base64.b64encode(buf2.getvalue()).decode('utf-8')

    return {
        'weekly_data': weekly_data,
        'total_served_week': total_served_week,
        'total_not_served_week': total_not_served_week,
        'avg_wait_week': avg_wait_week,
        'avg_satisfaction_week': avg_satisfaction_week,
        'chart_avg_wait': chart_avg_wait,
        'chart_satisfaction': chart_satisfaction,
        'peak_hours_week': peak_hours_week
    }



# --- Routes ---
@app.route("/", methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        cashiers = int(request.form.get('cashiers', 2))
        customers = int(request.form.get('total_customers', 150))
        return redirect(url_for('daily_report', cashiers=cashiers, customers=customers))

    return render_template("index.html", initial_cashiers=2, initial_customers=150, sim_hours=SIM_HOURS)

@app.route("/daily_report/<int:cashiers>/<int:customers>")
def daily_report(cashiers, customers):
    return render_template("report.html", data=simulate_day(cashiers, customers))

@app.route("/weekly_report", methods=['GET', 'POST'])
def weekly_report():
    if request.method == 'POST':
        cashiers = int(request.form.get('cashiers', 2))
        min_customers = int(request.form.get('min_customers', 150))
        max_customers = int(request.form.get('max_customers', 200))
    else:
        cashiers = 2
        min_customers = 150
        max_customers = 200

    week_data = simulate_week(cashiers, min_customers, max_customers)

    return render_template(
        "weekly_report.html",
        weekly_data=week_data['weekly_data'],
        total_served_week=week_data['total_served_week'],
        total_not_served_week=week_data['total_not_served_week'],
        avg_wait_week=week_data['avg_wait_week'],
        avg_satisfaction_week=week_data['avg_satisfaction_week'],
        chart_avg_wait=week_data['chart_avg_wait'],
        chart_satisfaction=week_data['chart_satisfaction'],
        peak_hours_week=week_data['peak_hours_week'], 
        cashiers=cashiers,
        min_customers=min_customers,
        max_customers=max_customers
    )


if __name__ == "__main__":
    app.run(debug=True)

