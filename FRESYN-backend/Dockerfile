FROM python:3.14-slim
WORKDIR /app
COPY FRESYN-ml/pyproject.toml /opt/fresyn-ml/pyproject.toml
COPY FRESYN-ml/src /opt/fresyn-ml/src
COPY FRESYN-backend/pyproject.toml FRESYN-backend/constraints.txt ./
COPY FRESYN-backend/app ./app
RUN pip install --no-cache-dir -c constraints.txt /opt/fresyn-ml .
COPY FRESYN-backend/alembic.ini ./
COPY FRESYN-backend/alembic ./alembic
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
