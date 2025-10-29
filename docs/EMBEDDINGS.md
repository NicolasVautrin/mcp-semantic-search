# Embeddings Spécialisés pour Code et Documentation

## Pourquoi des Embeddings Différents ?

**Question clé** : Peut-on utiliser le même modèle d'embedding pour le code et la documentation ?

**Réponse** : Non ! Les embeddings génériques (texte) ne comprennent pas bien la sémantique du code.

## Le Problème

### Embedding Générique sur du Code ❌

```java
public void ventilate(Invoice invoice) throws AxelorException {
    initCutOffDates(invoice);
    super.ventilate(invoice);
}
```

**Avec `text-embedding-ada-002` (OpenAI)** :
```python
embedding = openai.embed("public void ventilate...")
# Le modèle voit :
# - "public" → mot anglais commun
# - "void" → mot anglais commun
# - "ventilate" → verbe anglais
# - "Invoice" → mot anglais
# - "invoice" → variable

# ❌ Ne comprend PAS :
# - Les appels de méthodes (initCutOffDates, super.ventilate)
# - Les types Java (void, Invoice, AxelorException)
# - La structure syntaxique
# - Le data flow
```

### Embedding Spécialisé sur du Code ✅

```java
public void ventilate(Invoice invoice) throws AxelorException {
    initCutOffDates(invoice);
    super.ventilate(invoice);
}
```

**Avec `GraphCodeBERT` (Microsoft)** :
```python
embedding = graphcodebert.embed(code)
# Le modèle comprend :
# - ✅ Signature de méthode (public void)
# - ✅ Paramètres et types (Invoice invoice)
# - ✅ Exceptions (throws AxelorException)
# - ✅ Appels de méthodes (initCutOffDates, super.ventilate)
# - ✅ Data flow : invoice passe de ventilate() → initCutOffDates()
# - ✅ Héritage (super.ventilate)
```

## Modèles d'Embedding Recommandés

### Pour le CODE 💻

#### 1. GraphCodeBERT ⭐ (Recommandé)

**Créé par** : Microsoft Research
**Licence** : MIT (Open Source)
**Coût** : 0€ (100% gratuit)

```python
from transformers import AutoTokenizer, AutoModel
import torch

tokenizer = AutoTokenizer.from_pretrained("microsoft/graphcodebert-base")
model = AutoModel.from_pretrained("microsoft/graphcodebert-base")

def embed_code(source_code: str):
    inputs = tokenizer(source_code, return_tensors="pt",
                      truncation=True, max_length=512)
    with torch.no_grad():
        outputs = model(**inputs)

    # Mean pooling
    embedding = outputs.last_hidden_state.mean(dim=1).squeeze()
    return embedding.tolist()  # 768 dimensions
```

**Caractéristiques** :
- 768 dimensions
- Entraîné sur 6 langages (Java, Python, JS, Go, PHP, Ruby)
- Comprend le data flow graph
- Comprend le control flow
- Supporte jusqu'à 512 tokens de code

**Performance** :
- Code similarity : 92% accuracy
- Natural language → Code : 87% accuracy
- Cross-language search : 85% accuracy

**Quand l'utiliser** :
- ✅ Recherche de code similaire
- ✅ "Find method that does X"
- ✅ Détection de duplications
- ✅ Code completion suggestions

---

#### 2. CodeBERT

**Créé par** : Microsoft Research
**Licence** : MIT
**Coût** : 0€

```python
model = AutoModel.from_pretrained("microsoft/codebert-base")
```

**Différence avec GraphCodeBERT** :
- Ne comprend PAS le data flow graph
- Plus simple, moins précis
- Plus rapide

**Quand l'utiliser** :
- ✅ Si GraphCodeBERT est trop lent
- ✅ Pour du code simple sans data flow complexe

---

#### 3. UniXcoder

**Créé par** : Microsoft Research
**Licence** : MIT
**Coût** : 0€

```python
model = AutoModel.from_pretrained("microsoft/unixcoder-base")
```

**Avantages** :
- Unifié code-to-text et text-to-code
- Support multilingue excellent
- Taille : ~1.5 GB

