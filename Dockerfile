FROM python:3.12-slim
WORKDIR /app
COPY logic.py server.py ./
COPY static ./static
ENV PORT=8080
ENV DATA_DIR=/data
RUN mkdir -p /data
EXPOSE 8080
CMD ["python3", "server.py"]
