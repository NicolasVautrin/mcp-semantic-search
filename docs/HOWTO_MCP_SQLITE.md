# Guide Pratique : Accès aux Symbols via MCP SQLite

Ce guide explique comment accéder à la base de données `.callgraph.db` via le serveur MCP SQLite pour indexer la codebase.

## Table des Matières

- [Configuration](#configuration)
- [Structure de la Base](#structure-de-la-base)
- [Utilisation avec Claude Code](#utilisation-avec-claude-code)
- [Module MCPSQLiteAccessor](#module-mcpsqliteaccessor)
- [Exemples Pratiques](#exemples-pratiques)
- [Cas d'Usage pour l'Indexation](#cas-dusage-pour-lindexation)

---

## Configuration

### Fichier `.mcp.json`

Le serveur MCP SQLite est configuré dans `.mcp.json` :

```json
{
  "mcpServers": {
    "sqlite_db": {
      "command": "uvx",
      "args": [
        "mcp-server-sqlite",
        "--db-path",
        "C:\\Users\\nicolasv\\Bricklead_Encheres\\.callgraph.db"
      ]
    }
  }
}
```

### Vérification

Pour vérifier que le serveur fonctionne, utilisez :

```python
# Via Claude Code MCP tool
mcp__sqlite_db__list_tables()
```

Vous devriez voir :
- `symbol_index`
- `nodes`
- `edges`
- `index_metadata`
- `sqlite_sequence`

---

## Structure de la Base

### Table `symbol_index`

Index principal des symbols.

| Colonne | Type | Description |
|---------|------|-------------|
| `symbol_id` | INTEGER (PK) | Identifiant unique |
| `fqn` | TEXT | Fully Qualified Name |
| `uri` | TEXT | Chemin du fichier source |
| `package` | TEXT | Package (ex: `open-auction-base-8.2.9`) |

**Exemple** :
```
symbol_id: 27074
fqn: com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase
uri: file:///C:/Users/.../InvoiceServiceBase.java
package: open-auction-base-8.2.9
```

### Table `nodes`

Métadonnées des symbols.

| Colonne | Type | Description |
|---------|------|-------------|
| `symbol` | INTEGER (PK, FK) | Référence à symbol_index |
| `type` | TEXT | `class` ou `method` |
| `line` | INTEGER | Numéro de ligne |
| `created_at` | TIMESTAMP | Date de création |

### Table `edges`

Call graph (relations entre symbols).

| Colonne | Type | Description |
|---------|------|-------------|
| `id` | INTEGER (PK) | ID unique |
| `from_symbol` | INTEGER | Symbol appelant |
| `to_symbol` | INTEGER | Symbol appelé |
| `edge_type` | TEXT | Type : `call`, `extends`, `implements` |
| `kind` | TEXT | Type d'appel |
| `from_line` | INTEGER | Ligne de l'appel |

**Exemple de relation** :
```
from_symbol: 23640 (InvoiceController)
to_symbol: 27074 (InvoiceServiceBase.ventilate)
edge_type: call
from_line: 245
```

### Table `index_metadata`

Métadonnées d'indexation.

| Colonne | Type | Description |
|---------|------|-------------|
| `package` | TEXT (PK) | Nom du package |
| `content_hash` | TEXT | Hash du contenu |
| `indexed_at` | TIMESTAMP | Date d'indexation |

---

## Utilisation avec Claude Code

### Outil MCP Disponible

Claude Code a accès à l'outil `mcp__sqlite_db__read_query` qui permet d'exécuter des requêtes SQL en lecture seule.

### Exemple Simple

```python
# Compter les symbols
query = "SELECT COUNT(*) as total FROM symbol_index"
result = mcp__sqlite_db__read_query(query=query)
# Résultat: [{'total': 90462}]
```

### Bonnes Pratiques

✅ **À faire** :
- Utiliser des requêtes en lecture seule (SELECT)
- Filtrer les packages custom (`LIKE '%open-auction-base%'`)
- Utiliser des LIMIT pour les tests
- Joindre `symbol_index` et `nodes` pour avoir type et line

❌ **À éviter** :
- Requêtes de modification (INSERT, UPDATE, DELETE)
- Requêtes sans filtres (peut retourner 90K lignes)
- Oublier de joindre les tables

---

## Module MCPSQLiteAccessor

### Localisation

```
src/mcp_semantic_search/mcp_sqlite_accessor.py
```

### Classe Principale

```python
from mcp_semantic_search.mcp_sqlite_accessor import MCPSQLiteAccessor

accessor = MCPSQLiteAccessor()
```

### Méthodes Disponibles

#### 1. Récupérer les Symbols Custom

```python
# Tous les symbols custom (limitée à 100)
query = accessor.get_custom_symbols_query(limit=100)

# Via Claude Code:
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {
    'symbol_id': 27074,
    'fqn': 'com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase',
    'uri': 'file:///.../InvoiceServiceBase.java',
    'package': 'open-auction-base-8.2.9',
    'type': 'class',
    'line': None
  },
  # ...
]
```

#### 2. Récupérer les Controllers

```python
query = accessor.get_controllers_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** : Liste des classes contenant "Controller" dans leur FQN.

#### 3. Récupérer les Services

```python
query = accessor.get_services_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** : Liste des classes contenant "Service" dans leur FQN.

#### 4. Récupérer les Entités

```python
query = accessor.get_entities_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** : Liste des classes dans les packages `.db.`

#### 5. Récupérer les Méthodes "Hot"

```python
# Méthodes appelées au moins 2 fois
query = accessor.get_hot_methods_query(min_callers=2)
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {
    'symbol_id': 27075,
    'fqn': 'com.axelor...InvoiceServiceBase.cancel(Invoice)',
    'caller_count': 5,
    'type': 'method',
    'line': 234
  },
  # ...
]
```

#### 6. Call Graph - Appelants

```python
symbol_id = 27074  # InvoiceServiceBase

# Qui appelle ce symbol ?
query = accessor.get_callers_query(symbol_id)
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {
    'symbol_id': 23640,
    'fqn': 'com.axelor...InvoiceController.ventilate(Long)',
    'package': 'open-auction-base-8.2.9',
    'type': 'method',
    'edge_type': 'call',
    'from_line': 245
  },
  # ...
]
```

#### 7. Call Graph - Appelés

```python
symbol_id = 27074

# Qu'est-ce que ce symbol appelle ?
query = accessor.get_callees_query(symbol_id)
mcp__sqlite_db__read_query(query=query)
```

#### 8. Récupérer un Symbol par ID

```python
symbol_id = 27074
query = accessor.get_symbol_by_id_query(symbol_id)
mcp__sqlite_db__read_query(query=query)
```

#### 9. Récupérer un Symbol par FQN

```python
fqn = "com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase"
query = accessor.get_symbol_by_fqn_query(fqn)
mcp__sqlite_db__read_query(query=query)
```

#### 10. Statistiques Globales

```python
query = accessor.get_statistics_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {'metric': 'Total symbols', 'value': 90462},
  {'metric': 'Total classes', 'value': 8536},
  {'metric': 'Total methods', 'value': 81926},
  {'metric': 'Custom symbols (open-auction-base + vpauto)', 'value': 14221},
  {'metric': 'Total edges (calls)', 'value': 228403}
]
```

#### 11. Statistiques par Package

```python
query = accessor.get_package_statistics_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {
    'package': 'open-auction-base-8.2.9',
    'total_symbols': 9900,
    'classes': 738,
    'methods': 9162
  },
  {
    'package': 'vpauto-8.2.9',
    'total_symbols': 4321,
    'classes': 359,
    'methods': 3962
  }
]
```

#### 12. Symbols avec Score de Criticité

```python
query = accessor.get_symbols_with_criticality_query()
mcp__sqlite_db__read_query(query=query)
```

**Retour** :
```python
[
  {
    'symbol_id': 23640,
    'fqn': 'com.axelor...InvoiceController',
    'type': 'class',
    'caller_count': 0,
    'criticality_score': 100  # 100 (Controller) + 0 * 5
  },
  {
    'symbol_id': 27075,
    'fqn': 'com.axelor...InvoiceServiceBase.cancel(Invoice)',
    'type': 'method',
    'caller_count': 5,
    'criticality_score': 25  # 0 + 5 * 5
  },
  # ...
]
```

---

## Exemples Pratiques

### Exemple 1 : Explorer la Codebase

```python
from mcp_semantic_search.mcp_sqlite_accessor import MCPSQLiteAccessor

accessor = MCPSQLiteAccessor()

# 1. Statistiques globales
query = accessor.get_statistics_query()
stats = mcp__sqlite_db__read_query(query=query)
print(stats)

# 2. Statistiques par package
query = accessor.get_package_statistics_query()
packages = mcp__sqlite_db__read_query(query=query)
print(packages)

# 3. Lister les premiers controllers
query = accessor.get_controllers_query()
controllers = mcp__sqlite_db__read_query(query=query)
print(f"Nombre de controllers: {len(controllers)}")
```

### Exemple 2 : Analyser un Symbol Spécifique

```python
# Rechercher InvoiceServiceBase
fqn = "com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase"
query = accessor.get_symbol_by_fqn_query(fqn)
symbol = mcp__sqlite_db__read_query(query=query)[0]

print(f"Symbol ID: {symbol['symbol_id']}")
print(f"Type: {symbol['type']}")
print(f"URI: {symbol['uri']}")

# Récupérer ses appelants
query = accessor.get_callers_query(symbol['symbol_id'])
callers = mcp__sqlite_db__read_query(query=query)
print(f"Nombre d'appelants: {len(callers)}")

# Récupérer ce qu'il appelle
query = accessor.get_callees_query(symbol['symbol_id'])
callees = mcp__sqlite_db__read_query(query=query)
print(f"Nombre d'appelés: {len(callees)}")
```

### Exemple 3 : Identifier les Symbols Critiques

```python
# Récupérer les symbols avec score de criticité
query = accessor.get_symbols_with_criticality_query()
symbols = mcp__sqlite_db__read_query(query=query)

# Filtrer : Phase 1 (score >= 150)
phase1 = [s for s in symbols if s['criticality_score'] >= 150]
print(f"Phase 1 (Entry Points): {len(phase1)} symbols")

# Filtrer : Phase 2 (score >= 80 et caller_count >= 2)
phase2 = [s for s in symbols
          if 80 <= s['criticality_score'] < 150
          and s['caller_count'] >= 2]
print(f"Phase 2 (Hot Services): {len(phase2)} symbols")

# Afficher les top 10
for symbol in symbols[:10]:
    print(f"{symbol['criticality_score']:3d} - {symbol['fqn']}")
```

### Exemple 4 : Extraire le Code Source

```python
# Récupérer un symbol
fqn = "com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase"
query = accessor.get_symbol_by_fqn_query(fqn)
symbol = mcp__sqlite_db__read_query(query=query)[0]

# Extraire le chemin du fichier depuis l'URI
uri = symbol['uri']
file_path = uri.replace('file:///', '').replace('/', '\\')

# Lire le fichier source
# Via Claude Code tool: Read(file_path=file_path)
```

---

## Cas d'Usage pour l'Indexation

### Workflow Complet d'Indexation

```python
from mcp_semantic_search.mcp_sqlite_accessor import MCPSQLiteAccessor

accessor = MCPSQLiteAccessor()

# ÉTAPE 1: Récupérer les symbols par criticité
query = accessor.get_symbols_with_criticality_query()
all_symbols = mcp__sqlite_db__read_query(query=query)

# ÉTAPE 2: Séparer en phases
phase1 = [s for s in all_symbols if s['criticality_score'] >= 150]
phase2 = [s for s in all_symbols
          if 80 <= s['criticality_score'] < 150
          and s['caller_count'] >= 2]
phase3 = [s for s in all_symbols if 50 <= s['criticality_score'] < 80]
phase4 = [s for s in all_symbols if 20 <= s['criticality_score'] < 50]
phase5 = [s for s in all_symbols if s['criticality_score'] < 20]

print(f"Phase 1: {len(phase1)} symbols (Entry Points)")
print(f"Phase 2: {len(phase2)} symbols (Hot Services)")
print(f"Phase 3: {len(phase3)} symbols (Dependencies)")
print(f"Phase 4: {len(phase4)} symbols (Entities)")
print(f"Phase 5: {len(phase5)} symbols (Skip)")

# ÉTAPE 3: Indexer Phase 1 en premier
for symbol in phase1:
    # 1. Récupérer le code source via l'URI
    # 2. Générer la documentation (Claude API)
    # 3. Créer les chunks
    # 4. Générer les embeddings
    # 5. Indexer dans ChromaDB
    pass

# ÉTAPE 4: Indexer Phase 2
for symbol in phase2:
    # Idem
    pass

# ... et ainsi de suite
```

### Récupérer le Contexte Complet pour Documentation

```python
def get_symbol_full_context(symbol_id: int):
    """Récupère le contexte complet d'un symbol pour documentation"""

    accessor = MCPSQLiteAccessor()

    # 1. Symbol info
    query = accessor.get_symbol_by_id_query(symbol_id)
    symbol = mcp__sqlite_db__read_query(query=query)[0]

    # 2. Callers (qui l'appelle)
    query = accessor.get_callers_query(symbol_id)
    callers = mcp__sqlite_db__read_query(query=query)

    # 3. Callees (ce qu'il appelle)
    query = accessor.get_callees_query(symbol_id)
    callees = mcp__sqlite_db__read_query(query=query)

    # 4. Code source
    file_path = symbol['uri'].replace('file:///', '').replace('/', '\\')
    # source_code = Read(file_path=file_path)

    return {
        'symbol': symbol,
        'callers': callers,
        'callees': callees,
        'file_path': file_path,
        # 'source_code': source_code
    }

# Utilisation
context = get_symbol_full_context(27074)
print(f"Symbol: {context['symbol']['fqn']}")
print(f"Callers: {len(context['callers'])}")
print(f"Callees: {len(context['callees'])}")
```

---

## Requêtes SQL Personnalisées

### Template de Base

```python
# Requête personnalisée
custom_query = """
SELECT
    si.symbol_id,
    si.fqn,
    si.package,
    n.type
FROM symbol_index si
JOIN nodes n ON si.symbol_id = n.symbol
WHERE (si.package LIKE '%open-auction-base%'
       OR si.package LIKE '%vpauto%')
  AND <VOS_CONDITIONS>
ORDER BY si.fqn
LIMIT 100
"""

results = mcp__sqlite_db__read_query(query=custom_query)
```

### Exemples de Filtres Utiles

```sql
-- Classes contenant "Invoice"
AND si.fqn LIKE '%Invoice%'
AND n.type = 'class'

-- Méthodes publiques
AND n.type = 'method'
AND si.fqn NOT LIKE '%$%'  -- Exclure les classes internes

-- Dans un package spécifique
AND si.package = 'open-auction-base-8.2.9'

-- Fichiers dans un répertoire spécifique
AND si.uri LIKE '%/controller/%'

-- Classes étendant une classe de base
-- (nécessite une jointure avec edges)
AND EXISTS (
    SELECT 1 FROM edges e
    WHERE e.from_symbol = si.symbol_id
      AND e.edge_type = 'extends'
)
```

---

## Troubleshooting

### Problème 1 : Aucune Table Trouvée

**Erreur** : `list_tables()` retourne une liste vide.

**Solution** :
1. Vérifier que le chemin dans `.mcp.json` est correct
2. Vérifier que `.callgraph.db` existe
3. Redémarrer Claude Code

### Problème 2 : Requête Trop Lente

**Erreur** : La requête prend plus de 10 secondes.

**Solution** :
1. Ajouter un `LIMIT`
2. Ajouter des filtres sur les packages
3. Vérifier les indices (symbol_id est indexé)

### Problème 3 : Résultats Vides

**Erreur** : La requête retourne `[]`.

**Solution** :
1. Vérifier les filtres (`LIKE '%open-auction-base%'`)
2. Tester sans filtres avec un `LIMIT 10`
3. Vérifier la jointure avec `nodes`

---

## Ressources

- **Module accessor** : `src/mcp_semantic_search/mcp_sqlite_accessor.py`
- **Configuration MCP** : `.mcp.json`
- **Base de données** : `C:\Users\nicolasv\Bricklead_Encheres\.callgraph.db`
- **Documentation architecture** : `docs/ARCHITECTURE.md`

---

## Prochaines Étapes

1. ✅ Comprendre la structure de la base
2. ✅ Utiliser les requêtes du module accessor
3. ⏳ Créer le script d'indexation
4. ⏳ Générer la documentation pour les symbols critiques
5. ⏳ Créer les chunks spécialisés
6. ⏳ Générer les embeddings et indexer dans ChromaDB

---

**Dernière mise à jour** : 2025-11-03
