FROM python:3.12-slim

RUN useradd -m -s /bin/bash sandbox
RUN mkdir -p /sandbox && chown sandbox:sandbox /sandbox

WORKDIR /sandbox
USER sandbox

CMD ["python3"]
