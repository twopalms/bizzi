FROM python:3.13-alpine

WORKDIR /app

ENV PYTHONUNBUFFERED=1

RUN apk upgrade && apk add libmagic

COPY . .

RUN pip install poetry==2.1.3
RUN poetry install --only main

EXPOSE 8000

ENTRYPOINT ["poetry", "run", "uvicorn", "bizzi.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--lifespan", "off"]
