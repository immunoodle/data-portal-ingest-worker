import pandas as pd
from sqlalchemy.engine.base import Engine
from .exceptions import *
from sqlalchemy import Sequence
import json

def log_result(engine: Engine,
               filename: str,
               event_catalog_id: str,
               comment: str,
               user: str = 'aemerson',
               ):
    """Log result of template load to database

    Args:
        engine (Engine): A sqlalchemy engine
        filename (str): Name of template file
        event_catalog_id (str): Status message
        comment (str): Text describing the result of the template load
        user (str, optional): Username. Defaults to 'aemerson'.
    """
    with engine.connect() as con:
        seq = con.execute(
            Sequence('event_id_seq', schema='madi_track')
        )

        output = {'event_id': [seq],
                    'event_catalog_id': [event_catalog_id],
                    'template_filename': [filename],
                    'comment': [comment],
                    'created_by': [user],
                    'updated_by': [user],
                    }
        df = pd.DataFrame().from_dict(output)
        df.to_sql('track_events', engine, schema='madi_track', if_exists='append', index=False)

def parse_exceptiongroup(errors: ExceptionGroup) -> str:
    """Parse exception group into json

    Args:
        errors (ExceptionGroup): A collection of exceptions

    Returns:
        str: A json string
    """
    error_list = []

    for error in errors.exceptions:
        # print(error.details)
        error_info = {
            'type': type(error).__name__,
            'error': str(error.details),
        }
        error_list.append(error_info)

    json_data = json.dumps(error_list)
    # print(json_data)
    return json_data

def exception_to_json(error: Exception) -> str:
    """Parse exception into json

    Args:
        error (Exception): An exception

    Returns:
        str: A json string
    """
    error_info = {
        'type': type(error).__name__,
        'error': json.dumps(error.details),
    }
    json_data = json.dumps(error_info)
    return json_data