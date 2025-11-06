"""
MCP SQLite Accessor - Accès aux symbols via serveur MCP SQLite

Ce module fournit des fonctions pour accéder aux symbols de la codebase
via le serveur MCP SQLite configuré dans .mcp.json
"""

from typing import List, Dict, Optional, Any
import json


class MCPSQLiteAccessor:
    """
    Accès aux symbols via le serveur MCP SQLite.

    Note: Ce module est conçu pour être utilisé avec Claude Code
    qui a accès au serveur MCP SQLite configuré.
    """

    def __init__(self):
        """Initialise l'accessor MCP SQLite"""
        self.db_path = "C:\\Users\\nicolasv\\Bricklead_Encheres\\.callgraph.db"

    # ========================================================================
    # Requêtes principales pour l'indexation
    # ========================================================================

    @staticmethod
    def get_custom_symbols_query(limit: Optional[int] = None, visibility_filter: Optional[str] = None) -> str:
        """
        Requête SQL pour récupérer tous les symbols des modules custom.

        Args:
            limit: Limite optionnelle du nombre de résultats
            visibility_filter: Filtre optionnel ('public', 'protected', 'private', 'package')

        Returns:
            Requête SQL à exécuter via mcp__sqlite_db__read_query
        """
        query = """
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
          AND si.uri LIKE '%src/main/java%'
        """

        if visibility_filter:
            query += f"\n  AND n.visibility = '{visibility_filter}'"

        query += "\nORDER BY si.symbol_id"

        if limit:
            query += f"\nLIMIT {limit}"

        return query

    @staticmethod
    def get_controllers_query() -> str:
        """
        Requête SQL pour récupérer les Controllers (entry points).

        Returns:
            Requête SQL pour les controllers
        """
        return """
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
          AND si.fqn LIKE '%Controller%'
          AND n.type = 'class'
        ORDER BY si.fqn
        """

    @staticmethod
    def get_services_query() -> str:
        """
        Requête SQL pour récupérer les Services.

        Returns:
            Requête SQL pour les services
        """
        return """
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
          AND (si.fqn LIKE '%Service%'
               OR si.fqn LIKE '%ServiceImpl%'
               OR si.fqn LIKE '%ServiceBase%')
          AND n.type = 'class'
        ORDER BY si.fqn
        """

    @staticmethod
    def get_entities_query() -> str:
        """
        Requête SQL pour récupérer les Entities.

        Returns:
            Requête SQL pour les entités
        """
        return """
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
          AND si.fqn LIKE '%.db.%'
          AND n.type = 'class'
        ORDER BY si.fqn
        """

    @staticmethod
    def get_hot_methods_query(min_callers: int = 2, visibility_filter: Optional[str] = None) -> str:
        """
        Requête SQL pour récupérer les méthodes "hot" (appelées fréquemment).

        Args:
            min_callers: Nombre minimum d'appelants
            visibility_filter: Filtre optionnel ('public', 'protected', 'private', 'package')

        Returns:
            Requête SQL pour les méthodes hot
        """
        visibility_clause = f"AND n.visibility = '{visibility_filter}'" if visibility_filter else ""

        return f"""
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility,
            COUNT(e.id) as caller_count
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        LEFT JOIN edges e ON e.to_symbol = si.symbol_id
                         AND e.edge_type = 'call'
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
          AND n.type = 'method'
          {visibility_clause}
        GROUP BY si.symbol_id, si.fqn, si.uri, si.package, n.type, n.line, n.visibility
        HAVING COUNT(e.id) >= {min_callers}
        ORDER BY caller_count DESC, si.fqn
        """

    # ========================================================================
    # Requêtes pour le call graph
    # ========================================================================

    @staticmethod
    def get_callers_query(symbol_id: int) -> str:
        """
        Requête SQL pour récupérer les appelants d'un symbol.

        Args:
            symbol_id: ID du symbol

        Returns:
            Requête SQL pour les appelants
        """
        return f"""
        SELECT
            si.symbol_id,
            si.fqn,
            si.package,
            n.type,
            n.visibility,
            e.edge_type,
            e.from_line
        FROM edges e
        JOIN symbol_index si ON e.from_symbol = si.symbol_id
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE e.to_symbol = {symbol_id}
          AND e.edge_type = 'call'
        ORDER BY si.fqn
        """

    @staticmethod
    def get_callees_query(symbol_id: int) -> str:
        """
        Requête SQL pour récupérer ce qu'appelle un symbol.

        Args:
            symbol_id: ID du symbol

        Returns:
            Requête SQL pour les callees
        """
        return f"""
        SELECT
            si.symbol_id,
            si.fqn,
            si.package,
            n.type,
            n.visibility,
            e.edge_type,
            e.from_line
        FROM edges e
        JOIN symbol_index si ON e.to_symbol = si.symbol_id
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE e.from_symbol = {symbol_id}
          AND e.edge_type = 'call'
        ORDER BY si.fqn
        """

    @staticmethod
    def get_symbol_by_id_query(symbol_id: int) -> str:
        """
        Requête SQL pour récupérer un symbol par son ID.

        Args:
            symbol_id: ID du symbol

        Returns:
            Requête SQL pour le symbol
        """
        return f"""
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE si.symbol_id = {symbol_id}
        """

    @staticmethod
    def get_symbol_by_fqn_query(fqn: str) -> str:
        """
        Requête SQL pour récupérer un symbol par son FQN.

        Args:
            fqn: Fully Qualified Name

        Returns:
            Requête SQL pour le symbol
        """
        # Échapper les apostrophes dans le FQN
        fqn_escaped = fqn.replace("'", "''")
        return f"""
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE si.fqn = '{fqn_escaped}'
        """

    # ========================================================================
    # Requêtes de statistiques
    # ========================================================================

    @staticmethod
    def get_statistics_query() -> str:
        """
        Requête SQL pour récupérer les statistiques globales.

        Returns:
            Requête SQL pour les stats
        """
        return """
        SELECT
            'Total symbols' as metric,
            COUNT(*) as value
        FROM symbol_index

        UNION ALL

        SELECT
            'Total classes' as metric,
            COUNT(*) as value
        FROM nodes
        WHERE type = 'class'

        UNION ALL

        SELECT
            'Total methods' as metric,
            COUNT(*) as value
        FROM nodes
        WHERE type = 'method'

        UNION ALL

        SELECT
            'Custom symbols (open-auction-base + vpauto)' as metric,
            COUNT(*) as value
        FROM symbol_index
        WHERE package LIKE '%open-auction-base%'
           OR package LIKE '%vpauto%'

        UNION ALL

        SELECT
            'Total edges (calls)' as metric,
            COUNT(*) as value
        FROM edges
        WHERE edge_type = 'call'
        """

    @staticmethod
    def get_package_statistics_query() -> str:
        """
        Requête SQL pour récupérer les statistiques par package.

        Returns:
            Requête SQL pour les stats par package
        """
        return """
        SELECT
            si.package,
            COUNT(DISTINCT si.symbol_id) as total_symbols,
            SUM(CASE WHEN n.type = 'class' THEN 1 ELSE 0 END) as classes,
            SUM(CASE WHEN n.type = 'method' THEN 1 ELSE 0 END) as methods
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        WHERE si.package LIKE '%open-auction-base%'
           OR si.package LIKE '%vpauto%'
        GROUP BY si.package
        ORDER BY total_symbols DESC
        """

    @staticmethod
    def get_visibility_statistics_query() -> str:
        """
        Requête SQL pour récupérer les statistiques par visibility.

        Returns:
            Requête SQL pour les stats par visibility
        """
        return """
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
        """

    # ========================================================================
    # Requêtes pour calculer la criticité
    # ========================================================================

    @staticmethod
    def get_symbols_with_criticality_query() -> str:
        """
        Requête SQL pour récupérer les symbols avec leur score de criticité.

        Score = (100 si Controller) + (caller_count * 5) + (30 si public) + (15 si protected)

        Returns:
            Requête SQL pour les symbols avec criticité
        """
        return """
        SELECT
            si.symbol_id,
            si.fqn,
            si.uri,
            si.package,
            n.type,
            n.line,
            n.visibility,
            COUNT(DISTINCT e.id) as caller_count,
            (CASE
                WHEN si.fqn LIKE '%Controller%' AND n.type = 'class' THEN 100
                ELSE 0
            END) +
            (COUNT(DISTINCT e.id) * 5) +
            (CASE
                WHEN n.visibility = 'public' THEN 30
                WHEN n.visibility = 'protected' THEN 15
                ELSE 0
            END) as criticality_score
        FROM symbol_index si
        JOIN nodes n ON si.symbol_id = n.symbol
        LEFT JOIN edges e ON e.to_symbol = si.symbol_id
                         AND e.edge_type = 'call'
        WHERE (si.package LIKE '%open-auction-base%'
               OR si.package LIKE '%vpauto%')
        GROUP BY si.symbol_id, si.fqn, si.uri, si.package, n.type, n.line, n.visibility
        ORDER BY criticality_score DESC, si.fqn
        """

    # ========================================================================
    # Utilitaires
    # ========================================================================

    @staticmethod
    def format_query_for_mcp(query: str) -> str:
        """
        Formate une requête SQL pour l'outil MCP (enlève les retours à la ligne multiples).

        Args:
            query: Requête SQL multi-lignes

        Returns:
            Requête SQL sur une seule ligne logique
        """
        # Enlever les commentaires
        lines = [line.strip() for line in query.split('\n')
                 if line.strip() and not line.strip().startswith('--')]
        # Rejoindre avec un espace
        return ' '.join(lines)


