ARG PYTHON_VERSION=unknown
FROM python:${PYTHON_VERSION}

ENV DEYE_LOG_NAME=deye-graph-server
ENV HTTP_SERVER_PORT=80

# Set username variable
ARG USER_NAME=deyegraphserver

# Set application directory variable
ARG APP_DIR=/app

# Set project directory variable
ARG PROJECT_DIR=deye_graph_server

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies
RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get install -y --no-install-recommends \
  tini && \
  apt-get autoremove -y && \
  apt-get clean -y && \
  rm -rf /var/lib/apt/lists/* && \
  ln -snf /usr/share/zoneinfo/$TIMEZONE /etc/localtime && \
  echo $TIMEZONE > /etc/timezone

# Install required Python packages
RUN pip install --no-cache-dir --break-system-packages aiohttp fastapi uvicorn \
  uvloop pandas matplotlib mashumaro

# Create user without password and prepare the application directory
RUN useradd -m -u 5395 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

# Copy scripts to container
COPY --chown=$USER_NAME:$USER_NAME common/ ./common/
COPY --chown=$USER_NAME:$USER_NAME $PROJECT_DIR/ ./$PROJECT_DIR/

# Set working directory
WORKDIR $APP_DIR/$PROJECT_DIR

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Expose proxy port
EXPOSE $HTTP_SERVER_PORT

# Use tini as an init process to properly reap zombie processes (PID 1 problem).
# This prevents processes from lingering in a <zombie> state when
# the Python parent doesn't or can't collect their exit status.
ENTRYPOINT ["/usr/bin/tini", "--"]

# Starting the server
CMD ["python3", "graph_server.py"]
