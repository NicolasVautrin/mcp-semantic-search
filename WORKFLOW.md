# Workflow du Projet MCP Semantic Search

## Vue d'ensemble

Ce document décrit le workflow complet pour travailler avec le système de calcul de criticité à 3 niveaux.

## Architecture du Système

```
┌─────────────────────────────────────────────────────────────┐
│                     SQLite Database                          │
│  (nodes, edges, symbol_index)                               │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              CriticalityOrchestrator                         │
│  (Coordonne les 3 niveaux de calcul)                        │
└─────────────────────────────────────────────────────────────┘
                          │
         ┌────────────────┼────────────────┐
         ▼                ▼                ▼
┌─────────────┐  ┌─────────────┐  ┌──────────────┐
│  Niveau 1   │  │  Niveau 2   │  │  Niveau 3    │
│  Entités    │  │  Méthodes   │  │  Services    │
│  (1-1000)   │  │  + bonus    │  │  + agrégation│
└─────────────┘  └─────────────┘  └──────────────┘
```

## Workflow de Calcul de Criticité

### Étape 1: Calculer la Criticité des Entités (1-1000)

1. **Charger les getters avec return types**
   ```sql
   SELECT n_from.fqn as return_type,
          n_to.fqn as getter_fqn,
          COUNT(DISTINCT e_calls.id) as call_count
   FROM edges e
   JOIN nodes n_from ON e.from_fqn = n_from.fqn
   JOIN nodes n_to ON e.to_fqn = n_to.fqn
   LEFT JOIN edges e_calls ON e_calls.to_fqn = n_to.fqn
                           AND e_calls.edge_type = 'call'
   WHERE e.edge_type = 'member_of' AND e.kind = 'return'
   ```

2. **Charger les méthodes avec argument types**
   ```sql
   SELECT n_from.fqn as argument_type,
          n_to.fqn as method_fqn,
          COUNT(DISTINCT e_calls.id) as call_count
   FROM edges e
   JOIN nodes n_from ON e.from_fqn = n_from.fqn
   JOIN nodes n_to ON e.to_fqn = n_to.fqn
   LEFT JOIN edges e_calls ON e_calls.to_fqn = n_to.fqn
                           AND e_calls.edge_type = 'call'
   WHERE e.edge_type = 'member_of' AND e.kind = 'argument'
   ```

3. **Alimenter l'orchestrateur**
   ```python
   orchestrator = CriticalityOrchestrator()

   for row in getters_results:
       orchestrator.add_getter_return_type(
           getter_fqn=row['getter_fqn'],
           return_type_fqn=row['return_type'],
           call_count=row['call_count']
       )

   for row in arguments_results:
       orchestrator.add_method_argument_type(
           method_fqn=row['method_fqn'],
           argument_type_fqn=row['argument_type'],
           call_count=row['call_count']
       )
   ```

4. **Finaliser les scores d'entités**
   ```python
   entity_scores = orchestrator.finalize_entity_scores()
   # Retourne Dict[entity_fqn, score] avec scores normalisés 1-1000
   ```

### Étape 2: Calculer la Criticité des Méthodes

1. **Charger les données de méthodes**
   ```python
   method = orchestrator.calculate_method_criticality(
       method_fqn='com.axelor.apps.Foo.bar()',
       base_score=80,
       caller_count=42,
       argument_types=['com.axelor.apps.Entity1', 'com.axelor.apps.Entity2'],
       return_type='com.axelor.apps.Entity3'
   )
   ```

2. **Le système applique automatiquement**:
   - Score de base
   - Bonus appels (caller_count / 10)
   - Bonus entités pondérés:
     - Return type: score × 0.02
     - Arguments: score × 0.05 par argument
     - Constructeurs: score × 0.10 par constructeur

### Étape 3: Calculer la Criticité des Services

1. **Charger les services avec agrégation des méthodes**
   ```sql
   SELECT n_class.fqn AS service_fqn,
          COUNT(DISTINCT n_method.fqn) AS method_count,
          COUNT(e_calls.id) AS total_method_calls
   FROM nodes n_class
   JOIN edges e_member ON e_member.to_fqn = n_class.fqn
                       AND e_member.edge_type = 'member_of'
                       AND e_member.kind = 'method'
   JOIN nodes n_method ON n_method.fqn = e_member.from_fqn
   LEFT JOIN edges e_calls ON e_calls.to_fqn = n_method.fqn
   WHERE si_class.is_entity = 0
   GROUP BY n_class.fqn
   ```

2. **Calculer la criticité**
   ```python
   service = orchestrator.calculate_service_criticality(
       service_fqn='com.axelor.apps.FooService',
       base_score=130,  # Service = 80 + custom = 50
       total_method_calls=350,
       method_count=25,
       injected_repository_types=['LotRepository', 'PartnerRepository']
   )
   ```

