import os
# --- CORRECTION ICI : webdav3 au lieu de webdavclient3 ---
from webdav3.client import Client as WebDavClient
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
import requests

# Fonction pour obtenir l'embedding via Ollama
def get_embedding(text):
    # On utilise l'URL interne du réseau Docker
    ollama_url = f"{os.getenv('OLLAMA_HOST')}/api/embeddings"
    try:
        response = requests.post(ollama_url, json={"model": "mistral", "prompt": text})
        response.raise_for_status()
        return response.json()["embedding"]
    except Exception as e:
        print(f"Erreur embedding: {e}")
        return []

def index_nextcloud_files():
    # Connexion Nextcloud
    nc_options = {
        'webdav_hostname': os.getenv('NC_URL'),
        'webdav_login':    os.getenv('NC_USER'),
        'webdav_password': os.getenv('NC_PASS')
    }
    client = WebDavClient(nc_options)
    
    # Connexion ChromaDB
    chroma_client = chromadb.HttpClient(host=os.getenv('CHROMA_HOST'), port=8000)
    collection = chroma_client.get_or_create_collection(name="nextcloud_docs")

    # Ciblage du dossier
    target_folder = "IA-RAG/Docs-Nextcloud/"
    try:
        files = client.list(target_folder)
    except:
        return 0 # Dossier probablement vide ou inexistant
        
    count = 0
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)

    for file in files:
        if file.isDirectory: continue
        
        # Téléchargement
        local_path = f"/tmp/{os.path.basename(file.path)}"
        client.download_sync(remote_path=file.path, local_path=local_path)
        
        try:
            # Lecture (UTF-8)
            with open(local_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            
            if not text.strip(): continue

            # Découpage + Vectorisation
            chunks = text_splitter.split_text(text)
            
            for i, chunk in enumerate(chunks):
                vector = get_embedding(chunk)
                if not vector: continue
                
                collection.add(
                    embeddings=[vector],
                    documents=[chunk],
                    metadatas=[{"source": file.path}],
                    ids=[f"{file.path}_{i}"]
                )
            count += 1
            print(f"Indexé: {file.path}")
            
        except Exception as e:
            print(f"Erreur sur {file.path}: {e}")

    return count