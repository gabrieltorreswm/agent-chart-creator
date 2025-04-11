import logging
from collections import defaultdict
import matplotlib.pyplot as plt
import boto3
import json
from datetime import datetime
from dateutil.relativedelta import relativedelta  # pip install python-dateutil
from itertools import cycle

s3_client = boto3.client("s3")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_chart(model_response, transactionId, bucket_name):
    try:
        current_month = datetime.utcnow().strftime("%Y-%m")
        model_response = json.loads(model_response)
        logger.info(f"model_response: {model_response}")

        cost_app_per_month = model_response["costSummary"]["costByApplicationsByMonths"]
        filter_cost_app_per_month = [item for item in cost_app_per_month if item["month"] !=  current_month]
        variationPercentage = model_response["forecasting"]["variationPercentage"]
        logger.info(f"cost_app_per_month: {json.dumps(filter_cost_app_per_month)}")

        grouped = defaultdict(lambda: defaultdict(float))
        all_apps = set()
        all_months = set()

        # Organize data by month and application
        for entry in filter_cost_app_per_month:
            app = entry["application"]
            month = entry["month"]
            cost = float(entry["cost"].replace("USD", ""))

            grouped[month][app] += cost
            all_apps.add(app)
            all_months.add(month)

         # Add "10% projection" as a virtual application per month
        for month in all_months:
            total = sum(grouped[month][app] for app in grouped[month])
            grouped[month]["tax_10"] = total * 0.10
            all_apps.add("tax_10")

        # Forecasting: add one future month with +10% per app
        latest_month = max(all_months)
        dt_latest = datetime.strptime(latest_month, "%Y-%m")
        next_month = (dt_latest + relativedelta(months=1)).strftime("%Y-%m")

        for app in all_apps:
            last_value = grouped[latest_month].get(app, 0)
            projected_value = last_value * float(variationPercentage)  # 10% increase
            grouped[next_month][app] = projected_value
            

        # Add forecast month
        all_months.add(next_month)
        months = sorted(all_months)
        #months[-1] = f"{months[-1]} (Proyección)"
        apps = sorted(all_apps)

        # Prepare for plotting
        bottom = [0] * len(months)
        x = range(len(months))

        plt.figure(figsize=(12, 6))

        # Get the default color cycle
        #color_cycle = cycle(plt.rcParams['axes.prop_cycle'].by_key()['color'])

        # Softer, pastel-style color cycle
        color_cycle = cycle([
             "#4F81BD",  # soft blue
            "#C0504D",  # muted red
            "#9BBB59",  # olive green
            "#8064A2",  # lavender purple
            "#4BACC6",  # teal
            "#F79646",  # orange
            "#7F7F7F",  # soft gray
            "#2E75B6",  # slightly bolder blue
        ])

        for app in apps:
            values = [grouped[month].get(app, 0) for month in months]

            # Get the next default color for this app
            default_color = next(color_cycle)

            # Set colors: forecast month in orange, others in default
            bar_colors = [ "#A1C9F4" if month == next_month else default_color for month in months ]


            bars = plt.bar(x, values, bottom=bottom, label=app, color=bar_colors)
            # Add value labels centered in each segment
            for idx, bar in enumerate(bars):
                height = bar.get_height()
                if height > 6:
                    plt.text(
                        bar.get_x() + bar.get_width() / 2,
                        bottom[idx] + height / 2,
                        f"${height:.0f}",
                        ha="center",
                        va="center",
                        color="white",
                        fontsize=8,
                        fontweight="bold"
                    )

            bottom = [bottom[i] + values[i] for i in range(len(values))]

        # Chart details
        plt.xlabel("Mes")
        plt.ylabel("Costo Total ($)")
        plt.title("Costos Mensuales por Aplicación (incluye proyección el ultimo mes)")
        plt.xticks(x, months, rotation=45)
        plt.legend(title="Aplicaciones", bbox_to_anchor=(1.05, 1), loc="upper left")
        plt.grid(axis="y", linestyle="--", alpha=0.4)

        # Optional: annotate that the last month is forecasted
        plt.figtext(0.99, 0.01, f"Proyección para {next_month}", ha="right", fontsize=8, color="gray")

        # Save chart
        object_key = f"cost-chart-{transactionId}.png"
        plt.tight_layout()
        plt.savefig(object_key)
        plt.close()

        logger.info("Chart saved locally as chart.png upload_file")

        # Upload to S3
        s3_client.upload_file(object_key, bucket_name, object_key)
        logger.info(f"Chart uploaded to s3://{bucket_name}/{object_key}")

    except Exception as e:
        logger.info(f"Error generate chart and save s3: {e}")