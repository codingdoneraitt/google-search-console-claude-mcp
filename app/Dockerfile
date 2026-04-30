# Stage 1: pull the Lambda Web Adapter binary
FROM --platform=$TARGETPLATFORM public.ecr.aws/awsguru/aws-lambda-adapter:0.9.1 AS adapter

# Stage 2: final image
FROM --platform=$TARGETPLATFORM public.ecr.aws/docker/library/python:3.12-slim

WORKDIR /var/task

# Copy Lambda Web Adapter
COPY --from=adapter /lambda-adapter /opt/extensions/lambda-adapter
RUN chmod +x /opt/extensions/lambda-adapter

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    # Tell Lambda Web Adapter to use TCP readiness check (no /health route needed)
    AWS_LWA_READINESS_CHECK_PROTOCOL=tcp \
    AWS_LWA_PORT=8080

# Install Python deps first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

CMD ["python", "main.py"]
