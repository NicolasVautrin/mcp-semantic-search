"""
Entity Detector - Détection des entités générées Axelor

Ce module identifie les entités (classes extends AuditableModel) et leurs méthodes générées
pour ajuster le calcul de criticité.

Stratégie:
1. Les entités Axelor ont des getters/setters GÉNÉRÉS automatiquement
2. Au lieu de scorer chaque getter individuellement, on score LA CLASSE
3. Le score de la classe = agrégation de tous les appels à ses méthodes
"""

from dataclasses import dataclass
from typing import List, Dict, Set, Optional


@dataclass
class EntityInfo:
    """Information sur une entité détectée"""
    symbol_id: int
    fqn: str
    package: str
    extends: str  # Ex: "AuditableModel"

    # Statistiques agrégées
    total_method_calls: int = 0  # Somme des appels à TOUTES ses méthodes
    method_count: int = 0  # Nombre de méthodes (getters/setters inclus)
    top_called_methods: List[Dict] = None  # Top 5 méthodes les plus appelées

    def __post_init__(self):
        if self.top_called_methods is None:
            self.top_called_methods = []

    def __str__(self):
        return (f"Entity: {self.fqn}\n"
                f"  Extends: {self.extends}\n"
                f"  Total calls: {self.total_method_calls}\n"
                f"  Methods: {self.method_count}")


class EntityDetector:
    """
    Détecteur d'entités générées Axelor.

    Utilise les edges avec edge_type='inheritance' pour identifier
    les classes qui étendent AuditableModel.
    """

    # Classes de base Axelor qui indiquent une entité générée
    ENTITY_BASE_CLASSES = [
        'com.axelor.auth.db.AuditableModel',
        'com.axelor.db.Model',
        'com.axelor.db.JpaModel'
    ]

    @staticmethod
    def is_generated_entity_class(parent_fqn: str) -> bool:
        """
        Vérifie si la classe parente indique une entité générée.

        Args:
            parent_fqn: FQN de la classe parente

        Returns:
            True si c'est une classe de base d'entité Axelor
        """
        return any(base in parent_fqn for base in EntityDetector.ENTITY_BASE_CLASSES)

    @staticmethod
    def is_entity_method(method_fqn: str, entity_fqn: str) -> bool:
        """
        Vérifie si une méthode appartient à une entité.

        Args:
            method_fqn: FQN de la méthode
            entity_fqn: FQN de l'entité

        Returns:
            True si la méthode appartient à l'entité
        """
        # La méthode commence par le FQN de l'entité
        return method_fqn.startswith(entity_fqn + '.')

    @staticmethod
    def create_entity_info_from_data(entity_data: Dict, method_calls: List[Dict]) -> EntityInfo:
        """
        Crée un EntityInfo à partir des données brutes.

        Args:
            entity_data: Dict avec symbol_id, fqn, package, extends
            method_calls: Liste des méthodes de l'entité avec leur caller_count

        Returns:
            EntityInfo avec statistiques agrégées
        """
        # Calculer le total des appels
        total_calls = sum(m.get('caller_count', 0) for m in method_calls)

        # Trier par nombre d'appels
        sorted_methods = sorted(
            method_calls,
            key=lambda m: m.get('caller_count', 0),
            reverse=True
        )

        # Top 5 méthodes
        top_methods = [
            {
                'method': m.get('fqn', '').split('.')[-1],  # Nom court
                'callers': m.get('caller_count', 0)
            }
            for m in sorted_methods[:5]
        ]

        return EntityInfo(
            symbol_id=entity_data.get('symbol_id'),
            fqn=entity_data.get('fqn'),
            package=entity_data.get('package'),
            extends=entity_data.get('extends', 'AuditableModel'),
            total_method_calls=total_calls,
            method_count=len(method_calls),
            top_called_methods=top_methods
        )

    @staticmethod
    def calculate_entity_criticality(entity: EntityInfo) -> float:
        """
        Calcule le score de criticité d'une entité.

        Formule pour entités:
        score = 50 (custom) +
                30 (si dans .db. package) +
                (total_method_calls / 10) (popularité agrégée)

        Args:
            entity: EntityInfo

        Returns:
            Score de criticité
        """
        score = 0.0

        # Module custom (toutes les entités détectées sont custom)
        score += 50

        # Entité JPA (package .db.)
        if '.db.' in entity.fqn:
            score += 30

        # Popularité agrégée (divisé par 10 pour éviter scores trop élevés)
        # Ex: 1000 appels total → +100 points
        score += entity.total_method_calls / 10

        return score

    @staticmethod
    def should_skip_entity_method(method_fqn: str, entity_fqns: Set[str]) -> bool:
        """
        Détermine si une méthode doit être skippée car c'est un getter/setter
        d'une entité générée.

        Args:
            method_fqn: FQN de la méthode
            entity_fqns: Set des FQN d'entités connues

        Returns:
            True si la méthode doit être exclue de l'indexation individuelle
        """
        # Vérifier si la méthode appartient à une entité
        for entity_fqn in entity_fqns:
            if method_fqn.startswith(entity_fqn + '.'):
                # C'est une méthode d'entité
                method_name = method_fqn.split('.')[-1].split('(')[0]

                # Exclure les getters/setters standards
                if (method_name.startswith('get') or
                    method_name.startswith('set') or
                    method_name.startswith('is')):

                    # Vérifier que ce n'est pas une méthode métier
                    business_patterns = [
                        'getOrCreate', 'getAll', 'getBy', 'generate',
                        'compute', 'calculate', 'find', 'search'
                    ]

                    if not any(pattern in method_name for pattern in business_patterns):
                        return True  # C'est un getter/setter trivial → skip

        return False


