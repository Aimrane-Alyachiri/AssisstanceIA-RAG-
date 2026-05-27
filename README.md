# AISmartSupport - Knowledge Assistant

Assistant intelligent base sur LLM + RAG pour repondre uniquement a partir des PDF internes places dans le dossier `PDF/`.


## Structure

```text
backend/
  main.py
  rag.py
  requirements.txt
  .env
frontend/
  src/
  package.json
  vite.config.js
PDF/
  document1.pdf
  document2.pdf
README.md
```

Le backend utilise automatiquement `backend/PDF/` si ce dossier existe. Sinon, il utilise le dossier `PDF/` situe a la racine du projet.

## Installation backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ajoute ta cle Groq dans `backend/.env` :

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Lancer l'API :

```bash
uvicorn main:app --reload
```

API disponible sur `http://localhost:8000`.

## Installation frontend

```bash
cd frontend
npm install
npm run dev
```

Interface disponible sur `http://localhost:5173`.

## Fonctionnement RAG

1. Le backend charge tous les fichiers `.pdf` du dossier `PDF/`.
2. Le texte est extrait avec `PyPDFLoader`.
3. Les pages sont decoupees en chunks avec `RecursiveCharacterTextSplitter`.
4. Les embeddings sont crees avec `sentence-transformers/all-MiniLM-L6-v2`.
5. Les chunks sont indexes dans FAISS.
6. La route `POST /chat` recupere les passages pertinents.
7. Le contexte et la question sont envoyes a Groq.
8. La reponse est affichee dans React avec les sources retrouvees.

## Exemple d'appel API

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"Resume le contenu principal des documents.\"}"
```