3. **Le système applique**:
   - Score de base
   - Bonus appels agrégés: total_method_calls / 10
   - Bonus repositories: score_entité × 0.05 par repository

### Étape 4: Générer le Rapport

```python
# Obtenir le rapport complet
report = orchestrator.get_report()

# Top N à chaque niveau
top_entities = report.get_top_entities(n=20)
top_methods = report.get_top_methods(n=20)
top_services = report.get_top_services(n=20)

# Rapport formaté
print(orchestrator.format_full_report(top_n=20))

# Statistiques
stats = orchestrator.get_summary_statistics()
```

## Règles Importantes

### ⚠️ Encodage des Scripts Python

**RÈGLE CRITIQUE**: Ne **JAMAIS** utiliser de caractères UTF-8 dans les scripts Python destinés à être exécutés sur Windows.

**Pourquoi**:
- Le terminal Windows (cmd.exe) utilise l'encodage cp1252 par défaut
- Les caractères UTF-8 comme ✓, ✗, →, etc. causent des UnicodeEncodeError
- Le print() Python essaie d'encoder en cp1252 et échoue

**À FAIRE**:
```python
# ✓ BON - Utiliser des caractères ASCII simples
print("-> Operation reussie")
print("  * Entites: 42")
print("  + Bonus: 10")
```

**À NE PAS FAIRE**:
```python
# ✗ MAUVAIS - Caractères UTF-8
print("✓ Opération réussie")
print("• Entités: 42")
print("→ Bonus: 10")
```

**Caractères ASCII sûrs**:
- `->` au lieu de `→`
- `*` ou `+` au lieu de `•`
- `OK` ou `DONE` au lieu de `✓`
- `ERROR` ou `FAIL` au lieu de `✗`
- Pas d'accents: utiliser `e` au lieu de `é`

### Définition d'un Service

Un **service** est toute classe qui n'est **pas** une entité:
```sql
WHERE is_entity = 0
```

Ne pas se fier aux patterns de noms (Service, Controller, etc.) car ils ne sont pas fiables.

### Structure de la Base de Données

**Tables principales**:
- `symbol_index`: Index principal (fqn, is_entity, package)
- `nodes`: Symboles du code (fqn, type, visibility)
- `edges`: Relations entre symboles (from_fqn, to_fqn, edge_type, kind)

**Types d'edges**:
- `edge_type='call'`: Appels de méthodes
- `edge_type='member_of'`: Relations de membre (méthode→classe, return→méthode, etc.)
- `edge_type='inheritance'`: Héritage et implémentation

**Kinds importants**:
- `kind='method'`: Méthode membre d'une classe
- `kind='return'`: Type de retour d'une méthode
- `kind='argument'`: Type d'argument d'une méthode
- `kind='attribute'`: Attribut/field d'une classe

## Scripts Disponibles

### Démonstration

- `scripts/demo_transitive_criticality.py`: Démo criticité transitive des entités
- `scripts/demo_method_criticality.py`: Démo criticité des méthodes
- `scripts/demo_service_criticality.py`: Démo criticité des services

### Exécution avec Données Réelles

- `scripts/run_service_criticality.py`: **Script principal** pour calculer la criticité réelle des services

### Aide-Mémoire

- `service_criticality_queries.txt`: Requêtes SQL complètes
- `scripts/calculate_service_criticality.py`: Template avec instructions

## Exemple Complet

Voir `scripts/run_service_criticality.py` pour un exemple complet d'exécution avec données réelles.

## Documentation Complémentaire

- `README.md`: Vue d'ensemble du projet
- `CRITICALITY_ANALYSIS.md`: Analyse théorique de la criticité
- `docs/ENTITY_STRATEGY.md`: Stratégie de détection des entités
- `docs/METHOD_CRITICALITY.md`: Calcul de criticité des méthodes
- `docs/TRANSITIVE_CRITICALITY.md`: Criticité transitive des entités
- `docs/VISIBILITY_INTEGRATION.md`: Intégration du champ visibility

## Conventions de Codage

### Nommage

- Classes: PascalCase
- Méthodes/fonctions: snake_case
- Constantes: UPPER_SNAKE_CASE
- Modules: snake_case

### Documentation

- Docstrings pour toutes les classes et fonctions publiques
- Format Google docstring style
- Type hints pour tous les paramètres et retours

### Tests

À venir: tests unitaires pour chaque calculateur.

## Contribution

Lors de l'ajout de nouvelles fonctionnalités:

1. Mettre à jour la documentation appropriée
2. Suivre les conventions de nommage
3. Utiliser uniquement des caractères ASCII dans les scripts
4. Tester avec des données réelles via MCP SQLite
5. Mettre à jour ce WORKFLOW.md si nécessaire
