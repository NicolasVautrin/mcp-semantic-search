# Criticité des Méthodes - Guide Complet

**Date**: 2025-11-03
**Version**: 2.0 - Pondérations Différenciées

---

## 📖 Concept

La **criticité des méthodes avec bonus entités pondérés** permet de prioriser les méthodes à documenter en combinant :

1. **Score de Base** : Type de méthode (Controller, Service, Repository, etc.)
2. **Score des Appelants** : Nombre d'appels × 5 points
3. **Bonus Entités Pondérés** : Bonus différencié selon le type d'utilisation
   - **Constructor calls (création)** : poids **0.10** (le plus important)
   - **Arguments (manipulation)** : poids **0.05** (intermédiaire)
   - **Return type (lecture)** : poids **0.02** (le moins important)

---

## 🎯 Objectif

**Problème** : Comment distinguer les méthodes qui **CRÉENT** des entités (logique métier complexe) des méthodes qui les **LISENT** (simple extraction DB) ?

### Distinction Création vs Lecture

**Factory Method (CRÉATION)** :
```java
public Invoice createInvoice(Lot lot, Partner partner) {
    Invoice invoice = new Invoice();  // ← CRÉATION (poids 0.10)
    invoice.setLot(lot);
    invoice.setPartner(partner);
    // logique métier complexe
    return invoice;
}
```

**Repository Method (LECTURE)** :
```java
public Lot findLotById(Long id) {
    return lotRepository.find(id);  // ← LECTURE DB (poids 0.02)
}
```

### Exemple Complet

**Avec pondérations différenciées** :
- Base : 80 (Service)
- Callers : 12 × 5 = 60
- **Constructor bonus** : new AuctionLine() → 554 × **0.10** = **55.4**
- **Argument bonus** : Lot (arg) → 1000 × **0.05** = **50.0**
- **Return bonus** : Invoice (return) → 11 × **0.02** = **0** (< seuil 500)
- **Total : 245.4 points** → Phase 2 (documentation détaillée)

**Conclusion** : Les méthodes qui **créent** des entités critiques sont **5× plus valorisées** (0.10 vs 0.02) que celles qui les retournent simplement.

---

## ⚙️ Configuration

### Poids des Bonus Entités (Différenciés)

```python
CONSTRUCTOR_CALL_BONUS_WEIGHT = 0.10  # Création (le plus important)
ARGUMENT_BONUS_WEIGHT = 0.05  # Manipulation (intermédiaire)
RETURN_BONUS_WEIGHT = 0.02  # Lecture (le moins important)
```

**Justification** :
- **Constructor calls (0.10)** : Création = logique métier complexe → poids doublé
- **Arguments (0.05)** : Manipulation active des données → poids intermédiaire (inchangé)
- **Return type (0.02)** : Simple lecture/extraction → poids réduit de moitié

**Impact des pondérations** :
| Type | Entité 1000/1000 | Entité 500/1000 | Ratio |
|------|------------------|-----------------|-------|
| Constructor | **+100 points** | **+50 points** | **5×** |
| Argument | +50 points | +25 points | 2.5× |
| Return | +20 points | +10 points | 1× |

### Seuil de Criticité des Entités

```python
ENTITY_CRITICAL_THRESHOLD = 500  # Score normalisé >= 500/1000
```

**Justification** :
- Seules les entités avec score >= 500 contribuent au bonus
- Évite de donner un bonus pour des entités peu importantes
- Score 500 = entités critiques ou très critiques

**Échelle de criticité des entités** :
- 900-1000 : Critique Maximum
- 700-899 : Très Critique
- 500-699 : Critique Élevé ✅ **CONTRIBUE AU BONUS**
- 300-499 : Critique Moyen ❌ **PAS DE BONUS**
- 100-299 : Critique Bas
- 1-99 : Critique Minimal

---

## 📊 Formule de Calcul

### Score Total d'une Méthode

```
total_score = base_score + caller_score + constructor_bonus + argument_bonus + return_bonus

où:
  base_score = score selon le type (Controller, Service, etc.)
  caller_score = nombre_appelants × 5

  constructor_bonus = Σ (entity_score × 0.10) pour entités créées (new X())
  argument_bonus = Σ (entity_score × 0.05) pour entités en arguments
  return_bonus = Σ (entity_score × 0.02) pour entités retournées

  (uniquement entités avec score >= 500)
```

### Calcul des Bonus Entités (Pondérés)

Pour chaque méthode :

1. **Collecter les entités manipulées** :
   - **Constructor calls** : détecté via edges `edge_type='call' AND kind='new'`
   - **Types des arguments** : via edges `edge_type='member_of' AND kind='argument'`
   - **Type de retour** : via edges `edge_type='member_of' AND kind='return'`

2. **Filtrer les entités critiques** :
   - Garder uniquement celles avec `normalized_score >= 500`

3. **Calculer les bonus** :
   - **Constructor calls** : `bonus = score × 0.10` (création)
   - **Arguments** : `bonus = score × 0.05` (manipulation)
   - **Return type** : `bonus = score × 0.02` (lecture)
   - **Bonus total** = somme des 3 bonus

