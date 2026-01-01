import os
import logging

from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from azure.monitor.opentelemetry.exporter import AzureMonitorLogExporter


def configure_app_insights():
    conn = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    if not conn:
        return

    logger_provider = LoggerProvider()
    set_logger_provider(logger_provider)

    exporter = AzureMonitorLogExporter(
        connection_string=conn
    )

    logger_provider.add_log_record_processor(
        BatchLogRecordProcessor(exporter)
    )

    handler = LoggingHandler(level=logging.INFO)
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)
