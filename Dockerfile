FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY core/engine.py core/engine.py
COPY .streamlit/config.toml .streamlit/config.toml
COPY samples/students.csv samples/students.csv
COPY app.py VERSION ./
USER 10001:10001
EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=4s --start-period=20s --retries=5 CMD ["python","-c","import http.client as h; c=h.HTTPConnection('127.0.0.1',8501,timeout=3); c.request('GET','/_stcore/health'); exit(c.getresponse().status!=200)"]
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501","--server.headless=true"]
