# Criticité Transitive - Guide Complet

**Date**: 2025-11-03
**Version**: 1.0

---

## 📖 Concept

La **criticité transitive** mesure l'importance d'une entité en prenant en compte:

1. **Criticité Directe**: Nombre d'appels aux méthodes de l'entité
2. **Criticité Indirecte (Returns)**: Nombre d'appels aux getters qui retournent cette entité
3. **Criticité Indirecte (Arguments)**: Nombre d'appels aux méthodes qui prennent cette entité en argument

---

## 🎯 Pourquoi la Criticité Transitive ?

### Problème Sans Criticité Transitive

**Exemple**: L'entité `StockLocation`
- Appels directs: **0** (aucune méthode appelée directement)
- Score de criticité classique: **0 points**
- **Conclusion erronée**: "StockLocation n'est pas importante"

### Solution Avec Criticité Transitive

**Même exemple**: L'entité `StockLocation`
- Appels directs: **0**
- Retournée par `Lot.getInventLocation()`: **58 appels**
- Retournée par `StockMove.getToFinalStockLocation()`: **49 appels**
- Utilisée par `Lot.setInventLocation()`: **14 appels**
- **Total criticité transitive**: **177 points**
- **Score normalisé**: **32/1000**
- **Conclusion correcte**: "StockLocation est importante via ses usages indirects"

---

## 📊 Échelle de Criticité Normalisée (1-1000)

### Formule de Normalisation

```
score_normalized = 1 + (score_brut - min) / (max - min) × 999
```

**Avantages**:
- Échelle fixe et comparable
- Indépendante de la taille du dataset
- Facile à interpréter

### Interprétation des Scores

| Score | Niveau | Signification | Action |
|-------|--------|---------------|--------|
| **900-1000** | Critique Maximum | Entité centrale du système | Phase 1 - Documentation complète |
| **700-899** | Très Critique | Entité majeure | Phase 1 - Documentation complète |
| **500-699** | Critique Élevé | Entité importante | Phase 2 - Documentation détaillée |
| **300-499** | Critique Moyen | Entité significative | Phase 2 - Documentation standard |
| **100-299** | Critique Bas | Entité secondaire | Phase 3 - Template technique |
| **1-99** | Critique Minimal | Entité auxiliaire | Phase 4 - Structure seulement |

---

## 🔍 Exemples Concrets

### Exemple 1: Entité avec Score 1000/1000 (Lot)

```
Lot [Score: 1000/1000]
├── Direct: 4,397 appels
├── Returns: 374 appels
│   ├── AuctionLine.getLot(): 208 appels
│   ├── MissionServiceLine.getLot(): 62 appels
│   └── StockMove.getLot(): 46 appels
├── Arguments: 109 appels
│   ├── AuctionFeePriceFindHelper.findPrice(Lot, ...): 20 appels
│   ├── LotRepository.save(Lot): 14 appels
│   └── MissionServiceLine.setLot(Lot): 13 appels
└── TOTAL: 4,880 points

Interprétation:
- L'entité LA PLUS CRITIQUE du système
- Utilisée partout: directement ET indirectement
- Doit être documentée en priorité absolue
```

### Exemple 2: Entité avec Score 32/1000 (StockLocation)

```
StockLocation [Score: 32/1000]
├── Direct: 0 appels
├── Returns: 136 appels
│   ├── Lot.getInventLocation(): 58 appels
│   └── StockMove.getToFinalStockLocation(): 49 appels
├── Arguments: 41 appels
│   └── Lot.setInventLocation(StockLocation): 14 appels
└── TOTAL: 177 points

Interprétation:
- Aucune méthode appelée directement
- MAIS utilisée massivement comme type de retour et argument
- Important à documenter malgré le faible score
- Démontre la valeur de la criticité transitive
```

### Exemple 3: Entité avec Score 554/1000 (AuctionLine)

```
AuctionLine [Score: 554/1000]
├── Direct: 2,500 appels
├── Returns: 213 appels
│   ├── Lot.getAuctionLine(): 188 appels
│   └── AuctionReportLine.getAuctionLine(): 25 appels
├── Arguments: 0 appels
└── TOTAL: 2,713 points

Interprétation:
- Entité très critique (Score > 500)
- Forte criticité directe (2,500 appels)
- Retournée souvent par d'autres getters
- Phase 1 - Documentation complète nécessaire
```

---

## 🎨 Stratégie d'Indexation par Score

### Phase 1: Entités Critiques (Score ≥ 500)

**Documentation**: Complète avec Claude API

**Contenu**:
- Description détaillée de l'entité
- Tous les champs avec leur rôle
- Toutes les relations (via returns et arguments)
- Patterns d'utilisation
- Exemples de code

**Exemple**: Lot, AuctionLine, Partner

### Phase 2: Entités Importantes (300 ≤ Score < 500)

**Documentation**: Standard avec Claude API

**Contenu**:
- Description de l'entité
- Champs principaux
- Relations principales
- Usage basique

**Exemple**: AuctionHeader, MissionHeader

### Phase 3: Entités Secondaires (100 ≤ Score < 300)

**Documentation**: Template technique

**Contenu**:
- Description courte
- Structure des champs
- Relations clés

**Exemple**: MissionServiceLine

### Phase 4: Entités Auxiliaires (Score < 100)

**Documentation**: Structure seulement

**Contenu**:
- Nom et package
- Liste des champs
- Liens vers fichier source

**Exemple**: LotNature, LotTemplate

---

## 📈 Analyse des Composantes

### Criticité Directe

**Définition**: Nombre d'appels aux méthodes de l'entité elle-même

**Signification**:
- Mesure l'utilisation active de l'entité
- Haute valeur = entité avec beaucoup de logique métier

