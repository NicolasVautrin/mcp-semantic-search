# Concepts RAG (Retrieval-Augmented Generation)

## Qu'est-ce que le RAG ?

RAG est une technique qui combine la **récupération d'informations** (retrieval) avec la **génération de texte** par un modèle de langage (LLM).

## Principe de Fonctionnement

```
┌─────────────────────────────────────────────────────────┐
│                    INDEXATION                           │
└─────────────────────────────────────────────────────────┘

Documents/Code Source
        ↓
    Chunking (découpage)
        ↓
    Embeddings (vectorisation)
        ↓
Base Vectorielle (ChromaDB)


┌─────────────────────────────────────────────────────────┐
│                    RECHERCHE                            │
└─────────────────────────────────────────────────────────┘

Question Utilisateur
        ↓
    Embedding de la question
        ↓
    Recherche similarité (cosine, dot product)
        ↓
    Top-K documents pertinents
        ↓
    Augmentation du contexte LLM
        ↓
    Génération de la réponse
```

## Workflow Détaillé

### 1. Indexation

```python
# Étape 1 : Découpage
code_source = read_file("InvoiceServiceBase.java")
chunks = split_into_chunks(code_source)  # Méthodes, classes, etc.

# Étape 2 : Vectorisation
for chunk in chunks:
    embedding = model.encode(chunk)  # Transformation en vecteur [768 dimensions]

    # Étape 3 : Stockage
    collection.add(
        documents=[chunk],
        embeddings=[embedding],
        ids=[chunk_id],
        metadatas=[{"type": "code", "class": "InvoiceServiceBase"}]
    )
```

### 2. Recherche

```python
# Question de l'utilisateur
query = "Comment annuler une facture enchère ?"

# Vectorisation de la question
query_embedding = model.encode(query)  # [768 dimensions]

# Recherche par similarité
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=5
)

# Résultats triés par similarité :
# 1. InvoiceServiceBase.cancel() - 0.92 similarité
# 2. releaseAuctionLines() - 0.87 similarité
# 3. cancelCountryExit() - 0.81 similarité
```

### 3. Augmentation et Génération

```python
# Construire le contexte enrichi
context = "\n\n".join([doc for doc in results['documents']])

# Prompt augmenté pour le LLM
augmented_prompt = f"""
Contexte récupéré de la codebase :

{context}

---

Question : {query}

Réponds en te basant sur le contexte ci-dessus.
"""

# Génération par le LLM
response = llm.generate(augmented_prompt)
```

## Avantages du RAG

### ✅ Connaissances à Jour
- Accès à des données récentes sans réentraînement
- Ajout de nouvelles informations instantané

**Exemple** :
```python
# Sans RAG
User: "Comment fonctionne la ventilation dans notre système ?"
LLM: "En général, la ventilation comptable consiste à..." ❌ Réponse générique

# Avec RAG
User: "Comment fonctionne la ventilation dans notre système ?"
System: [Récupère VentilateStateOpenAuction, InvoiceServiceBase.ventilate()]
LLM: "Dans votre système, la ventilation utilise des séquences INVOICE_BA/INVOICE_BV..." ✅ Réponse spécifique
```

### ✅ Réduction des Hallucinations
- Réponses basées sur des sources vérifiables
- Citations possibles

**Exemple** :
```python
# Sans RAG
User: "Quelle séquence est utilisée pour les bordereaux vendeur ?"
LLM: "Probablement INVOICE_SELLER ou SELLER_INV..." ❌ Invente

# Avec RAG
User: "Quelle séquence est utilisée pour les bordereaux vendeur ?"
System: [Récupère VentilateStateOpenAuction.getSequence()]
LLM: "INVOICE_BV (voir VentilateStateOpenAuction.java:87)" ✅ Précis avec source
```

### ✅ Traçabilité
- Source des informations identifiable
- Audit trail

### ✅ Pas de Réentraînement
- Ajout de données sans modifier le modèle
- Coût réduit

## Limitations du RAG

### ❌ Qualité dépend de l'indexation
- Si le chunking est mauvais → résultats mauvais
- Si les embeddings sont inappropriés → recherche imprécise

### ❌ Latence
- Recherche vectorielle + génération LLM
- ~100-500ms selon la taille de l'index

### ❌ Dépend de la qualité des embeddings
- Modèle générique → comprend mal le code
- D'où l'importance d'embeddings spécialisés

## RAG vs Fine-tuning vs Contexte Brut

| Approche | Coût | Flexibilité | Qualité | Mise à jour |
|----------|------|-------------|---------|-------------|
| **RAG** | 💰 Faible | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | Instantanée |
| **Fine-tuning** | 💰💰💰 Élevé | ⭐⭐ | ⭐⭐⭐⭐⭐ | Réentraînement |
| **Contexte brut** | 💰 Très faible | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | Instantanée |

