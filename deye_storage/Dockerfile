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

# Set project directory variable
ARG PROJECT_DIR=deye_storage

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies
RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get autoremove -y && \
  apt-get clean -y && \
  rm -rf /var/lib/apt/lists/* && \
  ln -snf /usr/share/zoneinfo/$TIMEZONE /etc/localtime && \
  echo $TIMEZONE > /etc/timezone

# Install required Python packages
RUN pip install --no-cache-dir --break-system-packages aiohttp fastapi uvicorn uvloop

# Create user without password and prepare the application directory
RUN useradd -m -u 7777 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

# Copy scripts to container
COPY --chown=$USER_NAME:$USER_NAME common/utils/ ./common/utils
COPY --chown=$USER_NAME:$USER_NAME $PROJECT_DIR/ ./$PROJECT_DIR/

# Set working directory
WORKDIR $APP_DIR/$PROJECT_DIR

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Expose server port
EXPOSE $HTTP_SERVER_PORT

# Starting the server
CMD ["python3", "deye_storage_server.py"]
