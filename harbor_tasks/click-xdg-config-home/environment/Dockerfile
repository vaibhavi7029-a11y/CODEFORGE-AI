FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends git less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
RUN git clone https://github.com/pallets/click.git click \
    && git -C click checkout --detach 08b803cf32ceb2ae6a772c62d5da42757a897d44
WORKDIR /workspace/click
RUN pip install --no-cache-dir -e . pytest
