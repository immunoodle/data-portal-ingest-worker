import pandas as pd
from sqlalchemy.engine.base import Engine
from typing import Dict
from .exceptions import *
from sqlalchemy import text


def process_template(file_path: str, workspace_id: int, engine: Engine, template_id: str) -> Dict:

    """
    Process a template file and return a dictionary of dataframes.

    Args:
        file_path (str): Path to the template file
        workspace_id (int): 4 digit ID of the workspace
        engine (Engine): SQLAlchemy engine
        template_id (str): ID of the template, typically the canonical name of the XLSX file
    Returns:
        Dict: Dictionary of dataframes, keys correspond to the table names in the template metadata
    """
    data = {}

    q = text("""
            select template_variable_name,
                    sql_variable_name,
                    sql_table
            from madi_meta.template_metadata
            where template_id = :tid
            and sql_variable_name != 'NULL'
            """).bindparams(tid=template_id)

    with engine.connect() as con:
        field_metadata = pd.read_sql(q, con)

    errors = []
    # if no rows returned for template ID, raise an exception
    if field_metadata.shape[0] == 0:
        errors.append(
            MissingMetadataException(details={'template_id': template_id,
                                              'description': f"No metadata in madi_meta.template_metadata for the template {template_id}",
                                              "step": "process_template"
                                              }))

    # raise an exception if any values of template_variable_name are null
    if any(field_metadata.template_variable_name.isna()):
        errors.append(
            MissingMetadataException(details={'template_id': template_id,
                                              'description': "Missing value in template_metadata.template_variable_name",
                                              "step": "process_template"
                                              }))

    # raise an exception if any values of sql_variable_name are null
    if any(field_metadata.sql_variable_name.isna()):
        errors.append(
            MissingMetadataException(details={'template_id': template_id,
                                              'description': "Missing value in template_metadata.sql_variable_name",
                                              "step": "process_template"
                                              }))
        
    # raise an exception if any values of sql_table are null
    if any(field_metadata.sql_table.isna()):
        errors.append(
            MissingMetadataException(details={'template_id': template_id,
                                              'description': "Missing value in template_metadata.sql_table",
                                              "step": "process_template"
                                              }))

    if errors:
        # return errors
        raise ExceptionGroup(
            "Metadata errors found in template processing", errors)

    # get unique table names from metadata
    tables = set([table for table in field_metadata.sql_table])

    # read in the template data
    template_data = pd.read_excel(file_path)

    for table in tables:
        # get column names as they appear in the template from the metadata
        orig_colnames = [
            colname for colname in field_metadata.loc[field_metadata.sql_table == table].template_variable_name]
        
        # get the column names as they will appear in the database from the metadata
        output_colnames = [
            colname for colname in field_metadata.loc[field_metadata.sql_table == table].sql_variable_name]
        
        try:
            # subset the template data to the columns in the metadata for the table
            table_data = template_data[orig_colnames].drop_duplicates()

        # if a column name in the metadata is not found in the template, raise an exception
        except KeyError as ke:
            raise MetadataException(details={'template_id': template_id,
                                             'sql_table': table,
                                             'description': f"Column not found in template: {ke.args[0]}",
                                             "step": "process_template"
                                             })
        
        # rename the columns to match the database
        table_data.columns = output_colnames

        # determine if workspace_id is needed
        table_meta_query = text("""
            select needs_workspace_id 
            from madi_meta.mv_table_key_workspace_nullable 
            where table_name = :tbl
            """).bindparams(tbl=table)

        with engine.connect() as con:
            table_meta = con.execute(table_meta_query).fetchall()

        # should only be one record returned
        if len(table_meta) != 1:
            raise MetadataException(details={'template_id': template_id,
                                             'sql_table': table,
                                             'description': f"Incorrect number of records ({len(table_meta)} found, 1 expected) in mv_table_key_workspace_nullable for {table}",
                                             "step": "process_template"
                                             })

        needs_wsid = table_meta[0][0]

        # if workspace_id is needed, add it to the dataframe
        if needs_wsid:
            table_data['workspace_id'] = workspace_id

        data[table] = table_data

    data = data

    return data


def generate_keys(data: Dict, workspace_id: int, user_id: int, engine: Engine) -> Dict:
    """
    Generate unique IDs for all tables in the data dictionary.

    Args:
        data (Dict): Dictionary of dataframes created by process_template()
        workspace_id (int): 4 digit ID of the workspace
        user_id (int): ID of the user
        engine (Engine): SQLAlchemy engine
    Returns:
        Dict: Dictionary of dataframes, keys correspond to the table names in the template metadata

    """

    for table in data.keys():

        table_metadata_query = text("""
            SELECT primary_keys
            FROM madi_meta.mv_table_key_workspace_nullable
            where table_name = :table
            """).bindparams(table=table)

        with engine.connect() as con:
            generated_keys = con.execute(table_metadata_query).fetchall()

        if len(generated_keys) != 1:
            raise MetadataException(details={'sql_table': table,
                                             'description': f"Incorrect number of records ({len(generated_keys)} found, 1 expected)in mv_table_key_workspace_nullable for {table}",
                                             "step": "generate_keys"
                                             })

        generated_keys = generated_keys[0][0].split(', ')

        for key in generated_keys:

            prefix_query = text("""
                select key_suffix
                from madi_meta.key_prefix
                where sql_table = :table
                and primary_key = :key
                """).bindparams(table=table,
                                key=key.strip()
                                )
            with engine.connect() as con:
                prefix = con.execute(prefix_query).fetchall()

            if len(prefix) != 1:
                raise MetadataException(details={'sql_table': table,
                                                 'description': f"Incorrect number of records ({len(prefix)} found, 1 expected)in key_prefix for {table}"
                                                 })
            prefix = prefix[0][0]
            prefix_for_export = prefix + hex(int(str(workspace_id) + str(user_id)))[2:]
            avail_chars = 15 - len(prefix_for_export)
            keys_for_export = [prefix_for_export + str(local_id).rjust(avail_chars, '0')
                               for local_id in pd.Series(data[table][key.strip()])]
            
            try:
                data[table][key.strip()] = keys_for_export
            except KeyError as ke:
                raise MetadataException(details={'sql_table': table,
                                                 'description': f"Required key specified in madi_meta.key_prefix not found in template: {ke.args[0]}",
                                                 "step": "generate_keys"
                                                 })

    return data


def write_data(data: Dict, engine: Engine, template_id: str):
    """
    Write data to the database in a single transaction.

    Args:
        data (Dict): Dictionary of dataframes created by process_template()
        engine (Engine): SQLAlchemy engine
        template_id (str): ID of the template
    """

    with engine.begin() as con:
        for table in data.keys():
            try:
                data[table].to_sql(name=table,
                                   con=con,
                                   schema='madi_dat',
                                   if_exists='append',
                                   index=False)
            except Exception as ex:
                con.rollback()
                # log failure
                raise FailedWriteException(details={
                    'table': table,
                    'description': f"Error processing {template_id}: An error of type {type(ex).__name__}  occured while writing {table} to the database.",
                    "step": "write_data"
                })
