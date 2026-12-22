ARG PHP_VERSION=unknown
ARG PYTHON_VERSION=unknown

FROM php:${PHP_VERSION} AS base_web

# Repository settings
ARG DEYE_REPOSITORY_URL
ARG DEYE_REPOSITORY_BRANCH
ARG DEYE_REPO_CLONE_DIR

ARG DEYE_GRAPHS_DIR

# Set application directory variable and preserve it across build stages
ARG APP_DIR=/app

# Set project directory variable
ARG PROJECT_DIR=deye_web

ENV GRAPHS_PATH="${APP_DIR}/${DEYE_REPO_CLONE_DIR}/$PROJECT_DIR/data/${DEYE_GRAPHS_DIR}"

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies
RUN apt-get update && \
  apt-get upgrade -y && \
  apt-get install -y --no-install-recommends \
  git \
  openssl \
  python3 \
  python3-pip && \
  apt-get autoremove -y && \
  apt-get clean -y && \
  rm -rf /var/lib/apt/lists/* && \
  ln -snf /usr/share/zoneinfo/$TIMEZONE /etc/localtime && \
  echo $TIMEZONE > /etc/timezone && \
  PHP_EXT_DIR=$(php -i | grep "Scan this dir for additional .ini files" | awk '{print $NF}') && \
  echo "date.timezone = ${TIMEZONE}" > "$PHP_EXT_DIR/timezone.ini" && \
  echo "alias ls='ls --color=auto'" >> /root/.bashrc

# Install required Python packages
RUN pip install --no-cache-dir --break-system-packages aiohttp

# Set working directory
WORKDIR $APP_DIR

# Clone the project and initialize submodules
RUN git clone -b $DEYE_REPOSITORY_BRANCH $DEYE_REPOSITORY_URL $DEYE_REPO_CLONE_DIR && \
  git -C $DEYE_REPO_CLONE_DIR submodule update --init --recursive

# Copy some useful scripts
COPY --chmod=755 common/utils/hourly_log_rotator.py /usr/local/bin/

# Find and copy only files from the icons directory to the parent directory
RUN find $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR/images/icons/ -maxdepth 1 -type f -exec cp {} $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR/ \;

# Create symlink
RUN rm -rf /var/www/html && \
  ln -sfn $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR /var/www/html

# Enable Apache rewrite module (common for PHP apps)
RUN a2enmod rewrite && \
  a2enmod ssl && \
  a2enmod headers && \
  a2enmod proxy && \
  a2enmod proxy_http

# Generate a self-signed certificate
# -nodes means "no DES" (don't encrypt the private key with a password)
RUN openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout /etc/ssl/private/apache-selfsigned.key \
  -out /etc/ssl/certs/apache-selfsigned.crt \
  -subj "/C=UA/L=Kyiv/O=Development/CN=localhost" \
  -addext "basicConstraints=CA:FALSE"

# Copy proxy configuration
COPY $PROJECT_DIR/apache/apache-proxy-settings.conf /etc/apache2/conf-available/apache-proxy-settings.conf

# Copy custom logs configuration
# It also includes our ssl configuration
COPY $PROJECT_DIR/apache/apache-custom-log.conf /etc/apache2/sites-available/apache-custom-log.conf
COPY $PROJECT_DIR/apache/apache-custom-log-ssl.conf /etc/apache2/sites-available/apache-custom-log-ssl.conf

# Enable our custom logging and ssl certificates
RUN a2dissite 000-default && \
  a2dissite default-ssl && \
  a2ensite apache-custom-log && \
  a2ensite apache-custom-log-ssl

# Copy and prepare the entrypoint script
COPY --chmod=755 $PROJECT_DIR/entrypoint.sh /usr/local/bin/

# Set proper permissions for Apache
RUN chown -R www-data:www-data $APP_DIR/$DEYE_REPO_CLONE_DIR

# Apache runs on ports 80 and 443
EXPOSE 80 443

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Set working directory
WORKDIR $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR

# Use the script as entrypoint
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

# Redeclare the default command for php-apache images
CMD ["apache2-foreground"]

################
### deye_web ###
################

FROM base_web AS deye_web
ENV DEYE_LOG_NAME=deye-web

################
### demo_web ###
################

FROM base_web AS demo_web

ENV DEYE_LOG_NAME=demo-web

########################
### deye_back_server ###
########################

FROM python:${PYTHON_VERSION} AS deye_back_server

ENV DEYE_LOG_NAME=back-server

# Repository settings
ARG DEYE_REPOSITORY_URL
ARG DEYE_REPOSITORY_BRANCH
ARG DEYE_REPO_CLONE_DIR

ENV HTTP_SERVER_PORT=80

# Set username variable
ARG USER_NAME=backserver

# Set application directory variable
ARG APP_DIR=/app

# Set project directory variable
ARG PROJECT_DIR=deye_web

# Set the correct time zone according to your actual location.
# Otherwise, the local time will be incorrect!
ENV TIMEZONE=Europe/Kyiv

# Install system dependencies: Python, pip, and other tools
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
RUN pip install --no-cache-dir --break-system-packages fastapi uvicorn uvloop aiohttp

# Create user without password, with home directory
RUN useradd -m -u 7634 -s /usr/sbin/nologin $USER_NAME && \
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

# Expose proxy port
EXPOSE $HTTP_SERVER_PORT

# Use unbuffered output to see logs in docker logs
ENV PYTHONUNBUFFERED=1

# Set working directory
WORKDIR $APP_DIR/$DEYE_REPO_CLONE_DIR/$PROJECT_DIR

# Use tini as an init process to properly reap zombie processes (PID 1 problem).
# This prevents processes from lingering in a <zombie> state when
# the Python parent doesn't or can't collect their exit status.
ENTRYPOINT ["/usr/bin/tini", "--"]

# Starting the server
CMD ["python3", "back_server.py"]
