from flask import Flask, request,jsonify
import matplotlib.pyplot as plt
import numpy as np
import json
import logging
import boto3

s3_client = boto3.client("s3")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = Flask(__name__)

@app.route("/")
def home():
    logger.info("Hello From Chart Agent")
    return jsonify({"message": "Hello From Chart Agent 3!"})


@app.route("/agent-chart-creator", methods=['POST'])
def subcription():
    data = json.loads(request.data)
    
    logger.info(f"data {data}")

    generate_chart()

    return jsonify({"message": "Start building a chart", "data":data}), 200


def generate_chart():
    try:
        x = np.linspace(0, 10, 100)
        y = np.sin(x)

        plt.plot(x, y)
        plt.title("Sample Matplotlib Chart")
        plt.xlabel("X-axis")
        plt.ylabel("Y-axis")

        # Save to a local file
        local_filename = "chart.png"
        plt.savefig(local_filename)
        plt.close()

        logger.info("Chart saved locally as chart.png upload_file")

        # Upload to S3
        bucket_name = "agent-document-analysis-result-analysis"
        object_key = "chart.png"

        s3_client.upload_file(local_filename, bucket_name, object_key)
        logger.info(f"Chart uploaded to s3://{bucket_name}/{object_key}")
    except Exception as e:
        logger.info(f"Error uploading to S3: {e}")

    

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)