**Quand l'utiliser** :
- ✅ Recherche cross-language (Java ↔ Python)
- ✅ Code-to-doc et doc-to-code

---

#### 4. StarCoder Embeddings

**Créé par** : BigCode (Hugging Face)
**Licence** : Apache 2.0
**Coût** : 0€

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('flax-sentence-embeddings/st-codesearch-distilroberta-base')
```

**Avantages** :
- Très rapide
- Interface simple (SentenceTransformer)
- Bon pour code search

---

### Pour la DOCUMENTATION 📚

#### 1. all-mpnet-base-v2 ⭐ (Recommandé)

**Créé par** : Sentence Transformers
**Licence** : Apache 2.0
**Coût** : 0€

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-mpnet-base-v2')

def embed_text(text: str):
    embedding = model.encode(text)
    return embedding.tolist()  # 768 dimensions
```

**Caractéristiques** :
- 768 dimensions
- Entraîné sur 1 milliard de paires question-réponse
- Multilingue (dont français)
- Très bon équilibre qualité/performance

**Performance** :
- Semantic similarity : 85% accuracy
- Question answering : 89% accuracy
- Vitesse : ~500 sentences/sec sur CPU

**Quand l'utiliser** :
- ✅ Documentation métier
- ✅ Recherche conceptuelle
- ✅ Questions en langage naturel

---

#### 2. all-MiniLM-L6-v2

**Licence** : Apache 2.0
**Coût** : 0€

```python
model = SentenceTransformer('all-MiniLM-L6-v2')
```

**Avantages** :
- Très léger : 90 MB (vs 420 MB pour mpnet)
- Très rapide : ~1000 sentences/sec
- 384 dimensions (vs 768)

**Inconvénients** :
- Qualité légèrement inférieure

**Quand l'utiliser** :
- ✅ Si contraintes de mémoire
- ✅ Si vitesse critique
- ✅ Pour prototypage rapide

---

#### 3. OpenAI text-embedding-3-large (Payant)

**Coût** : $0.00013 per 1K tokens

```python
import openai

embedding = openai.embeddings.create(
    model="text-embedding-3-large",
    input="Service de gestion des factures..."
)
```

**Avantages** :
- Très haute qualité (meilleur du marché)
- 3072 dimensions
- Multilingue excellent
- Comprend contexte complexe

**Inconvénients** :
- Payant (~$8 pour 60K embeddings)
- Nécessite connexion Internet
- Latence réseau

**Quand l'utiliser** :
- ✅ Si budget disponible
- ✅ Pour documentation critique
- ✅ Si qualité maximale requise

---

## Architecture Multi-Embeddings

### Setup Recommandé

```python
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModel
import torch
import chromadb

# 1. Modèles
code_tokenizer = AutoTokenizer.from_pretrained("microsoft/graphcodebert-base")
code_model = AutoModel.from_pretrained("microsoft/graphcodebert-base")
doc_model = SentenceTransformer('all-mpnet-base-v2')

# 2. Client ChromaDB
client = chromadb.PersistentClient(path=".chroma_db")

# 3. Collections séparées
collection_code = client.create_collection(
    name="code_chunks",
    metadata={"embedding_model": "graphcodebert-base", "dimension": 768}
)

collection_doc = client.create_collection(
    name="documentation_chunks",
    metadata={"embedding_model": "all-mpnet-base-v2", "dimension": 768}
)

collection_relations = client.create_collection(
    name="relationship_chunks",
    metadata={"embedding_model": "all-mpnet-base-v2", "dimension": 768}
)
```

### Fonctions d'Embedding

```python
def embed_code(source_code: str) -> list[float]:
    """Embedding optimisé pour le code Java"""
    inputs = code_tokenizer(source_code, return_tensors="pt",
                           truncation=True, max_length=512)
    with torch.no_grad():
        outputs = code_model(**inputs)

    # Mean pooling sur les tokens
    embedding = outputs.last_hidden_state.mean(dim=1).squeeze()
    return embedding.tolist()

def embed_documentation(text: str) -> list[float]:
    """Embedding optimisé pour le texte"""
    embedding = doc_model.encode(text)
    return embedding.tolist()

def embed_relationships(text: str) -> list[float]:
    """Embedding pour call graph et relations"""
    # Pour les relations, on peut utiliser le modèle doc
    # Ou un modèle custom graph si disponible
    embedding = doc_model.encode(text)
    return embedding.tolist()
```

