# Ordre d'Indexation Optimal

## La Question Stratégique

**Faut-il indexer des racines (Controllers, entry points) vers les feuilles (utilitaires), ou l'inverse ?**

Cette question impacte directement la qualité de la documentation générée et l'efficacité du processus.

## Approche 1 : Bottom-Up (Feuilles → Racines) 🌱

### Principe

Commencer par documenter les classes/méthodes qui n'ont **aucune dépendance**, puis remonter vers les entry points.

```
Ordre :
1. Entités (Invoice, Lot, Partner)
2. Utilitaires (DateUtils, StringHelper)
3. Repositories
4. Services métier
5. Controllers
```

### Avantages ✅

#### 1. Contexte Auto-Suffisant

```java
// FEUILLE : Pas de dépendance
public class InvoiceLine {
    private BigDecimal amount;
    private Product product;

    public BigDecimal getAmount() { return amount; }
}

// ✅ Facile à documenter : entité pure, pas de logique complexe
```

#### 2. Documentation Réutilisable

```python
# Étape 1 : Documenter la feuille
doc_invoice_line = generate_doc(InvoiceLine)
# → "InvoiceLine : Ligne de facture avec montant et produit"

# Étape 2 : Documenter le parent AVEC contexte des dépendances
doc_invoice_service = generate_doc(
    InvoiceServiceBase,
    context=[doc_invoice_line, doc_lot, doc_auction_line]  # ✅ Déjà documentées !
)
# → "InvoiceServiceBase utilise InvoiceLine (ligne de facture avec montant)..."
```

Le LLM comprend mieux car il a le contexte complet des dépendances.

#### 3. Pas de "Trous" dans la Compréhension

```
InvoiceServiceBase.ventilate()
  ↓ appelle
  initCutOffDates()  ← ✅ déjà documenté
    ↓ appelle
    InvoiceLine.setCutOffDate()  ← ✅ déjà documenté

// Le LLM voit tout le flow d'exécution
```

### Inconvénients ❌

#### 1. Beaucoup de Bruit

```java
// 80% des feuilles sont triviales
public BigDecimal getAmount() { return amount; }
public void setAmount(BigDecimal amount) { this.amount = amount; }
public String getName() { return name; }

// ❌ Perte de temps à documenter des getters/setters
// ❌ Pollution de l'index avec du contenu sans valeur
```

#### 2. Pas de Vision Métier d'Abord

On documente d'abord les détails techniques avant de comprendre le business :

```
Ordre réel :
1. BigDecimal operations ← Trivial
2. String utilities ← Trivial
3. Entity getters/setters ← Trivial
...
9847. InvoiceServiceBase.ventilate() ← ⭐ CRITIQUE MÉTIER

// On découvre le métier à la fin !
```

---

## Approche 2 : Top-Down (Racines → Feuilles) 🌳

### Principe

Commencer par documenter les **points d'entrée** (Controllers, API), puis descendre vers les détails.

```
Ordre :
1. Controllers (Entry points)
2. Services métier principaux
3. Services secondaires
4. Repositories
5. Entités et utilitaires
```

### Avantages ✅

#### 1. Vision Métier en Premier

```java
// RACINE : Point d'entrée utilisateur
@PostMapping("/invoice/ventilate")
public void ventilateInvoice(@RequestParam Long id) {
    Invoice invoice = invoiceRepo.find(id);
    invoiceService.ventilate(invoice);
}

// ✅ On comprend d'abord le USE CASE métier
// → "L'utilisateur clique sur Comptabiliser"
// → "Le système appelle ventilate()"
// → "La facture passe en statut VENTILATED"
```

#### 2. Priorisation Naturelle

```
Documentation dans l'ordre d'importance :

1. InvoiceControllerBase.ventilate()
   → ⭐⭐⭐⭐⭐ Point d'entrée critique

2. InvoiceServiceBase.ventilate()
   → ⭐⭐⭐⭐ Logique métier centrale

3. VentilateStateOpenAuction
   → ⭐⭐⭐ Implémentation spécifique

4. initCutOffDates()
   → ⭐⭐ Détail technique

5. InvoiceLine.setCutOffDate()
   → ⭐ Trivial (peut être skippé)
```

