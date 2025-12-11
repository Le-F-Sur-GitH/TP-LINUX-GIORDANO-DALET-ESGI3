FROM python:3.10-slim

WORKDIR /app

# On copie les fichiers
COPY requirements.txt .

# On installe les dépendances de base
RUN pip install --no-cache-dir -r requirements.txt

# --- LA LIGNE MAGIQUE POUR FORCER L'INSTALLATION ---
RUN pip install webdavclient3 fastmcp uvicorn chromadb requests

COPY . .

EXPOSE 8000

CMD ["python", "server.py"]