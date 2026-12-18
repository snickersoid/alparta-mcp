FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY alparta_mcp ./alparta_mcp
RUN pip install --no-cache-dir .
ENTRYPOINT ["alparta-mcp", "--stdio"]
