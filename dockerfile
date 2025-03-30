# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set the working directory
WORKDIR /app

# Copy application files
COPY app.py /app/
COPY charts /app/charts

# Install dependencies
RUN pip install --no-cache-dir numpy matplotlib flask  boto3

EXPOSE 8080

# Command to run the application
CMD ["python", "app.py"]