# Удалённый MCP-сервер Авиатеки на Hugging Face Spaces (Docker, бесплатный CPU).
# Aviateka remote MCP server on Hugging Face Spaces (Docker, free CPU).
FROM python:3.12-slim
RUN pip install --no-cache-dir "aviateka-mcp>=0.17.0"
RUN useradd -m -u 1000 user
USER user
EXPOSE 7860
CMD ["aviateka-mcp", "--http", "--host", "0.0.0.0", "--port", "7860"]
