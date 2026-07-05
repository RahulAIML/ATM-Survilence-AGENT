# AwareX backend
FROM python:3.11-slim

# System deps for OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
# Install CPU-only torch first: the default PyPI wheel bundles CUDA libraries
# (multi-GB, high RAM footprint) that are useless on a CPU-only free-tier host.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

# Non-root user
RUN useradd -m awarex && mkdir -p /app/data /app/media && chown -R awarex /app
USER awarex

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
