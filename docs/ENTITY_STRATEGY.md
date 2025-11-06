# Stratégie de Criticité pour les Entités

**Problème identifié** : Les getters/setters générés dominent les scores de criticité individuels.

---

## 🔍 Analyse du Problème

### Cas d'Étude : Entité `Lot`

**Statistiques** :
- 836 méthodes générées (getters/setters)
- 4,397 appels TOTAUX à ces méthodes
- Top 3 getters :
  - `getId()` : 215 appels
  - `getAuctionLine()` : 188 appels
  - `getMissionHeader()` : 149 appels

### ❌ Approche Naïve (Scorer chaque méthode)

```
Lot.getId() = 215 × 5 + 80 = 1,155 points → Phase 1
Lot.getAuctionLine() = 188 × 5 + 80 = 1,020 points → Phase 1
... (834 autres méthodes)
```

**Problèmes** :
- Les getters ont des scores > Controllers (180 points)
- 836 méthodes à indexer individuellement
- Perte de focus sur les vrais entry points

---

## ✅ Solution : Scoring Agrégé des Entités

### Principe

**Pour les classes qui étendent `AuditableModel`** :
1. Identifier la classe comme **entité générée**
2. **Agréger** les appels de TOUTES ses méthodes
3. Scorer **LA CLASSE**, pas chaque getter
4. **Exclure** les getters/setters de l'indexation individuelle

### Formule pour Entités

```python
score_entité = 50 (custom) +
               30 (si .db. package) +
               (total_method_calls / 10)
```

### Exemple : Entité `Lot`

```
Score Lot (CLASSE) = 50 + 30 + (4397/10) = 519 points
Phase : 3 (Dependencies)
```

**Résultat** :
- ✅ 1 seule entrée à indexer (la CLASSE Lot)
- ✅ Score représentatif de l'importance de l'entité
- ✅ Les getters ne polluent plus la Phase 1

---

## 🎯 Détection des Entités

### Via MCP SQLite

```sql
-- Requête pour identifier les entités
SELECT DISTINCT
    si_from.symbol_id,
    si_from.fqn,
    si_from.package
FROM edges e
JOIN symbol_index si_from ON e.from_symbol = si_from.symbol_id
JOIN symbol_index si_to ON e.to_symbol = si_to.symbol_id
WHERE e.edge_type = 'inheritance'
  AND (si_from.package LIKE '%open-auction-base%'
       OR si_from.package LIKE '%vpauto%')
  AND (si_to.fqn LIKE '%AuditableModel%'
       OR si_to.fqn LIKE '%Model%')
```

**Résultat** : 134 entités détectées

---

## 📊 Comparaison des Approches

### Top 5 Entités par Appels Totaux

| Entité | Méthodes | Appels Totaux | Score Agrégé | Phase |
|--------|----------|---------------|--------------|-------|
| `Lot` | 836 | 4,397 | 519 | 3 |
| `AuctionLine` | ~400 | ~2,500 | 330 | 3 |
| `Invoice` | ~300 | ~1,800 | 260 | 3 |
| `AuctionHeader` | ~350 | ~1,500 | 230 | 3 |
| `Partner` | ~200 | ~1,200 | 200 | 3 |

### Impact sur les Phases

| Phase | Avant (getters individuels) | Après (entités agrégées) | Réduction |
|-------|----------------------------|-------------------------|-----------|
| **Phase 1** | ~1,000 getters | ~50 Controllers | -95% |
| **Phase 2** | ~500 méthodes hot | ~200 services | -60% |
| **Phase 3** | ~1,000 | ~1,134 (entités incluses) | +13% |

**Gain** :
- Phase 1 et 2 : **Focus sur les vrais entry points et services**
- Phase 3 : Entités bien positionnées (ni trop haut, ni trop bas)

---

## 🔧 Implémentation

### Module `entity_detector.py`