class EntityRegistry:
    """
    Registre des entités détectées dans la codebase.

    Permet de:
    1. Identifier rapidement si une classe est une entité
    2. Récupérer les statistiques d'une entité
    3. Vérifier si une méthode doit être skippée
    """

    def __init__(self):
        self.entities: Dict[int, EntityInfo] = {}  # symbol_id → EntityInfo
        self.entity_fqns: Set[str] = set()  # Set des FQN d'entités

    def add_entity(self, entity: EntityInfo):
        """Ajoute une entité au registre"""
        self.entities[entity.symbol_id] = entity
        self.entity_fqns.add(entity.fqn)

    def is_entity(self, symbol_id: int) -> bool:
        """Vérifie si un symbol est une entité"""
        return symbol_id in self.entities

    def is_entity_by_fqn(self, fqn: str) -> bool:
        """Vérifie si un FQN est une entité"""
        return fqn in self.entity_fqns

    def get_entity(self, symbol_id: int) -> Optional[EntityInfo]:
        """Récupère une entité par son symbol_id"""
        return self.entities.get(symbol_id)

    def should_skip_method(self, method_fqn: str) -> bool:
        """Vérifie si une méthode doit être skippée"""
        return EntityDetector.should_skip_entity_method(method_fqn, self.entity_fqns)

    def get_statistics(self) -> Dict:
        """Retourne des statistiques sur les entités"""
        if not self.entities:
            return {
                'total_entities': 0,
                'total_methods': 0,
                'total_calls': 0
            }

        total_methods = sum(e.method_count for e in self.entities.values())
        total_calls = sum(e.total_method_calls for e in self.entities.values())

        # Top 10 entités les plus utilisées
        top_entities = sorted(
            self.entities.values(),
            key=lambda e: e.total_method_calls,
            reverse=True
        )[:10]

        return {
            'total_entities': len(self.entities),
            'total_methods': total_methods,
            'total_calls': total_calls,
            'avg_methods_per_entity': total_methods / len(self.entities),
            'avg_calls_per_entity': total_calls / len(self.entities),
            'top_entities': [
                {
                    'fqn': e.fqn,
                    'total_calls': e.total_method_calls,
                    'method_count': e.method_count
                }
                for e in top_entities
            ]
        }

    def __len__(self):
        return len(self.entities)

    def __str__(self):
        stats = self.get_statistics()
        return (f"EntityRegistry: {stats['total_entities']} entities\n"
                f"  Total methods: {stats['total_methods']}\n"
                f"  Total calls: {stats['total_calls']}\n"
                f"  Avg methods/entity: {stats['avg_methods_per_entity']:.1f}\n"
                f"  Avg calls/entity: {stats['avg_calls_per_entity']:.1f}")


# ============================================================================
# Requêtes SQL pour MCP SQLite
# ============================================================================

def get_entities_query() -> str:
    """
    Requête SQL pour récupérer toutes les entités (classes extends AuditableModel).

    Returns:
        Requête SQL à exécuter via mcp__sqlite_db__read_query
    """
    return """
    SELECT DISTINCT
        si_from.symbol_id,
        si_from.fqn,
        si_from.package,
        si_to.fqn as extends
    FROM edges e
    JOIN symbol_index si_from ON e.from_symbol = si_from.symbol_id
    JOIN symbol_index si_to ON e.to_symbol = si_to.symbol_id
    WHERE e.edge_type = 'inheritance'
      AND (si_from.package LIKE '%open-auction-base%'
           OR si_from.package LIKE '%vpauto%')
      AND (si_to.fqn LIKE '%AuditableModel%'
           OR si_to.fqn LIKE '%Model%')
    ORDER BY si_from.fqn
    """


def get_entity_methods_query(entity_fqn: str) -> str:
    """
    Requête SQL pour récupérer toutes les méthodes d'une entité avec leur caller_count.

    Args:
        entity_fqn: FQN de l'entité

    Returns:
        Requête SQL
    """
    entity_fqn_escaped = entity_fqn.replace("'", "''")
    return f"""
    SELECT
        si.symbol_id,
        si.fqn,
        n.type,
        COUNT(DISTINCT e.id) as caller_count
    FROM symbol_index si
    JOIN nodes n ON si.symbol_id = n.symbol
    LEFT JOIN edges e ON e.to_symbol = si.symbol_id
                     AND e.edge_type = 'call'
    WHERE si.fqn LIKE '{entity_fqn_escaped}.%'
      AND n.type = 'method'
    GROUP BY si.symbol_id, si.fqn, n.type
    ORDER BY caller_count DESC
    """


if __name__ == "__main__":
    # Exemple d'utilisation
    print("Entity Detector - Requêtes SQL")
    print("=" * 80)
    print()
    print("1. Récupérer toutes les entités:")
    print(get_entities_query())
    print()
    print("2. Récupérer les méthodes d'une entité:")
    print(get_entity_methods_query("com.axelor.apps.openauction.db.Lot"))
