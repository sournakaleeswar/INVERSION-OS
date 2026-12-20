import os
from aws_lambda_powertools import Logger, Metrics

SERVICE_NAME = os.getenv("POWERTOOLS_SERVICE_NAME", "inversion-os")
logger = Logger(service=SERVICE_NAME)
metrics = Metrics(namespace="InversionOS", service=SERVICE_NAME)