Les symbols les plus importants sont documentés en premier.

#### 3. Moins de Volume

```python
# Filtrage naturel : on descend seulement si nécessaire

racines = get_controllers()  # 100 controllers

for controller in racines:
    doc_controller = generate_doc(controller)

    # Descendre seulement vers les dépendances NON-TRIVIALES
    services = get_called_services(controller)
    for service in services:
        if not is_trivial(service):  # Exclut getters/setters
            doc_service = generate_doc(service)

# Résultat : 100 controllers + 500 services = 600 symbols
# Au lieu de 90,000 !
```

### Inconvénients ❌

#### 1. Contexte Incomplet au Début

```python
# Documenter le Controller SANS connaître les dépendances

def generate_doc_controller():
    # On appelle invoiceService.ventilate()
    # Mais ventilate() n'est pas encore documenté ❌
    # On doit deviner ce que ça fait
```

**Solution** : Lire le code des dépendances pour contexte, mais ne pas les documenter immédiatement.

#### 2. Risque de Duplication

```
InvoiceServiceBase.ventilate()
  → Doc : "Initialise les dates de cut-off puis comptabilise"

initCutOffDates()
  → Doc : "Initialise les dates de cut-off"  ← DUPLICATION

// Répétition d'informations
```

---

## Approche 3 : Hybride par Criticité 🎯 ⭐ **RECOMMANDÉ**

### Principe

Calculer un **score de criticité** pour chaque symbol, puis indexer par ordre décroissant.

### Formule de Criticité

```python
def calculate_criticality(symbol):
    score = 0

    # 1. Point d'entrée (Controller, API)
    if is_entry_point(symbol):
        score += 100

    # 2. Nombre d'appelants (popularité)
    caller_count = get_caller_count(symbol)
    score += caller_count * 5

    # 3. Complexité cyclomatique
    complexity = cyclomatic_complexity(symbol)
    score += complexity * 2

    # 4. Module custom (vs Axelor standard)
    if is_custom_module(symbol):
        score += 50

    # 5. Visibilité
    if is_public_api(symbol):
        score += 30

    # 6. Modifications récentes (git)
    recent_changes = git_changes_last_month(symbol)
    score += recent_changes * 3

    return score
```

### Exemple de Scoring

```python
# InvoiceControllerBase.ventilate()
score = (
    100  # Controller (entry point)
    + 0   # 0 appelants (c'est le top)
    + 10  # Complexité 5
    + 50  # Module custom
    + 30  # Public API
    + 9   # 3 modifications récentes
) = 199

# InvoiceServiceBase.ventilate()
score = (
    0    # Pas un controller
    + 10  # 2 appelants × 5
    + 12  # Complexité 6
    + 50  # Module custom
    + 30  # Public API
    + 6   # 2 modifications
) = 108

# InvoiceLine.getAmount()
score = (
    0    # Pas un entry point
    + 50  # 10 appelants × 5
    + 0   # Complexité 0 (getter)
    + 50  # Module custom
    + 0   # Pas public API
    + 0   # Pas de modif
) = 100

# DateUtils.formatDate()
score = (
    0    # Pas un entry point
    + 25  # 5 appelants × 5
    + 2   # Complexité 1
    + 50  # Module custom
    + 0   # Pas public API
    + 0   # Pas de modif
) = 77
```

### Phases d'Indexation

