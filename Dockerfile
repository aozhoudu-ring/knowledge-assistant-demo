FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install -U pip setuptools wheel

# 先拷依赖清单，利用层缓存
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 再拷代码
COPY app /app/app
COPY static /app/static
COPY scripts /app/scripts
COPY db /app/db
COPY data /app/data
COPY pytest.ini /app/pytest.ini
COPY README.md /app/README.md

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
