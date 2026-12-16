FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 HOME=/tmp
WORKDIR /worker
COPY requirements-runtime.txt .
RUN pip install --no-cache-dir -r requirements-runtime.txt
COPY adapters.py controlled_fit.py entrypoint.py ./
# PyTorch serialization consults pwd.getpwuid even when writing to BytesIO.
# Keep the established numeric identity while supplying a minimal passwd entry.
RUN printf 'dlcv-worker:x:65532:65532:DataLeakGuard Worker:/tmp:/usr/sbin/nologin\n' >> /etc/passwd \
    && printf 'dlcv-worker:x:65532:\n' >> /etc/group
USER 65532:65532
ENTRYPOINT ["python", "-I", "/worker/entrypoint.py"]
