# Analyse de Criticité - Symbols Custom

**Date**: 2025-11-03
**Base de données**: `.callgraph.db` (Bricklead Enchères)
**Packages analysés**: `open-auction-base-8.2.9`, `vpauto-8.2.9`

---

## Vue d'Ensemble

### Statistiques Globales

- **Total symbols**: 90,462
- **Symbols custom**: 14,221 (15.7%)
  - open-auction-base: 9,900 (738 classes, 9,162 méthodes)
  - vpauto: 4,321 (359 classes, 3,962 méthodes)
- **Total appels (edges)**: 228,403

---

## Formule de Criticité

```
score = (100 si entry_point) +
        (caller_count × 5) +
        (50 si custom_module) +
        (30 si public_api)
```

### Facteurs de Criticité

| Facteur | Points | Description |
|---------|--------|-------------|
| **Entry Point** | 100 | Classes Controller |
| **Caller Count** | × 5 | Nombre d'appelants |
| **Custom Module** | 50 | Package custom |
| **Public API** | 30 | Service, Controller, Repository, Manager, Factory |

---

## Phases d'Indexation

| Phase | Seuil | Description | Doc Quality |
|-------|-------|-------------|-------------|
| **Phase 1** | score ≥ 150 | Entry Points Critiques | Claude API (complète) |
| **Phase 2** | score ≥ 80 ET callers ≥ 2 | Hot Services | Claude API (complète) |
| **Phase 3** | score ≥ 50 | Dependencies | Template (technique) |
| **Phase 4** | score ≥ 20 | Entities | Template (structure) |
| **Phase 5** | score < 20 | Skip | Métadonnées seulement |

---

## Résultats de l'Analyse

### Phase 1: Entry Points Critiques (score ≥ 150)

**Critères**:
- score ≥ 150
- Typiquement: Classes Controller

