# Azure opentelemetry integration

import os
import logging
from azure.monitor.opentelemetry import configure_azure_monitor

# create a dedicated logger
logger = logging.getLogger("brand-compliance-telemetry")

def setup_telemetry():
    '''
    Initializing the Azure Monitor OpenTelemetry 

    Tracks : HTTP requests,database queries,errors,performance metrics  

    sends this data to azure monitor

    it auto captures every api requests 

    No mannually log each endpoint

    '''

    # reterive the connection string 
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    # check if configured
    if not connection_string:
        logger.warning("No instrumentation key found.Telemetry is DISABLED ")
        return
    # configure the azure monitor
    try:
        configure_azure_monitor(
            connection_string = connection_string,
            logger_name = "brand-guardian tracer"

        )

        logger.info("Azure Monitor Tracking Enabled and Connected")
    
    except Exception as e:
        logger.error(f"Failed to Initialize Azure Monitor:{e}")
        


    