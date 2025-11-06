# Intégration du Champ Visibility

**Date**: 2025-11-04
**Version**: 1.0

---

## Vue d'Ensemble

Le champ `visibility` a été ajouté à la table `nodes` de la base `.callgraph.db` pour améliorer la priorisation des symbols lors de l'indexation.

### Valeurs Possibles

| Visibility | Description | % dans la base |
|------------|-------------|----------------|
| **public** | API publique exposée | 88.4% |
| **protected** | Méthodes d'héritage | 5.1% |
| **private** | Implémentation interne | 4.9% |
| **package** | Package-private | 1.6% |

---

## Impact sur la Formule de Criticité

### Ancienne Formule

```
score = (100 si entry_point) +
        (caller_count × 5) +
        (50 si custom_module) +
        (30 si public_api)
```

### Nouvelle Formule

```
score = (100 si entry_point) +
        (caller_count × 5) +
        (50 si custom_module) +
        (30 si public_api) +
        (30 si visibility='public') +
        (15 si visibility='protected')
```

### Bonus Visibility

| Visibility | Bonus | Justification |
|------------|-------|---------------|
| **public** | +30 points | API exposée, priorité maximale |
| **protected** | +15 points | Héritage, priorité moyenne |
| **private** | 0 point | Implémentation interne |
| **package** | 0 point | Package-private |

---

## Exemples d'Impact

### Exemple 1: Controller Public

```
InvoiceController (class, public)
- Entry point: +100
- Callers: 0 × 5 = 0
- Custom module: +50
- Public API (heuristique): +30
- Visibility public: +30
= 210 points
```

**Avant** : 180 points
**Après** : 210 points (+30)

### Exemple 2: Service Public avec Appelants

```
InvoiceService.cancel(Invoice) (method, public)
- Entry point: 0
- Callers: 12 × 5 = 60
- Custom module: +50
- Public API: +30
- Visibility public: +30
= 170 points
```

**Avant** : 140 points
**Après** : 170 points (+30)

### Exemple 3: Méthode Protected

```
BaseService.computeTotal() (method, protected)
- Entry point: 0
- Callers: 5 × 5 = 25
- Custom module: +50
- Public API: +30
- Visibility protected: +15
= 120 points
```

**Avant** : 105 points
**Après** : 120 points (+15)

### Exemple 4: Méthode Private

```
HelperService.formatData() (method, private)
- Entry point: 0
- Callers: 3 × 5 = 15
- Custom module: +50
- Public API: 0
- Visibility private: +0
= 65 points
```

**Avant** : 65 points
**Après** : 65 points (inchangé)

---

## Modifications des Modules

### 1. `mcp_sqlite_accessor.py`

**Nouvelles fonctionnalités** :

- Ajout du champ `visibility` dans toutes les requêtes SELECT
- Nouveau paramètre `visibility_filter` dans :
  - `get_custom_symbols_query()`
  - `get_hot_methods_query()`
- Nouvelle méthode `get_visibility_statistics_query()`
- Mise à jour de `get_symbols_with_criticality_query()` avec bonus visibility

**Exemple d'utilisation** :

```python
from mcp_semantic_search.mcp_sqlite_accessor import MCPSQLiteAccessor

accessor = MCPSQLiteAccessor()

# Récupérer uniquement les méthodes publiques
query = accessor.get_custom_symbols_query(
    limit=100,
    visibility_filter='public'
)

# Statistiques par visibility
query = accessor.get_visibility_statistics_query()
```

### 2. `criticality_calculator.py`

**Modifications** :

- Ajout du champ `visibility` dans `SymbolCriticality` dataclass
- Nouvelles constantes :
  - `WEIGHT_VISIBILITY_PUBLIC = 30`
  - `WEIGHT_VISIBILITY_PROTECTED = 15`
- Mise à jour de `calculate_score()` avec bonus visibility
- Mise à jour de `is_public_api()` pour utiliser visibility si disponible

**Exemple d'utilisation** :

```python
from mcp_semantic_search.criticality_calculator import CriticalityCalculator

symbol_data = {
    'fqn': 'com.axelor.apps.Invoice.cancel()',
    'type': 'method',
    'package': 'open-auction-base-8.2.9',
    'caller_count': 12,
    'visibility': 'public'  # Nouveau champ
}

calc = CriticalityCalculator()
symbol = calc.create_symbol_criticality(symbol_data)

print(f"Score: {symbol.criticality_score}")
# Score: 170 (60 callers + 50 custom + 30 api + 30 visibility)
```

---

## Stratégie d'Indexation Révisée

### Phase 1: Entry Points Critiques (score ≥ 150)

**Avant** : ~50-80 Controllers (score 180)
**Après** : ~50-80 Controllers (score 210)

