FROM gcc:13-bookworm

RUN useradd -m -s /bin/bash sandbox
RUN mkdir -p /sandbox && chown sandbox:sandbox /sandbox

WORKDIR /sandbox
USER sandbox

CMD ["gcc", "--version"]
