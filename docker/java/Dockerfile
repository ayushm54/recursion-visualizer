FROM eclipse-temurin:21-jdk-jammy

RUN useradd -m -s /bin/bash sandbox
RUN mkdir -p /sandbox && chown sandbox:sandbox /sandbox

WORKDIR /sandbox
USER sandbox

CMD ["java", "--version"]