**Exemple**:
```
Lot.direct_calls = 4,397
→ Les méthodes de Lot sont appelées 4,397 fois
```

### Criticité Indirecte (Returns)

**Définition**: Nombre d'appels aux getters qui retournent cette entité

**Signification**:
- Mesure combien de fois l'entité est "exposée" par d'autres classes
- Haute valeur = entité centrale dans les relations

**Exemple**:
```
AuctionLine.getLot() appelée 208 fois
→ Lot gagne +208 points de criticité indirecte (returns)
```

### Criticité Indirecte (Arguments)

**Définition**: Nombre d'appels aux méthodes qui prennent cette entité en argument

**Signification**:
- Mesure combien de fois l'entité est "consommée" par d'autres méthodes
- Haute valeur = entité fréquemment manipulée

**Exemple**:
```
AuctionFeePriceFindHelper.findPrice(Lot, ...) appelée 20 fois
→ Lot gagne +20 points de criticité indirecte (arguments)
```

---

## 🔧 Utilisation Programmatique

### Calculer la Criticité Transitive

```python
from mcp_semantic_search.transitive_criticality import (
    TransitiveCriticalityCalculator
)

# Créer le calculateur
calc = TransitiveCriticalityCalculator()

# Ajouter les getters avec leurs returns
calc.add_getter_return_type(
    getter_fqn='com.axelor.apps.openauction.db.AuctionLine.getLot()',
    return_type_fqn='com.axelor.apps.openauction.db.Lot',
    call_count=208
)

# Ajouter les méthodes avec leurs arguments
calc.add_method_argument_type(
    method_fqn='com.axelor.apps.vpauto.service.tariff.findPrice(Lot, BigDecimal)',
    argument_type_fqn='com.axelor.apps.openauction.db.Lot',
    call_count=20
)

# Définir les appels directs
calc.set_direct_calls(
    entity_fqn='com.axelor.apps.openauction.db.Lot',
    direct_calls=4397,
    symbol_id=21244
)

# Récupérer les scores normalisés
normalized_scores = calc.normalize_scores(min_score=1, max_score=1000)
print(f"Lot score: {normalized_scores['com.axelor.apps.openauction.db.Lot']}/1000")
```

### Générer un Rapport

```python
from mcp_semantic_search.transitive_criticality import format_transitive_report

# Générer le rapport avec scores normalisés
report = format_transitive_report(calc, top_n=20, show_normalized=True)
print(report)

# Sauvegarder
with open('criticality_report.txt', 'w', encoding='utf-8') as f:
    f.write(report)
```

---

## 📝 Requêtes SQL MCP

### Récupérer les Getters avec Returns

```sql
SELECT
    si_from.fqn as return_type,
    si_to.fqn as getter_fqn,
    COUNT(DISTINCT e_calls.id) as call_count
FROM edges e
JOIN symbol_index si_from ON e.from_symbol = si_from.symbol_id
JOIN symbol_index si_to ON e.to_symbol = si_to.symbol_id
LEFT JOIN edges e_calls ON e_calls.to_symbol = si_to.symbol_id
                        AND e_calls.edge_type = 'call'
WHERE e.edge_type = 'member_of'
  AND e.kind = 'return'
  AND (si_to.package LIKE '%open-auction-base%'
       OR si_to.package LIKE '%vpauto%')
GROUP BY si_from.fqn, si_to.fqn
HAVING call_count > 0
ORDER BY call_count DESC
```

### Récupérer les Méthodes avec Arguments

```sql
SELECT
    si_from.fqn as argument_type,
    si_to.fqn as method_fqn,
    COUNT(DISTINCT e_calls.id) as call_count
FROM edges e
JOIN symbol_index si_from ON e.from_symbol = si_from.symbol_id
JOIN symbol_index si_to ON e.to_symbol = si_to.symbol_id
LEFT JOIN edges e_calls ON e_calls.to_symbol = si_to.symbol_id
                        AND e_calls.edge_type = 'call'
WHERE e.edge_type = 'member_of'
  AND e.kind = 'argument'
  AND (si_to.package LIKE '%open-auction-base%'
       OR si_to.package LIKE '%vpauto%')
GROUP BY si_from.fqn, si_to.fqn
HAVING call_count > 0
ORDER BY call_count DESC
```

---

## 🎯 Cas d'Usage

### Cas 1: Priorisation de Documentation

**Objectif**: Identifier les entités à documenter en priorité

**Solution**:
1. Calculer la criticité transitive de toutes les entités
2. Normaliser sur une échelle 1-1000
3. Documenter d'abord les entités avec Score ≥ 500

**Bénéfice**: Focus sur les 20% d'entités qui représentent 80% de l'usage

### Cas 2: Détection d'Entités Cachées

**Objectif**: Trouver des entités importantes mais peu visibles

**Solution**:
1. Filtrer les entités avec direct_calls = 0
2. Trier par criticité transitive (returns + arguments)
3. Identifier celles avec score > 100

**Bénéfice**: Découvrir des entités critiques non détectées par l'analyse directe

### Cas 3: Analyse d'Impact

**Objectif**: Évaluer l'impact d'une modification d'entité

**Solution**:
1. Récupérer l'entité et son score normalisé
2. Lister tous les getters qui la retournent
3. Lister toutes les méthodes qui la prennent en argument

**Bénéfice**: Comprendre la portée complète d'une modification

---

## 📚 Références

- **Module**: `src/mcp_semantic_search/transitive_criticality.py`
- **Script Demo**: `scripts/demo_transitive_criticality.py`
- **Entity Strategy**: `docs/ENTITY_STRATEGY.md`
- **MCP SQLite Guide**: `docs/HOWTO_MCP_SQLITE.md`

---

**Maintenu par**: Claude Code
**Dernière mise à jour**: 2025-11-03
