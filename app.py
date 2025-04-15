from flask import Flask, request,jsonify
import matplotlib.pyplot as plt
import numpy as np
import json
import logging
import boto3
from charts.charts_daily import generate_chart as generate_chart_daily
from charts.charts_month import generate_chart as generate_chart_month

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
        
        # Get the data from the request
        data = json.loads(request.data)
        message = json.loads(data['Message'])
        transactionId = message['transactionId']
        report_type = message['report_type']
        bucket_name = message['bucket_name']

        # Get the data from the dynamodb
        logger.info(f" message : {message}")
        response_table_transaction = get_transaction_by_id(transactionId)
        logger.info(f" response_dynamodb {response_table_transaction}")

        # Generate the chart
        if report_type == "daily":
            generate_chart_daily(response_table_transaction['response_model'],transactionId,bucket_name)
        else:
            generate_chart_month(response_table_transaction['response_model'],transactionId,bucket_name)

        # Send the eventbridge message
        send_eventbridge_message(transactionId, bucket_name, report_type)

        return jsonify({"message": "Start building a chart", "data":data}), 200
   except Exception as ex:
       logger.info(f" Error {ex}")
       return jsonify({"message": f"{ex}"}), 404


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
    
def send_eventbridge_message(transaction_id, bucket_name, report_type):
    try:
        response = eventbridge.put_events(
            Entries=[
                {
                    "Source": "agent.document.analysis",  # should match the rule's `source`
                    "DetailType": "summary_notify",        # should match the rule's `detail_type`
                    "Detail": json.dumps({
                        "transactionId": transaction_id,
                        "bucket_name": bucket_name,
                        "report_type": report_type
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