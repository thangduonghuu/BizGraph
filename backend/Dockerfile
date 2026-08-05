FROM python:3.12-slim

WORKDIR /app

# Debian-based (not alpine) so C-extension deps (PyMuPDF, rapidfuzz) install
# from prebuilt manylinux wheels instead of needing a source build.
# tesseract-ocr is the native binary pytesseract shells out to for scanned-PDF OCR.
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY bizgraph ./bizgraph
RUN pip install --no-cache-dir .

ENV BIZGRAPH_DATA_DIR=/app/data
VOLUME /app/data

EXPOSE 8000

CMD ["bizgraph", "serve", "--host", "0.0.0.0", "--port", "8000"]
