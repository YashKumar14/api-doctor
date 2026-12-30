FROM postgres:17-bookworm
RUN useradd -u 10001 doctor_app && useradd -u 10002 doctor_owner && useradd -u 10003 doctor_boot
COPY init.sql /docker-entrypoint-initdb.d/
COPY start.sh /start.sh
RUN sed -i 's/\r$//' /start.sh
USER postgres
ENTRYPOINT ["bash","/start.sh"]
