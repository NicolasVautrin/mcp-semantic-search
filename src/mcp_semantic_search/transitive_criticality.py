"""
Transitive Criticality - Calcul de la criticité transitive via les types de retour

Principe:
Si un getter retourne une entité et est appelé N fois,
alors l'entité retournée gagne N points de criticité indirecte.

Exemple:
- Lot.getAuctionLine() appelée 188 fois → AuctionLine gagne +188 points
- Lot.getMissionHeader() appelée 149 fois → MissionHeader gagne +149 points

Cela permet d'identifier les entités critiques même si elles n'ont pas
beaucoup de getters appelés directement.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set
from collections import defaultdict


@dataclass
class TransitiveCriticality:
    """Criticité transitive d'une entité"""
    entity_fqn: str
    entity_symbol_id: int = None

    # Criticité directe (appels à ses propres méthodes)
    direct_calls: int = 0

    # Criticité indirecte via return types (getters qui retournent cette entité)
    indirect_calls_as_return: int = 0

    # Criticité indirecte via arguments (méthodes qui prennent cette entité en paramètre)
    indirect_calls_as_argument: int = 0

    # Détails des références indirectes par return
    referenced_by_returns: List[Dict] = field(default_factory=list)

    # Détails des références indirectes par arguments
    referenced_by_arguments: List[Dict] = field(default_factory=list)

    @property
    def total_indirect_calls(self) -> int:
        """Total de la criticité indirecte"""
        return self.indirect_calls_as_return + self.indirect_calls_as_argument

    @property
    def total_criticality(self) -> int:
        """Criticité totale = directe + indirecte (returns + arguments)"""
        return self.direct_calls + self.total_indirect_calls

    def add_return_reference(self, getter_fqn: str, call_count: int):
        """Ajoute une référence indirecte via return type"""
        self.referenced_by_returns.append({
            'getter': getter_fqn,
            'calls': call_count
        })
        self.indirect_calls_as_return += call_count

    def add_argument_reference(self, method_fqn: str, call_count: int):
        """Ajoute une référence indirecte via argument"""
        self.referenced_by_arguments.append({
            'method': method_fqn,
            'calls': call_count
        })
        self.indirect_calls_as_argument += call_count

    def __str__(self):
        return (f"Entity: {self.entity_fqn}\n"
                f"  Direct calls: {self.direct_calls}\n"
                f"  Indirect (returns): {self.indirect_calls_as_return} "
                f"(via {len(self.referenced_by_returns)} getters)\n"
                f"  Indirect (arguments): {self.indirect_calls_as_argument} "
                f"(via {len(self.referenced_by_arguments)} methods)\n"
                f"  TOTAL: {self.total_criticality}")