**Caractéristiques**:
- Score de base pour Controller: 100 (entry) + 50 (custom) + 30 (public) = **180**
- Les Controllers ont généralement 0 appelants (points d'entrée)

**Exemples identifiés**:

| Symbol | Type | Score | Callers | Package |
|--------|------|-------|---------|---------|
| `AccountController` | class | 180 | 0 | open-auction-base |
| `AuctionHeaderController` | class | 180 | 0 | open-auction-base |
| `AuctionLineController` | class | 180 | 0 | open-auction-base |
| `InvoiceController` | class | 180 | 0 | open-auction-base |
| `LotController` | class | 180 | 0 | open-auction-base |
| `MissionHeaderController` | class | 180 | 0 | open-auction-base |
| `PartnerController` | class | 180 | 0 | open-auction-base |
| `StockMoveController` | class | 180 | 0 | open-auction-base |

**Nombre estimé**: ~50-80 Controllers

**Note importante**: Les méthodes très appelées (comme les getters) peuvent aussi atteindre ce seuil :
- `Lot.getId()`: 1,155 points (215 appelants × 5 + 80 = 1,155) ⚠️

---

### Phase 2: Hot Services (score ≥ 80, callers ≥ 2)

**Critères**:
- score ≥ 80
- **ET** caller_count ≥ 2 (au moins 2 appelants)

**Caractéristiques**:
- Services métier réutilisés
- Score de base pour Service: 0 + 50 (custom) + 30 (public) = **80**
- Besoin d'au moins 2 appelants pour qualifier

**Exemples potentiels**:

| Symbol | Type | Score Estimé | Callers | Package |
|--------|------|--------------|---------|---------|
| `InvoiceServiceBase` | class | 90+ | 2+ | open-auction-base |
| `LotService` | class | 90+ | 2+ | open-auction-base |
| `AuctionHeaderService` | class | 90+ | 2+ | open-auction-base |
| `BlockingLotService` | class | 90+ | 2+ | open-auction-base |

**Méthodes hot détectées** (mais ce sont des getters, pas des services métier):

| Symbol | Type | Score | Callers |
|--------|------|-------|---------|
| `Lot.getId()` | method | 1,155 | 215 |
| `AuctionLine.getLot()` | method | 1,120 | 208 |
| `Lot.getAuctionLine()` | method | 1,020 | 188 |
| `Lot.getMissionHeader()` | method | 825 | 149 |
| `Lot.getNo()` | method | 735 | 131 |

**Nombre estimé**: ~200-500 symbols (services + méthodes hot)

---

### Phase 3: Dependencies (score ≥ 50)

**Critères**:
- score ≥ 50
- Typiquement: Helpers, Utilities, Factories

**Caractéristiques**:
- Score de base pour custom non-API: 50
- Dépendances appelées par Phase 2

**Exemples**:
- Factories (VentilateFactory, InvoiceFactory)
- Generators (SequenceGenerator)
- Helpers métier

**Nombre estimé**: ~1,000-2,000 symbols

---

### Phase 4: Entities (score ≥ 20)

**Critères**:
- score ≥ 20
- Typiquement: Entities JPA (classes dans `.db.`)

**Caractéristiques**:
- Classes de données
- Getters/setters générés
- Peu de logique métier

**Exemples identifiés**:
- `Lot` (entity)
- `Invoice` (entity)
- `AuctionHeader` (entity)
- `AuctionLine` (entity)
- `Partner` (entity)

**Nombre estimé**: ~5,000-7,000 symbols

---

### Phase 5: Skip (score < 20)

**Critères**:
- score < 20
- Typiquement: Code Axelor standard, getters triviaux

**Caractéristiques**:
- Pas custom module (-50 points)
- Peu d'appelants
- Code généré

**Nombre estimé**: ~80,000 symbols (majorité)

---

## Observations Importantes

### 1. ⚠️ Getters Dominent les Scores

Les getters très utilisés ont des scores extrêmement élevés :

```
Lot.getId() : 215 appelants × 5 = 1,075 points + 80 base = 1,155 points
```

**Problème** : Ces getters ne sont pas des "entry points" critiques mais ont des scores plus élevés que les Controllers !

**Solutions possibles** :
1. **Filtrer les getters** : Exclure les méthodes `get*()` et `set*()` de Phase 1
2. **Ajuster la formule** : Plafonner le poids des appelants
3. **Détecter les patterns** : Identifier automatiquement les getters/setters

### 2. Controllers sont les Vrais Entry Points

Tous les Controllers ont :
- Score de base: 180
- 0 appelants (normal pour des entry points)
- Doivent être en Phase 1

**Nombre de Controllers détectés** : ~50-80 classes

### 3. Services Métier à Identifier

Les services métier (Phase 2) ont besoin d'être distingués des getters.

**Critères améliorés pour Phase 2** :
- score ≥ 80
- caller_count ≥ 2
- **ET** FQN contient "Service" (pas un getter)

---

## Formule de Criticité Améliorée

### Proposition de Révision

```python
def calculate_score_v2(symbol_data):
    score = 0
    fqn = symbol_data['fqn']
    symbol_type = symbol_data['type']
    caller_count = symbol_data['caller_count']

    # Entry point
    if is_entry_point(fqn, symbol_type):
        score += 100

    # Popularité avec plafond pour getters
    if is_getter_or_setter(fqn):
        # Plafonner à 50 points max pour getters
        score += min(caller_count * 2, 50)
    else:
        score += caller_count * 5

    # Module custom
    if is_custom_module(package):
        score += 50

    # Public API
    if is_public_api(fqn, symbol_type):
        score += 30

    return score

def is_getter_or_setter(fqn: str) -> bool:
    """Détecte les getters/setters"""
    method_name = fqn.split('.')[-1].split('(')[0]
    return (method_name.startswith('get') or
            method_name.startswith('set') or
            method_name.startswith('is'))
```

### Scores Révisés avec Formule v2

| Symbol | Type | Score v1 | Score v2 | Changement |
|--------|------|----------|----------|------------|
| `InvoiceController` | class | 180 | 180 | ✅ Inchangé |
| `Lot.getId()` | getter | 1,155 | 130 | ⬇️ -1,025 |
| `InvoiceService.cancel()` | method | 90 | 90 | ✅ Inchangé |

---

## Répartition Estimée par Phase (avec formule améliorée)

| Phase | Nom | Count Estimé | % |
|-------|-----|--------------|---|
| **1** | Entry Points | 50-80 | <1% |
| **2** | Hot Services | 200-500 | 2-4% |
| **3** | Dependencies | 1,000-2,000 | 7-14% |
| **4** | Entities | 5,000-7,000 | 35-49% |
| **5** | Skip | 6,000-8,000 | 42-56% |
| **TOTAL** | | **14,221** | **100%** |

---

## Prochaines Étapes

### 1. Validation de la Formule

- [ ] Récupérer la liste complète des symbols avec caller_count
- [ ] Appliquer la formule améliorée (v2)
- [ ] Valider la répartition par phase

### 2. Requêtes SQL Optimisées

```sql
-- Phase 1: Entry Points (Controllers)
SELECT * FROM symbols
WHERE fqn LIKE '%Controller%'
  AND type = 'class'
  AND package IN ('open-auction-base-8.2.9', 'vpauto-8.2.9')

-- Phase 2: Hot Services (non-getters, ≥2 appelants)
SELECT * FROM symbols
WHERE fqn LIKE '%Service%'
  AND type = 'class'
  AND caller_count >= 2
  AND package IN ('open-auction-base-8.2.9', 'vpauto-8.2.9')
```

### 3. Génération de la Liste d'Indexation

- [ ] Créer un fichier JSON avec tous les symbols par phase
- [ ] Prioriser l'ordre d'indexation au sein de chaque phase
- [ ] Générer les statistiques finales

### 4. Documentation des Symbols Critiques

- [ ] Identifier les top 10-20 symbols les plus critiques
- [ ] Préparer les contextes pour génération de documentation
- [ ] Planifier la génération de documentation (Claude API vs template)

---

## Conclusions

1. **14,221 symbols custom** à analyser
2. **~50-80 Controllers** identifiés (Phase 1)
3. **Formule de criticité** à ajuster pour les getters
4. **Approche hybride** validée : entry points d'abord, puis hot services

**Recommandation** : Utiliser la formule v2 (améliorée) pour éviter que les getters ne dominent l'indexation.

---

## Annexes

### A. Liste des Controllers Détectés (extrait)

```
com.axelor.apps.openauctionbase.controller.AccountController
com.axelor.apps.openauctionbase.controller.AuctionHeaderController
com.axelor.apps.openauctionbase.controller.AuctionLineController
com.axelor.apps.openauctionbase.controller.BlockingLotController
com.axelor.apps.openauctionbase.controller.CountryExitController
com.axelor.apps.openauctionbase.controller.InvoiceController
com.axelor.apps.openauctionbase.controller.LotController
com.axelor.apps.openauctionbase.controller.MissionHeaderController
com.axelor.apps.openauctionbase.controller.PartnerController
com.axelor.apps.openauctionbase.controller.StockMoveController
... (40+ autres)
```

### B. Top 20 Méthodes par Nombre d'Appelants

| Rank | FQN | Callers | Type |
|------|-----|---------|------|
| 1 | `Lot.getId()` | 215 | getter |
| 2 | `AuctionLine.getLot()` | 208 | getter |
| 3 | `Lot.getAuctionLine()` | 188 | getter |
| 4 | `Lot.getMissionHeader()` | 149 | getter |
| 5 | `Lot.getNo()` | 131 | getter |
| 6 | `Lot.getLotValueEntry()` | 129 | getter |
| 7 | `AuctionLine.getAuctionHeader()` | 113 | getter |
| 8 | `Lot.getVendorNo()` | 113 | getter |
| 9 | `Lot.getAuctionHeader()` | 93 | getter |
| 10 | `AuctionHeader.getId()` | 91 | getter |
| ... | ... | ... | ... |

**Observation** : Top 20 sont tous des getters d'entités !

---

**Document généré par**: mcp-semantic-search
**Module**: criticality_calculator.py