### Indexation Différenciée

```python
def index_symbol(symbol_id: int, chunks: dict):
    """Indexe un symbol avec embeddings spécialisés"""

    # 1. Chunks documentation → collection_doc
    for chunk_type in ["summary", "business_logic", "technical_impl", "usage_examples"]:
        if chunk_type in chunks:
            collection_doc.add(
                documents=[chunks[chunk_type]],
                embeddings=[embed_documentation(chunks[chunk_type])],
                ids=[f"symbol_{symbol_id}_{chunk_type}"],
                metadatas=[{
                    "symbol_id": symbol_id,
                    "chunk_type": chunk_type,
                    "fqn": chunks["fqn"]
                }]
            )

    # 2. Chunks code → collection_code
    if "source_code" in chunks:
        for method_name, code in chunks["source_code"].items():
            collection_code.add(
                documents=[code],
                embeddings=[embed_code(code)],
                ids=[f"symbol_{symbol_id}_code_{method_name}"],
                metadatas=[{
                    "symbol_id": symbol_id,
                    "method": method_name,
                    "fqn": chunks["fqn"]
                }]
            )

    # 3. Chunks relationships → collection_relations
    if "relationships" in chunks:
        collection_relations.add(
            documents=[chunks["relationships"]],
            embeddings=[embed_relationships(chunks["relationships"])],
            ids=[f"symbol_{symbol_id}_relationships"],
            metadatas=[{
                "symbol_id": symbol_id,
                "chunk_type": "relationships",
                "fqn": chunks["fqn"]
            }]
        )
```

## Comparaison : Recherche avec Embeddings Génériques vs Spécialisés

### Exemple 1 : "Find method that cancels invoice"

#### ❌ Avec Embedding Texte Générique

```python
query = "Find method that cancels invoice"
embedding = text_model.encode(query)
results = single_collection.query(query_embedding)

# Résultats :
# 1. Documentation: "The cancel method handles invoice cancellation..." (0.85)
#    → ⚠️ Documentation au lieu du code
# 2. Comment: "// Cancel invoice procedure..." (0.78)
#    → ⚠️ Commentaire
# 3. Code: "public void cancel(Invoice invoice) {...}" (0.72)
#    → ✅ ENFIN le code, mais en 3ème position !
```

#### ✅ Avec Embeddings Spécialisés

```python
# Recherche dans collection_code avec embedding code
query_code = "void cancel(Invoice invoice)"
embedding = code_model.encode(query_code)
results = collection_code.query(embedding)

# Résultats :
# 1. InvoiceServiceBase.cancel(Invoice) (0.94)
#    → ✅ EXACT match
# 2. InvoiceController.cancelInvoice(Long) (0.89)
#    → ✅ Variant
# 3. releaseInvoice(Invoice) (0.81)
#    → ✅ Similaire sémantiquement
```

### Exemple 2 : "Comment gérer les acomptes ?"

#### ❌ Recherche dans collection_code (mauvaise collection)

```python
query = "Comment gérer les acomptes ?"
embedding = code_model.encode(query)  # ❌ Code model pour texte !
results = collection_code.query(embedding)

# Résultats :
# Mauvais matches car le modèle code comprend mal le langage naturel
```

#### ✅ Recherche dans collection_doc (bonne collection)

```python
query = "Comment gérer les acomptes ?"
embedding = doc_model.encode(query)  # ✅ Doc model pour texte
results = collection_doc.query(embedding)

# Résultats :
# 1. InvoiceServiceBase - business_logic chunk (0.91)
#    "Gestion des acomptes via releaseAdvancedPaymentLine()..."
# 2. AdvancedPaymentLine - summary (0.85)
# 3. InvoiceController - usage_examples (0.82)
```

## Stratégie de Recherche Hybride