class TransitiveCriticalityCalculator:
    """
    Calculateur de criticité transitive.

    Workflow:
    1. Récupérer tous les getters avec leur type de retour et call_count
    2. Pour chaque entité retournée, accumuler les call_counts
    3. Combiner avec la criticité directe de l'entité
    """

    def __init__(self):
        # entity_fqn → TransitiveCriticality
        self.entities: Dict[str, TransitiveCriticality] = {}

    def add_getter_return_type(self, getter_fqn: str, return_type_fqn: str, call_count: int):
        """
        Ajoute l'information qu'un getter retourne un type avec N appels.

        Args:
            getter_fqn: FQN du getter
            return_type_fqn: FQN du type de retour
            call_count: Nombre d'appels au getter
        """
        # Ignorer les types primitifs et collections génériques
        if self._is_primitive_or_generic(return_type_fqn):
            return

        # Créer l'entité si elle n'existe pas
        if return_type_fqn not in self.entities:
            self.entities[return_type_fqn] = TransitiveCriticality(
                entity_fqn=return_type_fqn
            )

        # Ajouter la référence indirecte via return
        self.entities[return_type_fqn].add_return_reference(getter_fqn, call_count)

    def add_method_argument_type(self, method_fqn: str, argument_type_fqn: str, call_count: int):
        """
        Ajoute l'information qu'une méthode prend un type en argument avec N appels.

        Args:
            method_fqn: FQN de la méthode
            argument_type_fqn: FQN du type d'argument
            call_count: Nombre d'appels à la méthode
        """
        # Ignorer les types primitifs et collections génériques
        if self._is_primitive_or_generic(argument_type_fqn):
            return

        # Créer l'entité si elle n'existe pas
        if argument_type_fqn not in self.entities:
            self.entities[argument_type_fqn] = TransitiveCriticality(
                entity_fqn=argument_type_fqn
            )

        # Ajouter la référence indirecte via argument
        self.entities[argument_type_fqn].add_argument_reference(method_fqn, call_count)

    def set_direct_calls(self, entity_fqn: str, direct_calls: int, symbol_id: int = None):
        """
        Définit les appels directs pour une entité.

        Args:
            entity_fqn: FQN de l'entité
            direct_calls: Nombre d'appels directs à ses méthodes
            symbol_id: Symbol ID optionnel
        """
        if entity_fqn not in self.entities:
            self.entities[entity_fqn] = TransitiveCriticality(
                entity_fqn=entity_fqn,
                entity_symbol_id=symbol_id
            )

        self.entities[entity_fqn].direct_calls = direct_calls
        self.entities[entity_fqn].entity_symbol_id = symbol_id

    def get_entity_criticality(self, entity_fqn: str) -> TransitiveCriticality:
        """Récupère la criticité d'une entité"""
        return self.entities.get(entity_fqn)

    def get_top_entities(self, n: int = 20, by: str = 'total') -> List[TransitiveCriticality]:
        """
        Récupère les top N entités par criticité.

        Args:
            n: Nombre d'entités à retourner
            by: 'total', 'direct', 'indirect'

        Returns:
            Liste des top entités
        """
        if by == 'total':
            key = lambda e: e.total_criticality
        elif by == 'direct':
            key = lambda e: e.direct_calls
        elif by == 'indirect':
            key = lambda e: e.indirect_calls
        else:
            raise ValueError(f"Invalid 'by' parameter: {by}")

        return sorted(self.entities.values(), key=key, reverse=True)[:n]

    def get_statistics(self) -> Dict:
        """Retourne des statistiques globales"""
        total_entities = len(self.entities)
        total_direct = sum(e.direct_calls for e in self.entities.values())
        total_indirect_returns = sum(e.indirect_calls_as_return for e in self.entities.values())
        total_indirect_arguments = sum(e.indirect_calls_as_argument for e in self.entities.values())
        total_indirect = total_indirect_returns + total_indirect_arguments

        # Entités avec seulement criticité indirecte (jamais appelées directement)
        indirect_only = [e for e in self.entities.values() if e.direct_calls == 0 and e.total_indirect_calls > 0]

        return {
            'total_entities': total_entities,
            'total_direct_calls': total_direct,
            'total_indirect_returns': total_indirect_returns,
            'total_indirect_arguments': total_indirect_arguments,
            'total_indirect_calls': total_indirect,
            'total_criticality': total_direct + total_indirect,
            'indirect_only_count': len(indirect_only),
            'avg_direct_per_entity': total_direct / total_entities if total_entities > 0 else 0,
            'avg_indirect_per_entity': total_indirect / total_entities if total_entities > 0 else 0
        }

    def normalize_scores(self, min_score: int = 1, max_score: int = 1000) -> Dict[str, int]:
        """
        Normalise les scores de criticité sur une échelle de min_score à max_score.

        Utilise la normalisation min-max:
        normalized = min_score + (score - min_value) / (max_value - min_value) * (max_score - min_score)

        Args:
            min_score: Score minimum de l'échelle (défaut: 1)
            max_score: Score maximum de l'échelle (défaut: 1000)

        Returns:
            Dict[entity_fqn, normalized_score]
        """
        if not self.entities:
            return {}

        # Trouver le min et max des scores bruts
        scores = [e.total_criticality for e in self.entities.values()]
        min_value = min(scores)
        max_value = max(scores)

        # Si tous les scores sont identiques, retourner le score moyen
        if max_value == min_value:
            mid_score = (min_score + max_score) // 2
            return {fqn: mid_score for fqn in self.entities.keys()}

        # Normaliser chaque score
        normalized = {}
        for fqn, entity in self.entities.items():
            raw_score = entity.total_criticality
            norm_score = min_score + (raw_score - min_value) / (max_value - min_value) * (max_score - min_score)
            normalized[fqn] = int(round(norm_score))

        return normalized

    @staticmethod
    def _is_primitive_or_generic(type_fqn: str) -> bool:
        """
        Vérifie si un type est primitif ou une collection générique.

        Args:
            type_fqn: FQN du type

        Returns:
            True si c'est un type à ignorer
        """
        # Types primitifs Java
        primitives = [
            'java.lang.String',
            'java.lang.Long',
            'java.lang.Integer',
            'java.lang.Boolean',
            'java.lang.Double',
            'java.lang.Float',
            'java.lang.BigDecimal',
            'java.time.LocalDate',
            'java.time.LocalDateTime',
            'java.time.ZonedDateTime'
        ]

        # Collections génériques
        collections = [
            'java.util.List',
            'java.util.Set',
            'java.util.Map',
            'java.util.Collection'
        ]

        return any(type_fqn.startswith(p) for p in primitives + collections)

    def calculate_adjusted_score(self, entity_fqn: str, base_score: float, weight_indirect: float = 0.5) -> float:
        """
        Calcule un score ajusté incluant la criticité transitive.

        Args:
            entity_fqn: FQN de l'entité
            base_score: Score de base (criticité directe)
            weight_indirect: Poids de la criticité indirecte (0.0 à 1.0)

        Returns:
            Score ajusté
        """
        entity = self.get_entity_criticality(entity_fqn)
        if not entity:
            return base_score

        # Score ajusté = base + (indirect_calls × weight × facteur)
        # Facteur de 0.1 pour éviter que l'indirect domine trop
        indirect_bonus = (entity.indirect_calls * weight_indirect * 0.1)

        return base_score + indirect_bonus


