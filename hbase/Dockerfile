FROM eclipse-temurin:11-jdk-jammy
RUN apt-get update && apt-get install -y --no-install-recommends curl procps && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/hbase
RUN set -eu; f=hbase-2.5.16-hadoop3-bin.tar.gz; \
    for host in downloads.apache.org archive.apache.org/dist; do \
      url="https://$host/hbase/2.5.16/$f"; \
      if curl -fsSL --retry 2 "$url.sha512" -o checksum && curl -fsSL --retry 2 "$url" -o "$f"; then break; fi; \
    done; \
    hash=$(sed 's/.*://' checksum | tr -d '[:space:]' | grep -Eo '[a-fA-F0-9]{128}' | head -1); \
    echo "$hash  $f" | sha512sum -c -; \
    tar xzf "$f" --strip-components=1; rm "$f" checksum
COPY hbase-site.xml conf/hbase-site.xml
COPY SensorHistory.java .
RUN javac -cp "$(bin/hbase classpath)" SensorHistory.java
ENV HBASE_HEAPSIZE=768
CMD ["bin/hbase","master","start"]