**Impact** : Bonus +30 pour tous les Controllers publics

### Phase 2: Hot Services (score ≥ 80, callers ≥ 2)

**Avant** : ~200-500 Services
**Après** : ~200-500 Services + méthodes publiques très appelées

**Impact** :
- Services publics : +30 points
- Méthodes protected hot : +15 points
- Plus de méthodes publiques atteignent le seuil de 80

### Phase 3: Dependencies (score ≥ 50)

**Avant** : ~1,000-2,000 symbols
**Après** : ~1,200-2,500 symbols

**Impact** : Méthodes publiques moins appelées remontent en Phase 3

### Phase 4-5: Entities et Skip

**Impact** : Méthodes private restent en Phase 4-5 (pas de bonus)

---

## Filtrage par Visibility

### Cas d'Usage 1: Indexer Uniquement l'API Publique

```sql
-- Méthodes publiques seulement
WHERE n.visibility = 'public'
  AND n.type = 'method'
```

**Avantage** : Focus sur l'API exposée, réduction de ~12% du volume

### Cas d'Usage 2: Exclure les Méthodes Private

```sql
-- Exclure private
WHERE n.visibility IN ('public', 'protected', 'package')
```

**Avantage** : Réduction de ~5% du volume, focus sur l'API utilisable

### Cas d'Usage 3: Prioriser Public et Protected

```sql
-- Trier par visibility
ORDER BY
  CASE
    WHEN n.visibility = 'public' THEN 1
    WHEN n.visibility = 'protected' THEN 2
    WHEN n.visibility = 'package' THEN 3
    ELSE 4
  END,
  criticality_score DESC
```

---

## Requêtes SQL Utiles

### Statistiques par Visibility (Custom Modules)

```sql
SELECT
    n.visibility,
    n.type,
    COUNT(*) as count
FROM nodes n
JOIN symbol_index si ON n.fqn = si.fqn
WHERE (si.package LIKE '%open-auction-base%'
       OR si.package LIKE '%vpauto%')
  AND n.visibility IS NOT NULL
GROUP BY n.visibility, n.type
ORDER BY n.visibility, n.type
```

**Résultat** :

| Visibility | Type | Count |
|------------|------|-------|
| package | class | 55 |
| package | method | 170 |
| private | method | 1,143 |
| protected | method | 565 |
| public | class | 1,256 |
| public | method | 21,418 |

### Top 10 Méthodes Publiques par Score

```sql
SELECT
    si.fqn,
    n.visibility,
    (SELECT COUNT(*) FROM edges e
     WHERE e.to_fqn = si.fqn AND e.edge_type = 'call') as caller_count,
    ((SELECT COUNT(*) FROM edges e
      WHERE e.to_fqn = si.fqn AND e.edge_type = 'call') * 5) + 80 as score
FROM symbol_index si
JOIN nodes n ON si.fqn = n.fqn
WHERE (si.package LIKE '%open-auction-base%'
       OR si.package LIKE '%vpauto%')
  AND n.type = 'method'
  AND n.visibility = 'public'
ORDER BY score DESC
LIMIT 10
```

---

## Compatibilité

### Rétrocompatibilité

Le champ `visibility` est **optionnel** dans toutes les méthodes :

```python
# Fonctionne avec ou sans visibility
symbol_data = {
    'fqn': 'com.axelor.Invoice',
    'type': 'class',
    'package': 'open-auction-base',
    'caller_count': 0
    # visibility: optionnel
}
```

Si `visibility` est `None`, la formule utilise l'heuristique basée sur le FQN (Controller, Service, etc.)

### Migration

Aucune migration nécessaire. Les anciens codes continuent de fonctionner sans modification.

---

## Bénéfices

### 1. Priorisation Plus Fine

- **Controllers publics** : +30 points → Priorité absolue
- **Services publics** : +30 points → Documentation détaillée
- **Méthodes protected** : +15 points → Documentation pour héritage
- **Méthodes private** : 0 point → Skip ou documentation minimale

### 2. Filtrage Intelligent

- Exclure les méthodes private de l'indexation → **-5% volume**
- Concentrer sur l'API publique → **Focus sur 88% du code utilisable**

### 3. Meilleure Cohérence

- Avant : Heuristique basée sur FQN (approximatif)
- Après : Visibility réelle du code (précis)

---

## Prochaines Étapes

- [ ] Tester l'indexation complète avec visibility
- [ ] Analyser l'impact sur la répartition des phases
- [ ] Ajuster les seuils de criticité si nécessaire
- [ ] Documenter les patterns de visibility par type de symbol

---

**Maintenu par** : Claude Code
**Dernière mise à jour** : 2025-11-04