# ============================================================================
# Requêtes SQL pour MCP SQLite
# ============================================================================

def get_all_getters_with_return_types_query() -> str:
    """
    Requête SQL pour récupérer tous les getters avec leur type de retour
    et le nombre d'appels.

    Returns:
        Requête SQL à exécuter via mcp__sqlite_db__read_query
    """
    return """
    SELECT
        si_from.fqn as return_type,
        si_to.fqn as getter_fqn,
        si_to.symbol_id as getter_symbol_id,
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
      AND (si_to.fqn LIKE '%.get%()'
           OR si_to.fqn LIKE '%.is%()')
    GROUP BY si_from.fqn, si_to.fqn, si_to.symbol_id
    HAVING call_count > 0
    ORDER BY call_count DESC
    """


def get_all_methods_with_argument_types_query() -> str:
    """
    Requête SQL pour récupérer toutes les méthodes avec leurs types d'arguments
    et le nombre d'appels.

    Returns:
        Requête SQL à exécuter via mcp__sqlite_db__read_query
    """
    return """
    SELECT
        si_from.fqn as argument_type,
        si_to.fqn as method_fqn,
        si_to.symbol_id as method_symbol_id,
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
      AND si_from.fqn NOT LIKE 'java.lang%'
      AND si_from.fqn NOT LIKE 'java.util%'
      AND si_from.fqn NOT LIKE 'java.time%'
      AND si_from.fqn NOT LIKE 'java.math%'
    GROUP BY si_from.fqn, si_to.fqn, si_to.symbol_id
    HAVING call_count > 0
    ORDER BY call_count DESC
    """


def get_getters_for_entity_query(entity_fqn: str) -> str:
    """
    Requête SQL pour récupérer tous les getters qui retournent une entité spécifique.

    Args:
        entity_fqn: FQN de l'entité

    Returns:
        Requête SQL
    """
    entity_escaped = entity_fqn.replace("'", "''")
    return f"""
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
      AND si_from.fqn = '{entity_escaped}'
    GROUP BY si_from.fqn, si_to.fqn
    HAVING call_count > 0
    ORDER BY call_count DESC
    """


