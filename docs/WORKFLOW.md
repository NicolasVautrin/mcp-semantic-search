# Workflow et Bonnes Pratiques

**Date**: 2025-11-03
**Projet**: MCP Semantic Search

---

## 📋 Règles Générales

### 1. ❌ Ne PAS utiliser d'emoji ni de caractères Unicode dans les scripts Python

**Problème**: Les scripts Python qui utilisent des emoji (📊, ✅, 🔍, etc.) ou des caractères Unicode spéciaux échouent sur les terminaux Windows avec l'erreur:

```
UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f4ca' in position 0: character maps to <undefined>
```

**Solution**: Utiliser uniquement des caractères ASCII dans les scripts Python.

#### ✅ Bon (ASCII uniquement)

```python
print("Chargement des donnees...")
print(">> Analyse terminee")
print("[OK] Rapport genere avec succes")
print("INFO: 100 entites analysees")
```

#### ❌ Mauvais (Emoji et Unicode)

```python
print("📊 Chargement des données...")
print("✅ Analyse terminée")
print("🔍 100 entités analysées")
```

### 2. Utilisation d'Emoji et Unicode

**Unicode autorisé**:
- ✅ Dans les fichiers Markdown (README.md, docs/*.md)
- ✅ Dans les commentaires du code (si vraiment nécessaire)
- ✅ Dans les données/rapports générés (fichiers .txt, .json avec encoding='utf-8')

**Unicode interdit**:
- ❌ Dans les `print()` des scripts Python
- ❌ Dans les messages d'erreur
- ❌ Dans les logs de débogage

### 3. Encodage des Fichiers

Lors de l'écriture de fichiers contenant de l'Unicode, **toujours** spécifier `encoding='utf-8'`:

```python
# ✅ Bon
with open('rapport.txt', 'w', encoding='utf-8') as f:
    f.write("Statistiques: 100 entités analysées ✅\n")

# ❌ Mauvais (dépend du système)
with open('rapport.txt', 'w') as f:
    f.write("Statistiques: 100 entités analysées ✅\n")
```

### 4. Affichage Console vs Fichiers

**Séparation claire**:
- **Console** (print): ASCII uniquement, simple et compatible
- **Fichiers** (write): Unicode accepté avec `encoding='utf-8'`

Exemple:

```python
# Afficher dans la console (ASCII)
print("Rapport genere avec succes")

# Écrire dans un fichier (Unicode OK)
with open('rapport.txt', 'w', encoding='utf-8') as f:
    f.write("✅ Rapport généré avec succès\n")
    f.write("📊 100 entités analysées\n")
```

---

## 🔧 Workflow de Développement

### Phase 1: Exploration et Analyse

1. **Lire la documentation**
   - README.md
   - docs/*.md
   - Comprendre l'architecture

2. **Explorer le code**
   - Utiliser `Grep` pour rechercher des patterns
   - Utiliser `Glob` pour trouver des fichiers
   - Lire les modules existants

3. **Tester les requêtes SQL**
   - Via MCP SQLite: `mcp__sqlite_db__read_query`
   - Valider les résultats avant d'écrire du code

### Phase 2: Implémentation

1. **Créer les modules Python**
   - Placer dans `src/mcp_semantic_search/`
   - Utiliser des noms descriptifs
   - Documenter avec docstrings

2. **Créer les scripts d'analyse**
   - Placer dans `scripts/`
   - Script principal: exécute l'analyse complète
   - Script demo: exemple avec données limitées

3. **Conventions de code**
   - **ASCII uniquement** dans les print()
   - Docstrings en anglais ou français (sans emoji)
   - Type hints pour les fonctions publiques

### Phase 3: Documentation

1. **Documenter les décisions**
   - Créer des fichiers .md dans `docs/`
   - Expliquer le "pourquoi" pas seulement le "comment"
   - Inclure des exemples

2. **Mettre à jour README.md**
   - Ajouter les nouveaux modules
   - Documenter les nouvelles fonctionnalités
   - Lien vers les docs détaillées

---

## 🗂️ Structure des Fichiers

```
mcp-semantic-search/
├── src/mcp_semantic_search/
│   ├── mcp_sqlite_accessor.py       # Requêtes SQL pour MCP
│   ├── criticality_calculator.py     # Calcul de criticité
│   ├── entity_detector.py            # Détection d'entités
│   └── transitive_criticality.py     # Criticité transitive
├── scripts/
│   ├── analyze_criticality.py        # Script d'analyse principale
│   └── demo_*.py                     # Scripts de démonstration
├── docs/
│   ├── ARCHITECTURE.md               # Architecture globale
│   ├── HOWTO_MCP_SQLITE.md          # Guide MCP SQLite
│   ├── ENTITY_STRATEGY.md           # Stratégie entités
│   └── WORKFLOW.md                  # Ce fichier
└── README.md                         # Vue d'ensemble
```

---

## 🐛 Résolution de Problèmes

### Erreur UnicodeEncodeError

**Symptôme**:
```
UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f4ca'
```

**Solution**:
1. Supprimer tous les emoji des `print()`
2. Remplacer par des équivalents ASCII:
   - 📊 → `[INFO]` ou `>>`
   - ✅ → `[OK]` ou `[SUCCESS]`
   - ❌ → `[ERROR]` ou `[FAIL]`
   - 🔍 → `[SEARCH]` ou `-->`
   - 📌 → `[NOTE]` ou `*`

### Problème d'Encodage dans les Fichiers

**Solution**:
Toujours utiliser `encoding='utf-8'` lors de l'ouverture de fichiers:

```python
# Lecture
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Écriture
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
```

---

## ✅ Checklist Avant Commit

- [ ] Aucun emoji dans les scripts Python (`*.py`)
- [ ] `encoding='utf-8'` sur tous les `open()`
- [ ] Docstrings à jour
- [ ] Scripts testés sur Windows
- [ ] Documentation mise à jour
- [ ] README.md à jour si nouvelles fonctionnalités

---

## 📚 Références

- [PEP 263 - Defining Python Source Code Encodings](https://www.python.org/dev/peps/pep-0263/)
- [Python Unicode HOWTO](https://docs.python.org/3/howto/unicode.html)
- Documentation MCP SQLite: `docs/HOWTO_MCP_SQLITE.md`

---

**Maintenu par**: Claude Code
**Dernière mise à jour**: 2025-11-03
