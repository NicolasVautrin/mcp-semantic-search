# Stratégie de Chunking

## Pourquoi le Chunking est Crucial

Le chunking (découpage) est l'étape la plus importante dans un système RAG. Un mauvais chunking = mauvais résultats, même avec les meilleurs modèles.

## Problème : Tout Mélanger

### ❌ Approche Naïve

```python
# MAUVAIS : Tout mettre ensemble
symbol_data = f"""
Class: InvoiceServiceBase
Extends: InvoiceServiceProjectImpl

{documentation_text}

{source_code}

Called by: InvoiceController, WorkflowService

Dependencies: LotRepository, AuctionLineRepository
"""

# Problèmes :
# 1. Embedding bruité (code + doc + relations mélangés)
# 2. Contexte inapproprié selon la requête
# 3. Perte de précision dans la recherche
```

**Exemple de Recherche Ratée** :

```python
query = "Comment annuler une facture ?"

# Avec chunk mixte, l'embedding contient :
# - 30% documentation ("annulation de facture, libération des lots...")
# - 50% code Java (syntaxe, imports, variables)
# - 20% relations (FQN, appels)

# Résultat : Embedding pollué, mauvaise similarité
result_score = 0.65  # ⚠️ Score moyen
```

## Solution : Chunking Spécialisé

### ✅ Approche Optimale

Créer **plusieurs chunks par symbol**, chacun spécialisé dans un type de contenu.

## Types de Chunks

### 1. Summary Chunk

**Objectif** : Vue d'ensemble rapide

**Contenu** :
- Résumé en 2-3 phrases
- Objectif principal
- Domaine métier

**Taille** : ~500 caractères

**Cas d'usage** :
- Liste de résultats de recherche
- Vue d'ensemble du codebase
- Navigation rapide

**Exemple** :

```json
{
  "id": "symbol_27074_summary",
  "type": "summary",
  "content": "InvoiceServiceBase - Service principal de gestion des factures d'enchères. Gère la comptabilisation (ventilation), l'annulation avec libération des lots, les acomptes et l'envoi d'emails pour les bordereaux acheteur/vendeur.",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "summary",
    "fqn": "com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase",
    "tags": ["invoice", "auction", "service"]
  }
}
```

**Requêtes matching** :
- "Quel service gère les factures ?"
- "Vue d'ensemble des services d'enchères"
- "Fonctionnalités de facturation"

---

### 2. Business Logic Chunk

**Objectif** : Comprendre les règles métier

**Contenu** :
- Règles de gestion
- Workflow détaillé
- Contraintes métier
- Effets de bord métier

**Taille** : ~2000 caractères

**Cas d'usage** :
- Comprendre le "comment ça marche"
- Questions métier
- Analyse de processus

**Exemple** :

```json
{
  "id": "symbol_27074_business",
  "type": "business_logic",
  "content": """
Règles métier de InvoiceServiceBase:

VENTILATION (Comptabilisation):
- Initialise les dates de cut-off sur toutes les lignes avant comptabilisation
- Si ligne sans date : date facture est utilisée
- Pour bordereaux acheteur (BA): utilise séquence INVOICE_BA
- Pour bordereaux vendeur (BV): utilise séquence INVOICE_BV
- BV : génère automatiquement le numéro fournisseur = ID facture
- Crée les écritures comptables (Move)
- Change le statut VALIDATED → VENTILATED

ANNULATION:
1. Annule les écritures comptables (Move)
2. Libère les lots d'enchères :
   - Supprime liens buyer_invoice / seller_invoice
   - Reset les groupes comptabilisation TVA
   - Reset l'écart de réserve (pour BV)
3. Libère les acomptes : remet invoice = NULL
4. Annule les sorties pays (douane) si applicables
5. Libère les lignes de prestation : reset quantités facturées
6. Statut → CANCELED

RÈGLES:
- Toutes les opérations sont transactionnelles (@Transactional)
- Rollback automatique en cas d'erreur
- Les bordereaux BA/BV ont des traitements spéciaux
- L'annulation est réversible (données préservées)
""",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "business_logic",
    "business_domain": "facturation_encheres",
    "operations": ["ventilation", "annulation"]
  }
}
```