```python
priority_phases = {
    "Phase 1: Entry Points Critiques": {
        "criteria": "score >= 150",
        "count": "~100-200 symbols",
        "symbols": ["Controllers", "API endpoints", "Main services"],
        "doc_quality": "Complète avec scénarios utilisateur",
        "why": "Comprendre les USE CASES d'abord"
    },

    "Phase 2: Services Métier Hot": {
        "criteria": "score >= 80 AND caller_count >= 2",
        "count": "~500-1000 symbols",
        "symbols": ["InvoiceServiceBase", "LotService", "AuctionService"],
        "doc_quality": "Complète avec workflow et règles métier",
        "why": "Logique réutilisée = documentation utile partout"
    },

    "Phase 3: Implémentation Détaillée": {
        "criteria": "score >= 50",
        "count": "~1000-2000 symbols",
        "symbols": ["VentilateState", "Generators", "Helpers métier"],
        "doc_quality": "Technique détaillée",
        "why": "Détails d'implémentation appelés par Phase 2"
    },

    "Phase 4: Entités et Utilitaires": {
        "criteria": "score >= 20",
        "count": "~5000-7000 symbols",
        "symbols": ["Invoice", "Lot", "DateUtils"],
        "doc_quality": "Template-based (structure + champs)",
        "why": "Structures de données simples"
    },

    "Phase 5: Skip": {
        "criteria": "score < 20",
        "count": "~80000 symbols",
        "symbols": ["Getters/setters", "Generated", "Axelor standard"],
        "doc_quality": "Métadonnées uniquement (pas de doc générée)",
        "why": "Trivial ou hors périmètre"
    }
}
```

### Implémentation

```python
from dataclasses import dataclass
import sqlite3

@dataclass
class SymbolPriority:
    symbol_id: int
    fqn: str
    phase: int
    criticality_score: float
    reason: str

class IntelligentDocumentationOrder:

    def __init__(self, db_path: str):
        self.db = sqlite3.connect(db_path)

    def calculate_order(self):
        priorities = []

        # Phase 1: Controllers
        controllers = self.get_controllers()
        for ctrl in controllers:
            priorities.append(SymbolPriority(
                symbol_id=ctrl['symbol_id'],
                fqn=ctrl['fqn'],
                phase=1,
                criticality_score=100.0,
                reason="Entry point - User scenario"
            ))

        # Phase 2: Hot Services (appelés >= 2 fois)
        hot_services = self.get_most_called_methods(min_calls=2)
        for svc in hot_services:
            priorities.append(SymbolPriority(
                symbol_id=svc['symbol_id'],
                fqn=svc['fqn'],
                phase=2,
                criticality_score=50.0 + (svc['caller_count'] * 10),
                reason=f"Hot method - {svc['caller_count']} callers"
            ))

        # Phase 3: Dependencies de Phase 2
        for hot_service in hot_services:
            deps = self.get_callees(hot_service['symbol_id'])
            for dep in deps:
                if not already_in_priorities(dep, priorities):
                    priorities.append(SymbolPriority(
                        symbol_id=dep['symbol_id'],
                        fqn=dep['fqn'],
                        phase=3,
                        criticality_score=30.0,
                        reason=f"Dependency of {hot_service['fqn']}"
                    ))

        # Phase 4: Entités
        entities = self.get_entities()
        for entity in entities:
            if not already_in_priorities(entity, priorities):
                priorities.append(SymbolPriority(
                    symbol_id=entity['symbol_id'],
                    fqn=entity['fqn'],
                    phase=4,
                    criticality_score=10.0,
                    reason="Data entity"
                ))

        return sorted(priorities, key=lambda p: (p.phase, -p.criticality_score))

    def get_controllers(self):
        return self.db.execute("""
            SELECT si.symbol_id, si.fqn
            FROM symbol_index si
            JOIN nodes n ON si.symbol_id = n.symbol
            WHERE si.fqn LIKE '%Controller%'
              AND n.type = 'class'
              AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
        """).fetchall()

    def get_most_called_methods(self, min_calls: int = 2):
        return self.db.execute("""
            SELECT
                si.symbol_id,
                si.fqn,
                COUNT(e.id) as caller_count
            FROM symbol_index si
            JOIN nodes n ON si.symbol_id = n.symbol
            LEFT JOIN edges e ON e.to_symbol = si.symbol_id AND e.edge_type = 'call'
            WHERE n.type = 'method'
              AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
            GROUP BY si.symbol_id, si.fqn
            HAVING COUNT(e.id) >= ?
            ORDER BY caller_count DESC
        """, (min_calls,)).fetchall()

    def get_callees(self, symbol_id: int):
        return self.db.execute("""
            SELECT DISTINCT si_to.symbol_id, si_to.fqn
            FROM edges e
            JOIN symbol_index si_to ON e.to_symbol = si_to.symbol_id
            WHERE e.from_symbol = ?
              AND e.edge_type = 'call'
              AND (si_to.package LIKE '%open-auction-base%' OR si_to.package LIKE '%vpauto%')
        """, (symbol_id,)).fetchall()

    def get_entities(self):
        return self.db.execute("""
            SELECT si.symbol_id, si.fqn
            FROM symbol_index si
            JOIN nodes n ON si.symbol_id = n.symbol
            WHERE n.type = 'class'
              AND si.fqn LIKE '%.db.%'
              AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
        """).fetchall()
```

