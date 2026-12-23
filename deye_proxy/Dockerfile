ARG PYTHON_VERSION=unknown
FROM python:${PYTHON_VERSION} AS base_deye_proxy

ENV DEYE_LOG_NAME=deye-proxy
ENV LOG_LEVEL=INFO
ENV LOGGER_HOST=192.168.1.101
ENV LOGGER_PORT=8899
ENV PROXY_PORT=8899
ENV MAX_CONCURRENT_CONNECTIONS=10
ENV CONNECT_TIMEOUT=5
ENV DATA_TIMEOUT=10

# Set username variable
ARG USER_NAME=deyeproxy

# Set application directory variable
ARG APP_DIR=/app

# Set project directory variable
ARG PROJECT_DIR=deye_proxy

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

# Create user without password, with home directory
RUN useradd -m -u 1673 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

# Copy scripts to container
COPY --chown=$USER_NAME:$USER_NAME common/ ./common/
COPY --chown=$USER_NAME:$USER_NAME deye/ ./deye/
COPY --chown=$USER_NAME:$USER_NAME modules/ ./modules/
COPY --chown=$USER_NAME:$USER_NAME $PROJECT_DIR/ ./$PROJECT_DIR/

# Set working directory
WORKDIR $APP_DIR/$PROJECT_DIR

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Expose proxy port
EXPOSE $PROXY_PORT

############################
### read_only_deye_proxy ###
############################

FROM base_deye_proxy AS read_only_deye_proxy

# Starting the server
CMD ["python3", "read_only_proxy_server.py"]

#############################
### read_write_deye_proxy ###
#############################

FROM base_deye_proxy AS read_write_deye_proxy

# Starting the server
CMD ["python3", "read_write_proxy_server.py"]
