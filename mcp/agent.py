from mcp.server.fastmcp import FastMCP
import rag_lib

# --- INITIALISATION DU SERVEUR ---
# FastMCP gère par défaut le mode SSE qui est le plus robuste pour OpenWebUI
mcp = FastMCP("Agent Nextcloud RAG")

# --- TOOLS ---

@mcp.tool()
def nc_list_files(path: str = "/") -> str:
    """Lister les fichiers d'un dossier Nextcloud via WebDAV."""
    dav = rag_lib.get_webdav_client()
    try:
        files = dav.ls(path)
        # On renvoie juste les noms pour pas polluer le contexte
        return str([f["name"] for f in files])
    except Exception as e:
        return f"Erreur WebDAV: {e}"

@mcp.tool()
def nc_write_file(filename: str, content: str) -> str:
    """Écrire un fichier texte dans Nextcloud."""
    dav = rag_lib.get_webdav_client()
    try:
        with dav.open(filename, mode="w", encoding="utf-8") as f:
            f.write(content)
        return f"Succès: Le fichier '{filename}' est créé sur Nextcloud."
    except Exception as e:
        return f"Erreur écriture WebDAV: {e}"

@mcp.tool()
def trigger_rag_indexing() -> str:
    """Relancer l’indexation RAG des documents Nextcloud."""
    try:
        files = rag_lib.index_nextcloud_folder("/")
        return f"Indexation terminée. Fichiers traités : {files}"
    except Exception as e:
        return f"Erreur indexation: {e}"

@mcp.tool()
def rag_search_nc(question: str) -> str:
    """Effectuer une recherche RAG sur les documents indexés."""
    context, sources = rag_lib.search_rag(question)
    if not context:
        return "Aucune information trouvée dans les documents indexés."
    return f"CONTEXTE TROUVÉ DANS {sources}:\n{context}"

# --- LANCEMENT ---
if __name__ == "__main__":
    # Cette méthode .run() configure automatiquement les routes /sse et /messages
    mcp.run(transport="sse", port=8080, host="0.0.0.0")