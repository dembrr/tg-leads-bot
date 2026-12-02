FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

RUN useradd --create-home bot && install -d -o bot -g bot /app/data
COPY pyproject.toml LICENSE ./
COPY src/ src/
RUN pip install --no-cache-dir .

USER bot
CMD ["python", "-m", "leads_bot"]
