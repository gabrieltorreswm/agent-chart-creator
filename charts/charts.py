import logging
from collections import defaultdict
import matplotlib.pyplot as plt
import boto3

s3_client = boto3.client("s3")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_chart(model_response, transactionId):
    try:
        model_response = json.loads(model_response)
        logger.info(f" model_response {model_response}")

        cost_app_per_month = model_response["costSummary"]["costByAppsPerMonths"]
        logger.info(f" model_response: {cost_app_per_month}")

        grouped = defaultdict(dict)
        apps = set()
        months = set()

        # Organize data by month and application
        for entry in cost_app_per_month:
            app = entry["application"]
            month = entry["month"]
            cost = float(entry["cost"].replace("$", ""))

            grouped[month][app] = cost
            apps.add(app)
            months.add(month)

        apps = sorted(apps)
        months = sorted(months)

        # Create dataset for each app per month
        app_costs = {app: [grouped[month].get(app, 0) for month in months] for app in apps}

        x = range(len(months))
        bar_width = 0.8 / len(apps)  # keep total bar group width < 1

        plt.figure(figsize=(12, 6))

        for idx, app in enumerate(apps):
            offset = [i + idx * bar_width for i in x]
            plt.bar(offset, app_costs[app], bar_width, label=app)

        plt.xlabel("Month")
        plt.ylabel("Cost ($)")
        plt.title("Monthly Cost per Application")
        plt.xticks([i + bar_width for i in x], months)
        plt.legend()
        plt.grid(axis='y')

        object_key = f"cost-chart-{transactionId}.png"
        plt.tight_layout()
        plt.savefig(object_key)
        plt.close()

        logger.info("Chart saved locally as chart.png upload_file")

        # Upload to S3
        bucket_name = "agent-document-analysis-result-analysis"

        s3_client.upload_file(object_key, bucket_name, object_key)
        logger.info(f"Chart uploaded to s3://{bucket_name}/{object_key}")
    except Exception as e:
        logger.info(f"Error uploading to S3: {e}")

def generate_chart2(model_response, transactionId):
    try:
        model_response = json.loads(model_response)
        logger.info(f" model_response {model_response}")

        cost_app_per_month = model_response["costSummary"]["costByAppsPerMonths"]
        logger.info(f" cost_app_per_month: {json.dumps(cost_app_per_month)}")

        grouped = defaultdict(dict)
        apps = set()
        months = set()

        # Organize data by month and application
        for entry in cost_app_per_month:
            app = entry["application"]
            month = entry["month"]
            cost = float(entry["cost"].replace("$", ""))

            grouped[month][app] = cost
            apps.add(app)
            months.add(month)

        apps = sorted(apps)
        months = sorted(months)

        app_costs = {app: [grouped[month].get(app, 0) for month in months] for app in apps}

        x = range(len(months))
        bar_width = 0.8 / len(apps)

        plt.figure(figsize=(14, 6))

        for idx, app in enumerate(apps):
            offset = [i + idx * bar_width for i in x]
            bars = plt.bar(offset, app_costs[app], bar_width, label=app)

            for bar, cost_value in zip(bars, app_costs[app]):
                height = bar.get_height()
                label = f"${cost_value:.2f}"

                if height > 20:
                    # Label inside the bar (white text)
                    plt.text(
                        bar.get_x() + bar.get_width() / 2,
                        height - 10,
                        label,
                        ha="center",
                        va="bottom",
                        color="white",
                        fontsize=8,
                        fontweight='bold'
                    )
                else:
                    # Label above the bar (black text)
                    plt.text(
                        bar.get_x() + bar.get_width() / 2,
                        height + 2,
                        label,
                        ha="center",
                        va="bottom",
                        color="black",
                        fontsize=8
                    )

        plt.xlabel("Month")
        plt.ylabel("Cost ($)")
        plt.title("Costo Mensual Por Aplicacion")
        plt.xticks([i + bar_width for i in x], months)
        plt.legend(title="Application", loc="upper right")
        plt.grid(axis='y', linestyle='--', alpha=0.5)

        object_key = f"cost-chart-{transactionId}.png"
        plt.tight_layout()
        plt.savefig(object_key)
        plt.close()

        logger.info("Chart saved locally as chart.png upload_file")

        # Upload to S3
        bucket_name = "agent-document-analysis-result-analysis"

        s3_client.upload_file(object_key, bucket_name, object_key)
        logger.info(f"Chart uploaded to s3://{bucket_name}/{object_key}")
    except Exception as e:
        logger.info(f"Error generate chart and save s3: {e}")