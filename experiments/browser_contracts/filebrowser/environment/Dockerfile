FROM python:3.11-slim@sha256:baf89808ec37adeaab83cec287adb4a2afa4a11c1d51e961c7ec737877e61af6
LABEL org.cs477.environment="filesystem-lab-v1"
COPY --chmod=0555 filebrowser /opt/lab/filebrowser
COPY --chmod=0444 initialize.py smoke.py tunnel.py /opt/lab/
USER 10001:10001
WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/work
ENTRYPOINT ["python", "/opt/lab/initialize.py"]
