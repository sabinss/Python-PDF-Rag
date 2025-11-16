FROM python:3.13.3-slim

WORKDIR /app

COPY requirements.txt requirements.txt
COPY . /app

RUN pip install -r requirements.txt

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]