**Requêtes matching** :
- "Comment fonctionne l'annulation de facture ?"
- "Quelles sont les étapes de ventilation ?"
- "Que se passe-t-il quand on annule un bordereau ?"

---

### 3. Technical Implementation Chunk

**Objectif** : Détails techniques d'implémentation

**Contenu** :
- Architecture (héritage, patterns)
- Dépendances (services, repositories)
- Side effects techniques
- Transactions et gestion d'erreurs
- Performance

**Taille** : ~2000 caractères

**Cas d'usage** :
- Questions d'implémentation
- Analyse de dépendances
- Refactoring

**Exemple** :

```json
{
  "id": "symbol_27074_technical",
  "type": "technical_impl",
  "content": """
Implémentation technique de InvoiceServiceBase:

ARCHITECTURE:
- Extends: InvoiceServiceProjectImpl (Axelor)
  └─ InvoiceServiceSupplychainImpl
     └─ InvoiceServiceImpl
- Pattern: Service Layer avec injection de dépendances (Guice)
- Toutes méthodes publiques: @Transactional(rollbackOn = Exception.class)

DÉPENDANCES INJECTÉES:
- LotRepository: Accès aux lots d'enchères
- AuctionLineRepository: Gestion des lignes d'enchère
- MissionServiceLineRepository: Prestations associées
- InvoiceBAMailService: Service d'envoi emails
- ReserveVarianceManager: Calcul écarts de réserve
- CountryExitService: Gestion douanière
- VentilateFactory: Fabrique de ventilateurs
- CancelFactory: Fabrique d'annulation

SIDE EFFECTS:
- ventilate():
  * Modifie InvoiceLine (dates cut-off)
  * Crée Move (écritures comptables)
  * Change invoice.status
  * Génère invoice.invoiceId via Sequence

- cancel():
  * Modifie Lot (clear invoice links)
  * Modifie AuctionLine (clear VAT groups)
  * Modifie AdvancedPaymentLine (clear invoice)
  * Modifie/Annule CountryExit
  * Supprime Move
  * Change invoice.status

GESTION ERREURS:
- @Transactional rollback automatique
- Exceptions propagées via AxelorException
- TraceBackService pour logging

PERFORMANCE:
- Opérations en masse disponibles:
  * massCreateRefund(Collection<Long>)
  * massSendMailInvoiceBA(Collection<Long>)
- Utilise ModelHelper.toStream() pour batch
- Compteur IntCounter pour suivi progression
""",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "technical_impl",
    "patterns": ["service_layer", "dependency_injection", "transaction_management"]
  }
}
```

**Requêtes matching** :
- "Quelles sont les dépendances de InvoiceServiceBase ?"
- "Comment sont gérées les transactions ?"
- "Quels sont les effets de bord de ventilate() ?"

---

### 4. Source Code Chunk

**Objectif** : Code source brut pour analyse

**Contenu** :
- Code Java complet
- Une méthode par chunk (pour méthodes importantes)
- Ou classe entière pour petites classes

**Taille** : ~4000 caractères max par chunk

**Cas d'usage** :
- Recherche de code similaire
- Analyse de patterns
- Exemples concrets
- Debugging

**Exemple** :

```json
{
  "id": "symbol_27074_code_ventilate",
  "type": "source_code",
  "content": """
@Override
public void ventilate(Invoice invoice) throws AxelorException {
  initCutOffDates(invoice);
  super.ventilate(invoice);
}

@Transactional(rollbackOn = Exception.class)
public void initCutOffDates(Invoice invoice) throws AxelorException {
  for (InvoiceLine invoiceLine : invoice.getInvoiceLineList()) {
    if (invoiceLine.getCutOffStartDate() == null
        && invoiceLine.getCutOffEndDate() == null) {
      invoiceLine.setCutOffStartDate(invoice.getInvoiceDate());
      invoiceLine.setCutOffEndDate(invoice.getInvoiceDate());
    }
    invoiceLineRepo.save(invoiceLine);
  }
}
""",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "source_code",
    "method_name": "ventilate",
    "line_start": 130,
    "line_end": 145,
    "language": "java"
  }
}
```

**Requêtes matching** :
- "Montre-moi le code de ventilation"
- Recherche de similarité : `def process(entity): entity.save()`
- "Exemples d'utilisation de @Transactional"