### Exemple de Résultat

```
PHASE 1: Entry Points (100 symbols) - Score >= 150
═══════════════════════════════════════════════════
1. InvoiceControllerBase (score: 199)
   → Entry point - Facturation enchères
2. AuctionHeaderController (score: 187)
   → Entry point - Gestion enchères
3. LotController (score: 175)
   → Entry point - Gestion lots

PHASE 2: Hot Services (500 symbols) - Score >= 80, callers >= 2
═══════════════════════════════════════════════════════════════
1. BlockingLotService.block() (score: 100)
   ├─ 5 appelants
   ├─ Appelé par: LotController, BlockingController
   └─ Appelle: updateBlockAttributes(), Lot.setBlocked()

2. InvoiceServiceBase.cancel() (score: 88)
   ├─ 2 appelants
   ├─ Appelé par: InvoiceControllerBase, WorkflowService
   └─ Appelle: releaseAuctionLines(), cancelCountryExit()

PHASE 3: Dependencies (1000 symbols) - Score >= 50
═══════════════════════════════════════════════════
1. releaseAuctionLines() (score: 50)
   └─ Dependency of InvoiceServiceBase.cancel()
2. VentilateStateOpenAuction (score: 48)
   └─ Dependency of InvoiceServiceBase.ventilate()

PHASE 4: Entities (5000 symbols) - Score >= 20
═════════════════════════════════════════════════
1. Invoice (score: 25)
2. Lot (score: 23)
3. InvoiceLine (score: 20)

PHASE 5: Skipped (80000 symbols) - Score < 20
═══════════════════════════════════════════════
- Getters/setters générés
- Code Axelor standard
- Utilitaires triviaux
```

## Résultat Final

### Volume à Indexer

| Phase | Symbols | Documentation | Embeddings | Temps Estimé |
|-------|---------|---------------|------------|--------------|
| **Phase 1** | 100 | Complète (Claude API) | Code + Doc | 30 min |
| **Phase 2** | 500 | Complète (Claude API) | Code + Doc | 2h |
| **Phase 3** | 1,000 | Technique | Code + Doc | 1h |
| **Phase 4** | 5,000 | Template-based | Code only | 30 min |
| **Phase 5** | 83,400 | Métadonnées | None | 10 min |
| **TOTAL** | **90,000** | | | **~4h** |

### Coût

| Phase | Coût Claude API | Coût Embeddings |
|-------|----------------|-----------------|
| **Phase 1** | $0.30 | 0€ (local) |
| **Phase 2** | $1.50 | 0€ (local) |
| **Phase 3** | 0€ (template) | 0€ (local) |
| **Phase 4** | 0€ (template) | 0€ (local) |
| **Phase 5** | 0€ (skip) | 0€ (skip) |
| **TOTAL** | **$1.80** | **0€** |

## Conclusion

**L'approche hybride par criticité est optimale car :**

1. ✅ Vision métier d'abord (Phase 1)
2. ✅ Code réutilisé bien documenté (Phase 2)
3. ✅ Détails techniques en connaissance de cause (Phase 3)
4. ✅ Pas de perte de temps sur le trivial (Phase 5)
5. ✅ Coût minimal (~$2 au lieu de $30)
6. ✅ Temps raisonnable (~4h au lieu de plusieurs jours)

**Résultat** : 6,600 symbols bien documentés au lieu de 90,000 symbols médiocrement documentés.
