FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata ca-certificates && apt-get clean
RUN useradd --uid 10001 --no-create-home kello && mkdir /data && chown kello /data
COPY kello kello
COPY static static
COPY stations.json .
USER kello
VOLUME ["/data"]
EXPOSE 8080
HEALTHCHECK CMD python -c "import os,http.client as h; c=h.HTTPConnection('127.0.0.1',int(os.getenv('PORT',8080)),timeout=3); c.request('GET','/health'); exit(c.getresponse().status!=200)"
CMD ["python", "-B", "-m", "kello.server"]