---

### 5. Relationships Chunk

**Objectif** : Call graph et dépendances

**Contenu** :
- Qui appelle ce symbol (callers)
- Ce que ce symbol appelle (callees)
- Hiérarchie d'héritage
- Entités manipulées

**Taille** : ~1000 caractères

**Cas d'usage** :
- Impact analysis
- Navigation dans le code
- Compréhension des flux

**Exemple** :

```json
{
  "id": "symbol_27074_relationships",
  "type": "relationships",
  "content": """
Relations de InvoiceServiceBase:

APPELÉ PAR (2 callers):
- InvoiceControllerBase.ventilate() [ligne 245]
  → Contexte: Action utilisateur "Comptabiliser"
- WorkflowVentilationService.process() [ligne 87]
  → Contexte: Ventilation automatique par workflow

APPELLE (méthodes clés):
- initCutOffDates(Invoice) [même classe]
- super.ventilate(Invoice) [InvoiceServiceProjectImpl]
  └─ qui appelle VentilateFactory.getVentilateState()
     └─ retourne VentilateStateOpenAuction
- releaseAuctionLines(Invoice) [dans cancel()]
- cancelCountryExit(Invoice) [dans cancel()]
- InvoiceBAMailService.sendMailInvoiceBA()

UTILISE ENTITÉS:
- Invoice (lecture/écriture statut, dates)
- InvoiceLine (modification dates cut-off)
- Lot (libération invoice links)
- AuctionLine (clear VAT groups)
- AdvancedPaymentLine (clear invoice)
- CountryExit (annulation)
- Move (création/suppression écritures)

HIÉRARCHIE:
InvoiceServiceBase
  → InvoiceServiceProjectImpl
    → InvoiceServiceSupplychainImpl
      → InvoiceServiceImpl (Axelor)

IMPLÉMENTE: Aucune interface
""",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "relationships",
    "caller_count": 2,
    "callee_count": 8,
    "entity_count": 7
  }
}
```

**Requêtes matching** :
- "Qui appelle InvoiceServiceBase.ventilate ?"
- "Quel est l'impact de modifier InvoiceServiceBase ?"
- "Quelles entités sont modifiées par cancel() ?"

---

### 6. Usage Examples Chunk

**Objectif** : Exemples d'utilisation pratiques

**Contenu** :
- Scénarios d'usage
- Exemples de code appelant
- Cas limites
- Bonnes pratiques

**Taille** : ~1500 caractères

**Cas d'usage** :
- Apprendre à utiliser un symbol
- Comprendre les patterns d'usage
- Exemples pour nouveaux développeurs

**Exemple** :

```json
{
  "id": "symbol_27074_usage",
  "type": "usage_examples",
  "content": """
Exemples d'utilisation de InvoiceServiceBase:

SCÉNARIO 1: Comptabiliser un bordereau acheteur
```java
@Inject InvoiceServiceBase invoiceService;

// Après validation d'un bordereau acheteur
Invoice invoice = invoiceRepo.find(invoiceId);
if (invoice.getStatusSelect() == InvoiceRepository.STATUS_VALIDATED) {
    invoiceService.ventilate(invoice);
    // → Génère ID via INVOICE_BA
    // → Crée écritures comptables
    // → Status → VENTILATED
}
```

SCÉNARIO 2: Annuler une facture avec libération des lots
```java
Invoice invoice = invoiceRepo.find(invoiceId);
invoiceService.cancel(invoice);
// → Annule écritures
// → Libère lots (buyer_invoice = null)
// → Libère acomptes
// → Annule sorties pays
// → Status → CANCELED
```

SCÉNARIO 3: Envoi email après création
```java
@Override
public void afterCreate(Invoice invoice) throws AxelorException {
    if (invoice.getInvoiceBAAutomaticMailOnCreate()) {
        invoiceService.sendMailInvoiceBA(invoice);
    }
}
```

SCÉNARIO 4: Opérations en masse
```java
Collection<Long> invoiceIds = Arrays.asList(1L, 2L, 3L, 4L);

// Envoi emails groupé
invoiceService.massSendMailInvoiceBA(invoiceIds);

