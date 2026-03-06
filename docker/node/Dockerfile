FROM node:20-slim

RUN useradd -m -s /bin/bash sandbox || true
RUN mkdir -p /sandbox && chown node:node /sandbox

WORKDIR /sandbox
USER node

CMD ["node"]