# ========================================================================
# Exemples d'utilisation avec Claude Code
# ========================================================================

USAGE_EXAMPLES = """
# Exemples d'utilisation avec Claude Code MCP

## 1. Récupérer tous les symbols custom (limité à 10)

```python
accessor = MCPSQLiteAccessor()
query = accessor.get_custom_symbols_query(limit=10)

# Via Claude Code MCP tool:
# mcp__sqlite_db__read_query(query=query)
```

## 2. Récupérer les Controllers

```python
query = MCPSQLiteAccessor.get_controllers_query()
# mcp__sqlite_db__read_query(query=query)
```

## 3. Récupérer les méthodes "hot" (≥2 appelants)

```python
query = MCPSQLiteAccessor.get_hot_methods_query(min_callers=2)
# mcp__sqlite_db__read_query(query=query)
```

## 4. Récupérer les appelants d'un symbol

```python
symbol_id = 27074  # InvoiceServiceBase
query = MCPSQLiteAccessor.get_callers_query(symbol_id)
# mcp__sqlite_db__read_query(query=query)
```

## 5. Récupérer les statistiques

```python
query = MCPSQLiteAccessor.get_statistics_query()
# mcp__sqlite_db__read_query(query=query)
```

## 6. Récupérer symbols avec criticité

```python
query = MCPSQLiteAccessor.get_symbols_with_criticality_query()
# mcp__sqlite_db__read_query(query=query)
```

## 7. Rechercher un symbol par FQN

```python
fqn = "com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase"
query = MCPSQLiteAccessor.get_symbol_by_fqn_query(fqn)
# mcp__sqlite_db__read_query(query=query)
```
"""


if __name__ == "__main__":
    # Afficher les exemples
    print(USAGE_EXAMPLES)

    # Générer des exemples de requêtes
    accessor = MCPSQLiteAccessor()

    print("\n" + "="*70)
    print("Exemples de requêtes SQL générées:")
    print("="*70)

    print("\n1. Get custom symbols (10 premiers):")
    print(accessor.get_custom_symbols_query(limit=10))

    print("\n2. Get controllers:")
    print(accessor.get_controllers_query())

    print("\n3. Get hot methods (min 2 callers):")
    print(accessor.get_hot_methods_query(min_callers=2))

    print("\n4. Get statistics:")
    print(accessor.get_statistics_query())