// Création avoirs groupée
invoiceService.massCreateRefund(invoiceIds);
```

BONNES PRATIQUES:
- Toujours vérifier le statut avant ventilation
- Utiliser opérations masse pour >10 factures
- La ventilation est irréversible (sauf annulation complète)
- L'annulation libère TOUTES les ressources liées
""",
  "metadata": {
    "symbol_id": 27074,
    "chunk_type": "usage_examples",
    "scenario_count": 4
  }
}
```

**Requêtes matching** :
- "Comment utiliser InvoiceServiceBase ?"
- "Exemple de ventilation de facture"
- "Bonnes pratiques pour annuler une facture"

---

## Stratégie de Chunking par Type de Symbol

### Classes de Service

```python
chunks = [
    "summary",           # Vue d'ensemble
    "business_logic",    # Règles métier
    "technical_impl",    # Architecture et dépendances
    "source_code",       # Code des méthodes publiques (1 chunk/méthode)
    "relationships",     # Call graph
    "usage_examples"     # Scénarios
]
# Total : 6 + N chunks (N = nombre de méthodes publiques)
```

### Classes Entity

```python
chunks = [
    "summary",           # Description de l'entité
    "technical_impl",    # Champs, contraintes, relations JPA
    "source_code",       # Définition complète
    "relationships"      # Où est utilisée
]
# Total : 4 chunks
```

### Controllers

```python
chunks = [
    "summary",           # Points d'entrée exposés
    "business_logic",    # Scénarios utilisateur
    "source_code",       # Endpoints (1 chunk/endpoint)
    "relationships"      # Services appelés
]
# Total : 3 + N chunks
```

### Utilitaires

```python
chunks = [
    "summary",           # À quoi sert cet utilitaire
    "source_code",       # Code complet
    "usage_examples"     # Exemples
]
# Total : 3 chunks
```

## Recherche Multi-Chunks

### Stratégie selon l'Intention

```python
def smart_search(query: str, intent: str):
    if intent == "overview":
        # Chercher dans summaries uniquement
        return search(query, chunk_types=["summary"])

    elif intent == "how_it_works":
        # Priorité business logic
        return search(query, chunk_types=["business_logic", "usage_examples"])

    elif intent == "implementation":
        # Code + technique
        return search(query, chunk_types=["technical_impl", "source_code"])

    elif intent == "impact_analysis":
        # Relations
        return search(query, chunk_types=["relationships"])

    elif intent == "learn_usage":
        # Exemples
        return search(query, chunk_types=["usage_examples", "business_logic"])
```

### Reconstruction du Contexte Complet

```python
def get_full_context(symbol_id: int):
    """Récupère tous les chunks d'un symbol"""

    chunks = {
        "summary": collection_doc.get(f"symbol_{symbol_id}_summary"),
        "business_logic": collection_doc.get(f"symbol_{symbol_id}_business"),
        "technical_impl": collection_doc.get(f"symbol_{symbol_id}_technical"),
        "source_code": collection_code.get(f"symbol_{symbol_id}_code_*"),  # Tous les chunks code
        "relationships": collection_relations.get(f"symbol_{symbol_id}_relationships"),
        "usage_examples": collection_doc.get(f"symbol_{symbol_id}_usage")
    }

    return chunks
```

## Estimation de Volume

Pour 10,000 symbols custom :

| Type Symbol | Count | Chunks/Symbol | Total Chunks |
|-------------|-------|---------------|--------------|
| Services | 500 | 6 + 5 méthodes = 11 | 5,500 |
| Controllers | 100 | 3 + 3 endpoints = 6 | 600 |
| Entities | 1,000 | 4 | 4,000 |
| Utilitaires | 500 | 3 | 1,500 |
| Autres | 7,900 | 2 (summary + code) | 15,800 |
| **TOTAL** | **10,000** | | **27,400 chunks** |

**Espace disque** : ~27,400 chunks × 10 KB moyen = **~270 MB** (très raisonnable)

## Conclusion

Le chunking spécialisé est la clé d'un RAG performant :

1. **Précision** : Chaque chunk répond à un besoin spécifique
2. **Qualité** : Embeddings homogènes et pertinents
3. **Flexibilité** : Recherche adaptée selon l'intention
4. **Performance** : Chunks plus petits = recherche plus rapide

**Règle d'or** : Un chunk = un type de contenu = un embedding optimal
