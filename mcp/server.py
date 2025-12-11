import os
from fastmcp import FastMCP
from webdav3.client import Client as WebDavClient
import chromadb
# On importe ton script d'indexation existant
from indexer import index_nextcloud_files 

# Initialisation
mcp = FastMCP("Nextcloud Agent")

# --- FONCTIONS UTILITAIRES ---
def get_nc_client():
    options = {
        'webdav_hostname': os.getenv('NC_URL'),
        'webdav_login':    os.getenv('NC_USER'),
        'webdav_password': os.getenv('NC_PASS')
    }
    return WebDavClient(options)

def get_chroma_collection():
    chroma = chromadb.HttpClient(host=os.getenv('CHROMA_HOST'), port=8000)
    return chroma.get_or_create_collection(name="nextcloud_docs")

# --- TOOLS (OUTILS POUR L'IA) ---

@mcp.tool()
def nc_list_files(path: str = "/") -> str:
    """Lister les fichiers d'un dossier Nextcloud via WebDAV."""
    try:
        client = get_nc_client()
        files = client.list(path)
        # On renvoie juste les noms pour pas polluer le contexte
        return str([f.path for f in files])
    except Exception as e:
        return f"Erreur WebDAV: {e}"

@mcp.tool()
def nc_write_file(filename: str, content: str) -> str:
    """Écrire un fichier texte dans Nextcloud."""
    try:
        client = get_nc_client()
        # On écrit d'abord en local dans le conteneur
        local_path = f"/tmp/{os.path.basename(filename)}"
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        # Puis on envoie sur Nextcloud
        # Si le chemin complet n'est pas donné, on le met dans le dossier RAG par défaut
        remote_path = filename if "/" in filename else f"IA-RAG/Docs-Nextcloud/{filename}"
        client.upload_sync(remote_path=remote_path, local_path=local_path)
        return f"Succès: Le fichier '{remote_path}' est créé sur Nextcloud."
    except Exception as e:
        return f"Erreur écriture WebDAV: {e}"

@mcp.tool()
def trigger_rag_indexing() -> str:
    """Relancer l’indexation RAG des documents Nextcloud."""
    try:
        # On appelle la fonction de ton fichier indexer.py
        count = index_nextcloud_files()
        return f"Indexation terminée. {count} nouveaux documents traités."
    except Exception as e:
        return f"Erreur indexation: {e}"

@mcp.tool()
def rag_search_nc(question: str) -> str:
    """Effectuer une recherche RAG sur les documents indexés."""
    try:
        collection = get_chroma_collection()
        results = collection.query(query_texts=[question], n_results=3)
        if not results['documents'][0]:
             return "Aucune information trouvée dans les documents indexés."
        return f"CONTEXTE TROUVÉ :\n{str(results['documents'][0])}"
    except Exception as e:
        return f"Erreur RAG: {e}"

# --- LANCEMENT ---
if __name__ == "__main__":
    # IMPORTANT : On garde le port 8000 comme prévu dans ton Docker
    mcp.run(transport="sse", port=8000, host="0.0.0.0")