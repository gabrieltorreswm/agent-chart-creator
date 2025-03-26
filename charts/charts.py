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