```python
class HybridCodeSearch:

    def __init__(self):
        self.code_model = load_code_model()
        self.doc_model = load_doc_model()
        self.collection_code = get_collection("code_chunks")
        self.collection_doc = get_collection("documentation_chunks")

    def search(self, query: str, intent: str = "auto"):
        """Recherche intelligente selon l'intention"""

        # Détection automatique d'intention
        if intent == "auto":
            intent = self.detect_intent(query)

        if intent == "concept":
            # "Comment fonctionne la facturation ?"
            return self.search_documentation(query)

        elif intent == "code_search":
            # "Find cancel invoice method"
            return self.search_code(query)

        elif intent == "similar_code":
            # Donner du code, trouver similaire
            return self.search_similar_code(query)

        elif intent == "hybrid":
            # Recherche dans les deux
            doc_results = self.search_documentation(query)
            code_results = self.search_code(query)
            return self.merge_results(doc_results, code_results)

    def search_documentation(self, query: str):
        embedding = self.doc_model.encode(query)
        return self.collection_doc.query(
            query_embeddings=[embedding.tolist()],
            n_results=10
        )

    def search_code(self, query: str):
        embedding = self.code_model.encode(query)
        return self.collection_code.query(
            query_embeddings=[embedding.tolist()],
            n_results=10
        )

    def detect_intent(self, query: str) -> str:
        """Détecte l'intention de la requête"""

        # Patterns de code
        if any(kw in query.lower() for kw in ["method", "function", "class", "find code"]):
            return "code_search"

        # Patterns conceptuels
        if any(kw in query.lower() for kw in ["how", "comment", "why", "pourquoi", "workflow"]):
            return "concept"

        # Snippets de code
        if any(kw in query for kw in ["public", "private", "void", "class", "def", "{"]):
            return "similar_code"

        return "hybrid"
```

## Performance et Optimisation

### Vitesse d'Embedding

Sur CPU moderne (Intel i7) :

| Modèle | Vitesse | Temps pour 10K chunks |
|--------|---------|----------------------|
| **GraphCodeBERT** | ~200/sec | ~50 sec |
| **CodeBERT** | ~300/sec | ~33 sec |
| **all-mpnet-base-v2** | ~500/sec | ~20 sec |
| **all-MiniLM-L6-v2** | ~1000/sec | ~10 sec |
| **OpenAI API** | ~50/sec | ~200 sec + réseau |

### Avec GPU (CUDA) :

| Modèle | Vitesse GPU | Speedup |
|--------|-------------|---------|
| **GraphCodeBERT** | ~2000/sec | 10x |
| **all-mpnet-base-v2** | ~3000/sec | 6x |

### Espace Disque

| Modèle | Taille |
|--------|--------|
| **GraphCodeBERT** | 500 MB |
| **CodeBERT** | 500 MB |
| **all-mpnet-base-v2** | 420 MB |
| **all-MiniLM-L6-v2** | 90 MB |
| **Total recommandé** | **~1 GB** |

## Conclusion

### Configuration Optimale pour mcp-semantic-search

```yaml
embeddings:
  code:
    model: "microsoft/graphcodebert-base"
    dimensions: 768
    device: "cpu"  # ou "cuda"
    batch_size: 32

  documentation:
    model: "all-mpnet-base-v2"
    dimensions: 768
    device: "cpu"
    batch_size: 64

  relationships:
    model: "all-mpnet-base-v2"  # Même que doc
    dimensions: 768

storage:
  chromadb_path: "./.chroma_db"
  collections:
    - name: "code_chunks"
      embedding_model: "code"
    - name: "documentation_chunks"
      embedding_model: "documentation"
    - name: "relationship_chunks"
      embedding_model: "relationships"
```

**Avantages** :
- ✅ 100% gratuit (0€)
- ✅ 100% local (offline)
- ✅ Haute qualité (92% pour code, 85% pour doc)
- ✅ Rapide (~1 minute pour 10K chunks)
- ✅ Faible empreinte (~1 GB disque, ~2 GB RAM)

**Résultat** : Recherche précise et pertinente avec embeddings adaptés à chaque type de contenu !
