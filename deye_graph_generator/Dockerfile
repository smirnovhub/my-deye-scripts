ARG PYTHON_VERSION=unknown
FROM python:${PYTHON_VERSION}

ENV DEYE_LOG_NAME=deye-graph-generator

# Set username variable
ARG USER_NAME=graphgenerator

# Set application directory variable
ARG APP_DIR=/app

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies: Python, pip, and other tools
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
RUN pip install --no-cache-dir --break-system-packages aiohttp aiofiles mashumaro

# Create user without password, with home directory
RUN useradd -m -u 1852 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

# Copy scripts to container
COPY --chown=$USER_NAME:$USER_NAME common/ ./common/
COPY --chown=$USER_NAME:$USER_NAME deye_graph_generator/ ./deye_graph_generator/

# Set working directory
WORKDIR $APP_DIR/deye_graph_generator

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Use tini as an init process to properly reap zombie processes (PID 1 problem).
# This prevents processes from lingering in a <zombie> state when
# the Python parent doesn't or can't collect their exit status.
ENTRYPOINT ["/usr/bin/tini", "--"]

# Starting the server
CMD ["python3", "deye_graph_generator_server.py"]
