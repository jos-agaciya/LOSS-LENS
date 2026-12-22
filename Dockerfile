FROM python:3.11-slim
WORKDIR /app
RUN addgroup --system losslens && adduser --system --ingroup losslens losslens
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p data/database data/runs data/evidence && chown -R losslens:losslens /app
USER losslens
EXPOSE 8000
ENV HOST=0.0.0.0
CMD ["python", "-m", "scripts.serve"]