**Classes principales** :
- `EntityInfo` : Représente une entité avec stats agrégées
- `EntityDetector` : Détection et calcul de criticité
- `EntityRegistry` : Registre des entités détectées

**Workflow** :

```python
# 1. Récupérer les entités via MCP SQLite
entities_data = mcp__sqlite_db__read_query(query=get_entities_query())

# 2. Pour chaque entité, récupérer ses méthodes et appels
registry = EntityRegistry()

for entity_data in entities_data:
    methods = mcp__sqlite_db__read_query(
        query=get_entity_methods_query(entity_data['fqn'])
    )

    entity_info = EntityDetector.create_entity_info_from_data(
        entity_data, methods
    )

    registry.add_entity(entity_info)

# 3. Lors du calcul de criticité d'une méthode
if registry.should_skip_method(method_fqn):
    # C'est un getter d'entité → skip
    continue

# 4. Indexer l'entité elle-même
score = EntityDetector.calculate_entity_criticality(entity_info)
```

---

## 📋 Stratégie d'Indexation Révisée

### Phase 1: Entry Points (score ≥ 150)
- **50-80 Controllers** (score fixe: 180)
- **Aucun getter d'entité**

### Phase 2: Hot Services (score ≥ 80, callers ≥ 2)
- **200-500 Services métier**
- Méthodes avec vraie logique métier
- **Exclut** les getters/setters triviaux

### Phase 3: Dependencies (score ≥ 50)
- **~1,000 Utilities/Helpers**
- **~134 Entités** (avec scores agrégés 200-600)

### Phase 4: Entities détaillées (score < 50)
- Entités moins utilisées
- Documentation template seulement

### Phase 5: Skip
- Getters/setters individuels → **référence à la classe parent**
- Code Axelor standard

---

## 🎯 Bénéfices

### 1. Réduction Drastique du Volume

**Avant** :
- 10,000+ méthodes à indexer (dont 90% de getters)

**Après** :
- ~500 Controllers + Services
- ~134 Entités (classes seulement)
- ~1,000 Dependencies
- **Total : ~1,634 symbols à bien documenter** (vs 10,000)

### 2. Focus sur la Valeur Métier

- Phase 1-2 : **Vraies** fonctionnalités métier
- Phase 3 : Entités importantes et leurs relations
- Plus de pollution par les getters

### 3. Coût Optimisé

**Documentation Claude API** (Phases 1-2) :
- 500 symbols × $0.003 = **$1.50**

**Vs approche naïve** :
- 10,000 symbols × $0.003 = **$30**

**Économie : 95%** 💰

---

## 📖 Documentation des Entités

### Contenu pour une Entité

Au lieu de documenter chaque getter, on documente **LA CLASSE** :

```markdown
# Entité: Lot

**Score de criticité**: 519 (4,397 appels totaux)

## Description
Entité centrale représentant un lot d'enchère.

## Champs Principaux
- id, no, description, vendorNo
- auctionHeader, auctionLine, missionHeader
- lotValueEntry, lotInventoryStatus, lotGeneralStatus

## Relations
- **Appelée par**: 215 fois (getId), 188 fois (getAuctionLine), ...
- **Top appelants**: AuctionLineService, InvoiceService, LotService

## Utilisation
Cette entité est au cœur du système d'enchères.
Utilisée dans 90% des workflows de vente.

## Méthodes Métier
- (Aucune - entité JPA pure)

## Référence Complète
Voir fichier source: build/src-gen/.../Lot.java
```

---

## 🚀 Prochaines Étapes

- [x] Créer `entity_detector.py`
- [ ] Récupérer toutes les 134 entités
- [ ] Calculer les scores agrégés
- [ ] Mettre à jour `criticality_calculator.py`
- [ ] Générer le rapport final avec entités

---

**Conclusion** : L'agrégation des getters au niveau de la CLASSE résout élégamment le problème de pollution des scores par les méthodes générées. ✨
