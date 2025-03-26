from flask import Flask, request,jsonify
import matplotlib.pyplot as plt
import numpy as np
import json
import logging
import boto3
from collections import defaultdict

s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = Flask(__name__)

    
@app.route("/")
def home():
    logger.info("Hello From Chart Agent")
    return jsonify({"message": "Hello From Chart Agent 3!"})


@app.route("/agent-chart-creator", methods=['POST'])
def subcription():
   try:
        data = json.loads(request.data)
        message = json.loads(data['Message'])
        transactionId = message['transactionId']

        logger.info(f" message : {message}")
        response_table_transaction = get_transaction_by_id(transactionId)
        logger.info(f" response_dynamodb {response_table_transaction}")
        generate_chart(response_table_transaction['response_model'],transactionId)

        return jsonify({"message": "Start building a chart", "data":data}), 200
   except Exception as ex:
       logger.info(f" Error {ex}")
       return jsonify({"message": f"{ex}"}), 404


def generate_chart(model_response, transactionId):
    try:
        model_response = json.loads(model_response)
        logger.info(f" model_response {json.loads(model_response)}")

        cost_app_per_month = model_response["costSummary"]["costByAppsPerMonths"]
        logger.info(f" cost_app_per_month: {json.loads(cost_app_per_month)}")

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

def get_transaction_by_id(transaction_id):
    try:
        logger.info(f" request transaction_id: {transaction_id}")
        table_transaction = dynamodb.Table("agent-document-analysis-transaction")
        response = table_transaction.get_item(
            Key={
                "transactionId": transaction_id
            }
        )
        logger.info(f" resonse query: {response}")
        item = response.get("Item")
        if item:
            logger.info(f"✅ Found transaction: {item}")
            return item
        else:
            logger.info("⚠️ No item found with that transactionId.")
            return None

    except Exception as ex:
        logger.info(f"Error getting item: {ex}")
        return None
    
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)