**Pourquoi RAG pour ce projet ?**
- ✅ Codebase trop large pour contexte brut (90K symbols vs 200K tokens max)
- ✅ Mise à jour fréquente (nouveau code quotidien)
- ✅ Coût raisonnable
- ✅ Qualité suffisante avec embeddings spécialisés

## Similarité Sémantique

### Comment ça marche ?

Les embeddings transforment du texte en vecteurs numériques dans un espace multidimensionnel où **la distance entre vecteurs représente la similarité sémantique**.

```python
# Exemple simplifié (2D au lieu de 768D)

code_1 = "public void cancel(Invoice invoice)"
embedding_1 = [0.8, 0.3]  # Point dans l'espace 2D

code_2 = "public void delete(Invoice invoice)"
embedding_2 = [0.82, 0.28]  # Très proche de code_1

code_3 = "public String getName()"
embedding_3 = [0.1, 0.9]  # Loin de code_1

# Similarité cosine
similarity(code_1, code_2) = 0.98  # Très similaire
similarity(code_1, code_3) = 0.12  # Très différent
```

### Métriques de Similarité

#### Cosine Similarity (la plus utilisée)
```python
cosine_sim = dot(A, B) / (norm(A) * norm(B))
# Valeur entre -1 et 1 (1 = identique)
```

**Avantage** : Insensible à la magnitude, sensible à l'orientation

#### Dot Product
```python
dot_product = sum(a_i * b_i for a_i, b_i in zip(A, B))
```

**Avantage** : Plus rapide, mais sensible à la magnitude

#### Euclidean Distance
```python
euclidean = sqrt(sum((a_i - b_i)^2))
```

**Inconvénient** : Sensible à la dimension, moins utilisé pour texte

## Application à Notre Codebase

### Cas d'usage 1 : Recherche de Concept Métier

```python
query = "Comment gérer les acomptes dans les factures ?"
# Embedding : [0.2, 0.8, 0.3, ..., 0.5]  # 768 dimensions

# Recherche dans collection_doc
results = collection_doc.query(query_embedding)

# Top résultats :
# 1. InvoiceServiceBase - chunk "business_logic" (0.91)
#    "Gestion des acomptes via releaseAdvancedPaymentLine()..."
# 2. AdvancedPaymentLine entity (0.85)
# 3. InvoiceControllerBase.reconcileAdvancedPayment() (0.82)
```

### Cas d'usage 2 : Recherche de Code Similaire

```python
query_code = """
public void process(Entity entity) {
    entity.setStatus(Status.PROCESSED);
    repository.save(entity);
}
"""

# Embedding via GraphCodeBERT
code_embedding = code_model.encode(query_code)

# Recherche dans collection_code
results = collection_code.query(code_embedding)

# Top résultats (code structurellement similaire) :
# 1. InvoiceServiceBase.cancel() - pattern set + save
# 2. LotService.block() - pattern set + save
# 3. AuctionLine.process() - pattern similaire
```

## Optimisations

### 1. Reranking
Après la recherche initiale, réordonner avec un modèle plus précis :

```python
# Recherche rapide : top 100
initial_results = collection.query(query, n_results=100)

# Reranking avec modèle cross-encoder (plus précis mais lent)
reranked = cross_encoder.rank(query, initial_results)

# Retourner top 10 après reranking
final_results = reranked[:10]
```

### 2. Filtres Hybrides
Combiner recherche vectorielle + filtres métadonnées :

```python
results = collection.query(
    query_embeddings=[query_embedding],
    where={
        "package": "open-auction-base",
        "type": "method",
        "is_public": True
    },
    n_results=10
)
```

### 3. Multi-Query
Générer plusieurs variantes de la question :

```python
original = "Comment annuler une facture ?"
variants = [
    "Invoice cancellation process",
    "Cancel invoice method",
    "Supprimer une facture"
]

all_results = []
for q in [original] + variants:
    results = collection.query(q)
    all_results.extend(results)

# Dédupliquer et fusionner les scores
final = merge_and_deduplicate(all_results)
```

## Conclusion

Le RAG est la technique idéale pour ce projet car :
1. Permet de gérer une large codebase (90K symbols)
2. Mise à jour facile (ajout de nouveaux symbols)
3. Coût raisonnable (modèles locaux gratuits)
4. Qualité élevée avec embeddings spécialisés
5. Traçabilité des sources

La clé du succès : **chunking intelligent + embeddings spécialisés + métadonnées riches**.