---

## 🔍 Exemples Détaillés

### Exemple 1 : Service avec Entités Critiques

```java
public Invoice createInvoice(Lot lot, Partner partner) {
    // ...
}
```

**Calcul** :
```
Base score : 80 (Service public)
Caller count : 12
Caller score : 12 × 5 = 60

Entités manipulées :
- Lot (argument) : score 1000/1000 → bonus = 1000 × 0.05 = 50
- Partner (argument) : score 435/1000 → pas de bonus (435 < 500)
- Invoice (return) : score 11/1000 → pas de bonus (11 < 500)

Entity bonus : 50
TOTAL : 80 + 60 + 50 = 190 points
```

**Interprétation** : Le bonus de +50 fait passer la méthode de 140 à 190 points.

### Exemple 2 : Controller avec Entité Critique

```java
public void validateAuctionLine(AuctionLine auctionLine) {
    // ...
}
```

**Calcul** :
```
Base score : 180 (Controller)
Caller count : 8
Caller score : 8 × 5 = 40

Entités manipulées :
- AuctionLine (argument) : score 554/1000 → bonus = 554 × 0.05 = 27.7

Entity bonus : 27.7
TOTAL : 180 + 40 + 27.7 = 247.7 points
```

### Exemple 3 : Service sans Entité Critique

```java
public void updateLocation(StockLocation location) {
    // ...
}
```

**Calcul** :
```
Base score : 80 (Service)
Caller count : 5
Caller score : 5 × 5 = 25

Entités manipulées :
- StockLocation (argument) : score 32/1000 → pas de bonus (32 < 500)

Entity bonus : 0
TOTAL : 80 + 25 + 0 = 105 points
```

**Interprétation** : Pas de bonus car `StockLocation` a un score trop faible (32 < 500).

### Exemple 4 : Méthode avec Multiples Entités Critiques

```java
public void createMissionFromAuction(AuctionLine line, MissionHeader mission) {
    // ...
}
```

**Calcul** :
```
Base score : 180 (Controller)
Caller count : 3
Caller score : 3 × 5 = 15

Entités manipulées :
- AuctionLine (argument) : score 554/1000 → bonus = 554 × 0.05 = 27.7
- MissionHeader (argument) : score 277/1000 → pas de bonus (277 < 500)

Entity bonus : 27.7
TOTAL : 180 + 15 + 27.7 = 222.7 points
```

---

## 🎨 Stratégie de Priorisation

### Phase 1 : Méthodes Critiques (Score ≥ 300)

**Documentation** : Complète avec Claude API

**Contenu** :
- Description détaillée
- Tous les paramètres
- Valeur de retour
- Exceptions possibles
- Exemples d'utilisation
- Impact métier

### Phase 2 : Méthodes Importantes (200 ≤ Score < 300)

**Documentation** : Standard avec Claude API

**Contenu** :
- Description de la méthode
- Paramètres principaux
- Valeur de retour
- Usage basique

### Phase 3 : Méthodes Secondaires (100 ≤ Score < 200)

**Documentation** : Template technique

**Contenu** :
- Description courte
- Signature de la méthode
- Usage simple

### Phase 4 : Méthodes Auxiliaires (Score < 100)

**Documentation** : Structure seulement

**Contenu** :
- Nom et package
- Signature
- Lien vers fichier source

---

## 🔧 Utilisation Programmatique

### Créer le Calculateur

```python
from mcp_semantic_search.method_criticality import (
    MethodCriticalityCalculator
)

# Scores normalisés des entités (issus de transitive_criticality)
entity_scores = {
    'com.axelor.apps.openauction.db.Lot': 1000,
    'com.axelor.apps.openauction.db.AuctionLine': 554,
    'com.axelor.apps.base.db.Partner': 435,
    # ...
}

# Créer le calculateur
calc = MethodCriticalityCalculator(entity_scores)
```

### Calculer la Criticité d'une Méthode

```python
method = calc.calculate_method_criticality(
    method_fqn='com.axelor.apps.vpauto.service.InvoiceService.createInvoice(Lot, Partner)',
    base_score=80,  # Service public
    caller_count=12,
    argument_types=[
        'com.axelor.apps.openauction.db.Lot',
        'com.axelor.apps.base.db.Partner'
    ],
    return_type='com.axelor.apps.account.db.Invoice',
    symbol_id=45123
)

print(f"Total score: {method.total_score:.1f}")
print(f"  Base: {method.base_score:.0f}")
print(f"  Callers: {method.caller_score:.0f} ({method.caller_count} callers)")
print(f"  Entity bonus: {method.entity_bonus:.1f}")
```

### Générer un Rapport

```python
from mcp_semantic_search.method_criticality import (
    format_method_criticality_report
)

methods = [method1, method2, method3, ...]

report = format_method_criticality_report(methods, top_n=20)
print(report)
```

### Obtenir les Détails du Bonus

```python
details = calc.get_entity_bonus_details(method)
print(details)

# Output:
# Entites critiques manipulees (1):
#   - Lot: score 1000/1000 -> +50.0 bonus
# Bonus total: +50.0 points
```

