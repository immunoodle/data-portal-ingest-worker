import json
from celery import Celery
from celery.utils.log import get_task_logger
from os.path import join, dirname
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from etl_tools.exceptions import *
from etl_tools.data_processing import process_template, generate_keys, write_data
from etl_tools.result_logging import log_result, parse_exceptiongroup, exception_to_json
from etl_tools.data_validation import null_check, data_check, check_keys, check_required_columns

dotenv_path = join(dirname(__file__), '.env')
path = '../'
load_dotenv(dotenv_path)

logger = get_task_logger(__name__)

app = Celery('tasks',
             broker=os.environ.get(
                 "TASK_BROKER", 'redis://redis:6379/0'),
             backend=os.environ.get(
                 "TASK_BACKEND", 'redis://redis:6379/0'))


@app.task()
def ingest_template(user_id, workspace_id, file_path, template_id):
    logger.info(f'Request received for {file_path} - beginning ingest ')
    engine = create_engine(os.environ.get("SQLALCHEMY_DATABASE_URL"))
    failure_catalog_id = 'Ingest_Project_staff_Validated_Failed_Template_ToIngestionUser'
    success_catalog_id = 'Ingest_Project_staff_Processed_User_Template_ToDatabase'
    try:
        print(f'Processing template at {file_path}')
        dta = process_template(
            file_path=file_path,
            workspace_id=workspace_id,
            engine=engine,
            template_id=template_id)
        print('Generating keys')
        dta = generate_keys(dta, workspace_id, user_id, engine)

        # validate data
        print('Validating data')
        check_required_columns(dta, engine)
        null_check(dta, engine)
        print('Checking data types')
        data_check(dta, engine)
        print('Checking keys')
        check_keys(dta, template_id, engine)
        print('Writing data')
        write_data(dta, engine, template_id)
        print('Logging result')
        log_result(engine, file_path, success_catalog_id,
                   f'Template at {file_path} successfully ingested')

    except FileNotFoundError as fnf:
        error_info = {
            'type': type(fnf).__name__,
            'error': f"Bad file path. Unable to read template at {file_path}"}

        log_result(engine, file_path, failure_catalog_id,
                   json.dumps(error_info))

    except KeyError as ke:
        print("incorrect column name in template_variable_name of metadata")
        error_info = {
            'type': type(ke).__name__,
            'error': f"The metadata for the template at {file_path} contained one or more template_column_name values that did not match the template. {ke.args[0]}. Please check the metadata and try again."}
        log_result(engine, file_path, failure_catalog_id,
                   json.dumps(error_info))

    except MetadataException as me:
        log_result(engine, file_path, failure_catalog_id,
                   exception_to_json(me))

    except ExceptionGroup as exg:
        print('ExceptionGroup errors were found and logged to track_events')

        results = parse_exceptiongroup(exg)
        log_result(engine, file_path, failure_catalog_id, results)

    except FailedWriteException as fw:
        log_result(engine, file_path, failure_catalog_id,
                   exception_to_json(me))

    except Exception as e:
        print(e)
        error_info = {
            'type': type(e).__name__,
            'error': f"An unexpected error occurred while processing the template at {file_path}. Please check the template and metadata and try again."}
        log_result(engine, file_path, failure_catalog_id,
                   json.dumps(error_info))

    logger.info(f'Ingest Complete ')
    return "Done"
