FROM python:3.12-slim AS builder
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake git ca-certificates \
    && git clone --depth 1 https://github.com/XboxDev/extract-xiso.git \
    && cd extract-xiso && mkdir build && cd build && cmake .. && make -j$(nproc)

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /build/extract-xiso/build/extract-xiso /usr/local/bin/extract-xiso
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
ENV X360_DATA_DIR=/data EXTRACT_XISO_BIN=extract-xiso
EXPOSE 8000
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]