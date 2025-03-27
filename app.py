from flask import Flask, request,jsonify
import matplotlib.pyplot as plt
import numpy as np
import json
import logging
import boto3
from collections import defaultdict

eventbridge = boto3.client("events")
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
        send_eventbridge_message(transactionId)

        return jsonify({"message": "Start building a chart", "data":data}), 200
   except Exception as ex:
       logger.info(f" Error {ex}")
       return jsonify({"message": f"{ex}"}), 404


def generate_chart(model_response, transactionId):
    try:
        model_response = json.loads(model_response)
        logger.info(f" model_response {model_response}")

        cost_app_per_month = model_response["costSummary"]["costByAppsPerMonths"]
        logger.info(f" cost_app_per_month: {json.dumps(cost_app_per_month)}")

        grouped = defaultdict(lambda: defaultdict(float))
        all_apps = set()
        all_months = set()

        # Organize data by month and application
        for entry in cost_app_per_month:
            app = entry["application"]
            month = entry["month"]
            cost = float(entry["cost"].replace("$", ""))

            grouped[month][app] += cost
            all_apps.add(app)
            all_months.add(month)

        months = sorted(all_months)
        apps = sorted(all_apps)

        # Prepare data for stacking
        bottom = [0] * len(months)
        x = range(len(months))

        plt.figure(figsize=(12, 6))

        for app in apps:
            values = [grouped[month].get(app, 0) for month in months]
            bars = plt.bar(x, values, bottom=bottom, label=app)

            # Add value labels centered in each segment
            for idx, bar in enumerate(bars):
                height = bar.get_height()
                if height > 6:  # only label noticeable chunks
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
        plt.xlabel("Month")
        plt.ylabel("Total Cost ($)")
        plt.title("Total Monthly Cost Split by Application")
        plt.xticks(x, months)
        plt.legend(title="Applications", bbox_to_anchor=(1.05, 1), loc="upper left")
        plt.grid(axis="y", linestyle="--", alpha=0.4)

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
    
def send_eventbridge_message(transaction_id):
    try:
        response = eventbridge.put_events(
            Entries=[
                {
                    "Source": "agent.document.analysis",  # should match the rule's `source`
                    "DetailType": "summary_notify",        # should match the rule's `detail_type`
                    "Detail": json.dumps({
                        "transactionId": transaction_id
                    }),
                    "EventBusName": "default"  # unless you're using a custom EventBus
                }
            ]
        )

        logger.info(f"✅ EventBridge message sent: {response}")
        return response
    except Exception as ex:
        logger.error(f"❌ Failed to send EventBridge message: {ex}")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)