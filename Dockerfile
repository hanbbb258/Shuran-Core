FROM python:3.12-slim
WORKDIR /app
RUN mkdir /data && chown 10001:10001 /data
COPY shuran_core/ /app/shuran_core/
ENV PYTHONDONTWRITEBYTECODE=1 SHURAN_CONTAINER=1 SHURAN_DATA=/data
USER 10001:10001
CMD ["python", "-m", "shuran_core.server"]
