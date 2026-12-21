ARG PYTHON_VERSION=unknown
FROM python:${PYTHON_VERSION}

ENV DEYE_LOG_NAME=deye-storage
ENV HTTP_SERVER_PORT=80
ENV MAX_KEYS_COUNT=32
ENV MAX_JSON_SIZE=32768
ENV MAX_JSON_STORAGE_SIZE=262144

# Set username variable
ARG USER_NAME=deyestorage

# Set application directory variable
ARG APP_DIR=/app

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies: Python, pip, and other tools
RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get autoremove -y && \
  apt-get clean -y && \
  rm -rf /var/lib/apt/lists/* && \
  ln -snf /usr/share/zoneinfo/$TIMEZONE /etc/localtime && \
  echo $TIMEZONE > /etc/timezone

# Install required Python packages
RUN pip install --no-cache-dir --break-system-packages aiohttp fastapi uvicorn uvloop

# Create user without password, with home directory
RUN useradd -m -u 7777 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

COPY --chown=$USER_NAME:$USER_NAME common/utils/ ./common/utils
COPY --chown=$USER_NAME:$USER_NAME deye_storage/ ./deye_storage/

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Expose server port
EXPOSE $HTTP_SERVER_PORT

# Set working directory
WORKDIR $APP_DIR/deye_storage

CMD ["python3", "deye_storage_server.py"]
