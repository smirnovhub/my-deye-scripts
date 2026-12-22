ARG PYTHON_VERSION=unknown
FROM python:${PYTHON_VERSION}

ENV DEYE_LOG_NAME=telebot

# Repository settings
ARG DEYE_REPOSITORY_URL
ARG DEYE_REPOSITORY_BRANCH
ARG DEYE_REPO_CLONE_DIR

# Set username variable
ARG USER_NAME=telebot

# Set application directory variable
ARG APP_DIR=/app

# Set project directory variable
ARG PROJECT_DIR=deye_telebot

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies
RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get install -y --no-install-recommends \
  tini \
  git && \
  apt-get autoremove -y && \
  apt-get clean -y && \
  rm -rf /var/lib/apt/lists/* && \
  ln -snf /usr/share/zoneinfo/$TIMEZONE /etc/localtime && \
  echo $TIMEZONE > /etc/timezone

# Install required Python packages
COPY $PROJECT_DIR/requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt

# Create user without password, with home directory
RUN useradd -m -u 1111 -s /usr/sbin/nologin $USER_NAME && \
  mkdir -p $APP_DIR && \
  chown $USER_NAME:$USER_NAME $APP_DIR && \
  chmod 700 $APP_DIR

# Switch to non-root user
USER $USER_NAME

# Set working directory
WORKDIR $APP_DIR

# Clone the project and initialize submodules
RUN git clone -b $DEYE_REPOSITORY_BRANCH $DEYE_REPOSITORY_URL $DEYE_REPO_CLONE_DIR && \
  cd $DEYE_REPO_CLONE_DIR && \
  git submodule update --init --recursive

# Set working directory
WORKDIR $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Use tini as an init process to properly reap zombie processes (PID 1 problem).
# This prevents processes from lingering in a <zombie> state when
# the Python parent doesn't or can't collect their exit status.
ENTRYPOINT ["/usr/bin/tini", "--"]

# Starting the bot
CMD ["python3", "deyetelebot.py"]
