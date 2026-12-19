FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 DBT_SEND_ANONYMOUS_USAGE_STATS=false OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY requirements*.txt *.lock ./
RUN pip install --no-cache-dir -r requirements.txt -c runtime.lock && python -m venv /opt/dbt && /opt/dbt/bin/pip install --no-cache-dir -r requirements-dbt.txt -c warehouse.lock
ENV PATH="${PATH}:/opt/dbt/bin"
RUN useradd -m app && mkdir data out && chown -R app:app /app
COPY --chown=app:app . .
USER app
CMD ["sh","run.sh"]
