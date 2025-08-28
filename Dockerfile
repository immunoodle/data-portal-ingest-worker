FROM python:3.11.3-slim
LABEL org.opencontainers.image.source=https://github.com/immunoodle/data-portal-ingest-worker
RUN apt update -qq && apt upgrade -y
WORKDIR /worker
COPY requirements.txt requirements.txt
RUN /usr/local/bin/python -m pip install --upgrade pip
RUN apt-get update \
    && apt-get -y install libpq-dev gcc
RUN pip install -r requirements.txt
COPY . .
ENTRYPOINT celery -A tasks worker --loglevel=info --concurrency=1