def format_transitive_report(calculator: TransitiveCriticalityCalculator, top_n: int = 20, show_normalized: bool = True) -> str:
    """
    Formate un rapport lisible de criticité transitive.

    Args:
        calculator: TransitiveCriticalityCalculator avec données
        top_n: Nombre d'entités à afficher
        show_normalized: Si True, affiche les scores normalisés (1-1000)

    Returns:
        Rapport formaté
    """
    lines = []
    lines.append("=" * 80)
    lines.append("ANALYSE DE CRITICITÉ TRANSITIVE")
    lines.append("=" * 80)
    lines.append("")

    # Statistiques globales
    stats = calculator.get_statistics()
    lines.append("Statistiques Globales:")
    lines.append(f"  Entités analysées: {stats['total_entities']}")
    lines.append(f"  Appels directs totaux: {stats['total_direct_calls']:,}")
    lines.append(f"  Appels indirects (returns): {stats['total_indirect_returns']:,}")
    lines.append(f"  Appels indirects (arguments): {stats['total_indirect_arguments']:,}")
    lines.append(f"  Appels indirects totaux: {stats['total_indirect_calls']:,}")
    lines.append(f"  Criticité totale: {stats['total_criticality']:,}")
    lines.append(f"  Entités indirectes uniquement: {stats['indirect_only_count']}")
    lines.append("")

    # Normaliser les scores si demandé
    normalized_scores = {}
    if show_normalized:
        normalized_scores = calculator.normalize_scores(min_score=1, max_score=1000)
        lines.append("Échelle de Criticité Normalisée: 1-1000")
        lines.append("  (1 = moins critique, 1000 = plus critique)")
        lines.append("")

    # Top par criticité totale
    lines.append(f"Top {top_n} Entités (Criticité Totale):")
    lines.append("-" * 80)

    top_total = calculator.get_top_entities(top_n, by='total')
    for i, entity in enumerate(top_total, 1):
        entity_name = entity.entity_fqn.split('.')[-1]

        # Afficher le nom avec score normalisé si disponible
        if show_normalized and entity.entity_fqn in normalized_scores:
            norm_score = normalized_scores[entity.entity_fqn]
            lines.append(f"{i:2d}. {entity_name} [Score: {norm_score}/1000]")
        else:
            lines.append(f"{i:2d}. {entity_name}")

        lines.append(f"    Direct: {entity.direct_calls:,} | "
                    f"Returns: {entity.indirect_calls_as_return:,} | "
                    f"Arguments: {entity.indirect_calls_as_argument:,} | "
                    f"TOTAL: {entity.total_criticality:,}")

        # Références par returns (getters)
        if entity.referenced_by_returns:
            lines.append(f"    Retournée par {len(entity.referenced_by_returns)} getters:")
            for ref in entity.referenced_by_returns[:3]:  # Top 3
                getter_short = ref['getter'].split('.')[-1]
                lines.append(f"      - {getter_short}: {ref['calls']} appels")
            if len(entity.referenced_by_returns) > 3:
                lines.append(f"      ... et {len(entity.referenced_by_returns) - 3} autres")

        # Références par arguments (méthodes)
        if entity.referenced_by_arguments:
            lines.append(f"    Utilisée en argument par {len(entity.referenced_by_arguments)} méthodes:")
            for ref in entity.referenced_by_arguments[:3]:  # Top 3
                method_short = ref['method'].split('.')[-1]
                lines.append(f"      - {method_short}: {ref['calls']} appels")
            if len(entity.referenced_by_arguments) > 3:
                lines.append(f"      ... et {len(entity.referenced_by_arguments) - 3} autres")

        lines.append("")

    lines.append("=" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # Exemple d'utilisation
    print("Transitive Criticality Calculator")
    print("=" * 80)
    print()
    print("Requête SQL pour récupérer les getters avec types de retour:")
    print()
    print(get_all_getters_with_return_types_query())