---

## 📝 Requêtes SQL MCP

### Récupérer les Méthodes avec Nombre d'Appelants

```python
from mcp_semantic_search.method_criticality import (
    get_methods_with_types_query
)

query = get_methods_with_types_query()
# Utiliser avec: mcp__sqlite_db__read_query(query=query)
```

**Requête SQL** :
```sql
SELECT DISTINCT
    si.symbol_id,
    si.fqn as method_fqn,
    si.package,
    n.type as node_type,
    COUNT(DISTINCT e_calls.id) as caller_count
FROM symbol_index si
JOIN nodes n ON si.symbol_id = n.symbol
LEFT JOIN edges e_calls ON e_calls.to_symbol = si.symbol_id
                        AND e_calls.edge_type = 'call'
WHERE n.type = 'method'
  AND (si.package LIKE '%open-auction-base%'
       OR si.package LIKE '%vpauto%')
GROUP BY si.symbol_id, si.fqn, si.package, n.type
ORDER BY caller_count DESC
```

### Récupérer les Types d'Arguments d'une Méthode

```python
from mcp_semantic_search.method_criticality import (
    get_method_argument_types_query
)

query = get_method_argument_types_query(method_symbol_id=12345)
# Utiliser avec: mcp__sqlite_db__read_query(query=query)
```

**Requête SQL** :
```sql
SELECT
    si_arg.fqn as argument_type,
    e.kind
FROM edges e
JOIN symbol_index si_arg ON e.from_symbol = si_arg.symbol_id
WHERE e.to_symbol = {method_symbol_id}
  AND e.edge_type = 'member_of'
  AND e.kind = 'argument'
ORDER BY si_arg.fqn
```

### Récupérer le Type de Retour d'une Méthode

```python
from mcp_semantic_search.method_criticality import (
    get_method_return_type_query
)

query = get_method_return_type_query(method_symbol_id=12345)
# Utiliser avec: mcp__sqlite_db__read_query(query=query)
```

**Requête SQL** :
```sql
SELECT
    si_ret.fqn as return_type
FROM edges e
JOIN symbol_index si_ret ON e.from_symbol = si_ret.symbol_id
WHERE e.to_symbol = {method_symbol_id}
  AND e.edge_type = 'member_of'
  AND e.kind = 'return'
LIMIT 1
```

---

## 📈 Analyse Comparative

### Impact du Bonus Entités sur le Classement

**Top méthodes SANS bonus** :
```
1. calculateTotal() - 330 points (80 base + 250 callers)
2. findLotsByAuction() - 155 points (30 base + 125 callers)
3. validateAuctionLine() - 220 points (180 base + 40 callers)
4. createInvoice() - 140 points (80 base + 60 callers)
```

**Top méthodes AVEC bonus** :
```
1. calculateTotal() - 330 points (pas de bonus)
2. validateAuctionLine() - 247.7 points (+27.7 bonus)
3. createMissionFromAuction() - 222.7 points (+27.7 bonus)
4. findLotsByAuction() - 205 points (+50 bonus)
5. createInvoice() - 190 points (+50 bonus)
```

**Observation** :
- Les méthodes manipulant des entités critiques remontent dans le classement
- Le bonus ne domine pas le score (reste un complément)
- Les méthodes "hot" sans entités restent en tête

---

## 🎯 Cas d'Usage

### Cas 1 : Priorisation de Documentation des Méthodes

**Objectif** : Identifier les méthodes à documenter en priorité

**Solution** :
1. Calculer la criticité de toutes les méthodes
2. Trier par `total_score` décroissant
3. Documenter d'abord les méthodes avec score ≥ 300

**Bénéfice** : Focus sur les méthodes importantes ET manipulant des données critiques

### Cas 2 : Détection de Méthodes Sous-Documentées

**Objectif** : Trouver des méthodes critiques mais peu appelées

**Solution** :
1. Filtrer les méthodes avec `caller_count < 10`
2. Filtrer celles avec `entity_bonus > 0`
3. Trier par `entity_bonus` décroissant

**Bénéfice** : Découvrir des méthodes peu utilisées mais manipulant des entités critiques

### Cas 3 : Analyse d'Impact de Modification d'Entité

**Objectif** : Évaluer l'impact de modifier une entité sur les méthodes

**Solution** :
1. Récupérer toutes les méthodes manipulant l'entité
2. Calculer leur criticité
3. Lister par ordre de criticité décroissant

**Bénéfice** : Comprendre quelles méthodes seront les plus impactées

---

## 📚 Références

- **Module** : `src/mcp_semantic_search/method_criticality.py`
- **Script Demo** : `scripts/demo_method_criticality.py`
- **Transitive Criticality** : `docs/TRANSITIVE_CRITICALITY.md`
- **MCP SQLite Guide** : `docs/HOWTO_MCP_SQLITE.md`
- **Workflow** : `docs/WORKFLOW.md`

---

**Maintenu par** : Claude Code
**Dernière mise à jour** : 2025-11-03
