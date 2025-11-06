"""
Method Criticality - Calcul de la criticite des methodes avec bonus entites

Principe:
Une methode gagne un bonus si elle manipule des entites critiques
(via arguments ou type de retour).

Exemple:
createInvoice(Lot lot, Partner partner) appellee 12 fois
- Score base: 80 (Service public)
- Caller count: 12 × 5 = 60 points
- Bonus Lot (1000/1000): 1000 × 0.05 = 50 points
- Bonus Partner (435/1000): 435 × 0.05 = 21.75 points
- Total: 80 + 60 + 71.75 = 211.75 points
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class MethodCriticality:
    """Criticite d'une methode avec bonus entites (ponderes differemment)"""
    method_fqn: str
    symbol_id: int = None

    # Composantes du score
    base_score: float = 0  # Score de base (type: Controller, Service, etc.)
    caller_count: int = 0  # Nombre d'appelants

    # Bonus entites (separes par type)
    entities_created: List[Dict] = None  # Entites creees (constructor calls)
    entities_arguments: List[Dict] = None  # Entites en arguments
    entities_returned: List[Dict] = None  # Entites retournees

    constructor_bonus: float = 0  # Bonus creation (poids 0.10)
    argument_bonus: float = 0  # Bonus arguments (poids 0.05)
    return_bonus: float = 0  # Bonus return (poids 0.02)

    def __post_init__(self):
        if self.entities_created is None:
            self.entities_created = []
        if self.entities_arguments is None:
            self.entities_arguments = []
        if self.entities_returned is None:
            self.entities_returned = []

    @property
    def caller_score(self) -> float:
        """Score lie aux appelants"""
        return self.caller_count * 5

    @property
    def entity_bonus(self) -> float:
        """Bonus total des entites (somme des 3 bonus)"""
        return self.constructor_bonus + self.argument_bonus + self.return_bonus

    @property
    def total_score(self) -> float:
        """Score total = base + callers + bonus entites"""
        return self.base_score + self.caller_score + self.entity_bonus

    def __str__(self):
        return (f"Method: {self.method_fqn}\n"
                f"  Base score: {self.base_score:.1f}\n"
                f"  Caller score: {self.caller_score:.1f} ({self.caller_count} callers)\n"
                f"  Constructor bonus: {self.constructor_bonus:.1f} ({len(self.entities_created)} created)\n"
                f"  Argument bonus: {self.argument_bonus:.1f} ({len(self.entities_arguments)} args)\n"
                f"  Return bonus: {self.return_bonus:.1f} ({len(self.entities_returned)} returned)\n"
                f"  TOTAL: {self.total_score:.1f}")


class MethodCriticalityCalculator:
    """
    Calculateur de criticite pour les methodes.

    Utilise les scores normalises des entites pour donner un bonus
    aux methodes qui manipulent des entites critiques.

    Ponderations differentes selon le type d'utilisation:
    - Constructor calls (creation): poids 0.10 (plus important)
    - Arguments (manipulation): poids 0.05 (intermediaire)
    - Return type (lecture): poids 0.02 (moins important)
    """

    # Poids pour les bonus entites (ponderation differente selon usage)
    CONSTRUCTOR_CALL_BONUS_WEIGHT = 0.10  # Creation d'entites (double)
    ARGUMENT_BONUS_WEIGHT = 0.05  # Arguments (actuel, inchange)
    RETURN_BONUS_WEIGHT = 0.02  # Return type (reduit de moitie)

    # Seuil: ne compter que les entites vraiment critiques
    ENTITY_CRITICAL_THRESHOLD = 500  # Score normalise >= 500

    def __init__(self, entity_scores_normalized: Dict[str, int]):
        """
        Initialise le calculateur.

        Args:
            entity_scores_normalized: Dict[entity_fqn, normalized_score]
                                     Scores normalises (1-1000) des entites
        """
        self.entity_scores = entity_scores_normalized

    def calculate_method_criticality(
        self,
        method_fqn: str,
        base_score: float,
        caller_count: int,
        argument_types: List[str],
        return_type: Optional[str] = None,
        constructor_calls: Optional[List[str]] = None,
        symbol_id: Optional[int] = None
    ) -> MethodCriticality:
        """
        Calcule la criticite d'une methode avec bonus differencies.

        Args:
            method_fqn: FQN de la methode
            base_score: Score de base (type: Controller, Service, etc.)
            caller_count: Nombre d'appelants
            argument_types: Liste des FQN des types d'arguments
            return_type: FQN du type de retour (optional)
            constructor_calls: Liste des FQN des constructeurs appeles (optional)
            symbol_id: Symbol ID (optional)

        Returns:
            MethodCriticality avec scores calcules
        """
        entities_created = []
        entities_arguments = []
        entities_returned = []

        constructor_bonus = 0.0
        argument_bonus = 0.0
        return_bonus = 0.0

        # 1. Bonus CONSTRUCTOR CALLS (poids 0.10 - le plus important)
        if constructor_calls:
            for constructor_fqn in constructor_calls:
                # Extraire le type d'entite depuis Constructor FQN
                # Ex: "com.axelor.apps.openauction.db.Invoice.<init>()" -> "com.axelor.apps.openauction.db.Invoice"
                entity_fqn = constructor_fqn.replace('.<init>()', '').split('(')[0]

                if entity_fqn in self.entity_scores:
                    entity_score = self.entity_scores[entity_fqn]

                    if entity_score >= self.ENTITY_CRITICAL_THRESHOLD:
                        bonus = entity_score * self.CONSTRUCTOR_CALL_BONUS_WEIGHT
                        constructor_bonus += bonus

                        entities_created.append({
                            'entity_fqn': entity_fqn,
                            'entity_score': entity_score,
                            'bonus': bonus
                        })

        # 2. Bonus ARGUMENTS (poids 0.05 - intermediaire)
        for arg_type in argument_types:
            if arg_type and arg_type in self.entity_scores:
                entity_score = self.entity_scores[arg_type]

                if entity_score >= self.ENTITY_CRITICAL_THRESHOLD:
                    bonus = entity_score * self.ARGUMENT_BONUS_WEIGHT
                    argument_bonus += bonus

                    entities_arguments.append({
                        'entity_fqn': arg_type,
                        'entity_score': entity_score,
                        'bonus': bonus
                    })

        # 3. Bonus RETURN TYPE (poids 0.02 - le moins important)
        if return_type and return_type in self.entity_scores:
            entity_score = self.entity_scores[return_type]

            if entity_score >= self.ENTITY_CRITICAL_THRESHOLD:
                bonus = entity_score * self.RETURN_BONUS_WEIGHT
                return_bonus += bonus

                entities_returned.append({
                    'entity_fqn': return_type,
                    'entity_score': entity_score,
                    'bonus': bonus
                })

        return MethodCriticality(
            method_fqn=method_fqn,
            symbol_id=symbol_id,
            base_score=base_score,
            caller_count=caller_count,
            entities_created=entities_created,
            entities_arguments=entities_arguments,
            entities_returned=entities_returned,
            constructor_bonus=constructor_bonus,
            argument_bonus=argument_bonus,
            return_bonus=return_bonus
        )

    def get_entity_bonus_details(self, method: MethodCriticality) -> str:
        """
        Retourne les details des bonus entites pour une methode (separes par type).

        Args:
            method: MethodCriticality

        Returns:
            String formatte avec details
        """
        total_entities = len(method.entities_created) + len(method.entities_arguments) + len(method.entities_returned)

        if total_entities == 0:
            return "Aucune entite critique manipulee"

        lines = []

        # Constructor calls
        if method.entities_created:
            lines.append(f"Entites CREEES (poids 0.10) - {len(method.entities_created)}:")
            for entity_info in method.entities_created:
                entity_name = entity_info['entity_fqn'].split('.')[-1]
                lines.append(
                    f"  - new {entity_name}(): score {entity_info['entity_score']}/1000 "
                    f"-> +{entity_info['bonus']:.1f} bonus"
                )

        # Arguments
        if method.entities_arguments:
            lines.append(f"Entites en ARGUMENTS (poids 0.05) - {len(method.entities_arguments)}:")
            for entity_info in method.entities_arguments:
                entity_name = entity_info['entity_fqn'].split('.')[-1]
                lines.append(
                    f"  - {entity_name} (arg): score {entity_info['entity_score']}/1000 "
                    f"-> +{entity_info['bonus']:.1f} bonus"
                )

        # Return type
        if method.entities_returned:
            lines.append(f"Entites RETOURNEES (poids 0.02) - {len(method.entities_returned)}:")
            for entity_info in method.entities_returned:
                entity_name = entity_info['entity_fqn'].split('.')[-1]
                lines.append(
                    f"  - {entity_name} (return): score {entity_info['entity_score']}/1000 "
                    f"-> +{entity_info['bonus']:.1f} bonus"
                )

        lines.append("")
        lines.append(f"Constructor bonus: +{method.constructor_bonus:.1f}")
        lines.append(f"Argument bonus: +{method.argument_bonus:.1f}")
        lines.append(f"Return bonus: +{method.return_bonus:.1f}")
        lines.append(f"BONUS TOTAL: +{method.entity_bonus:.1f} points")

        return "\n".join(lines)


# ============================================================================
# Requetes SQL pour MCP SQLite
# ============================================================================

def get_methods_with_types_query() -> str:
    """
    Requete SQL pour recuperer les methodes avec leurs types (arguments + return).

    Returns:
        Requete SQL a executer via mcp__sqlite_db__read_query
    """
    return """
    SELECT DISTINCT
        si.symbol_id,
        si.fqn as method_fqn,
        si.package,
        n.type as node_type,
        COUNT(DISTINCT e_calls.id) as caller_count
    FROM symbol_index si
    JOIN nodes n ON si.symbol_id = n.symbol
    LEFT JOIN edges e_calls ON e_calls.to_symbol = si.symbol_id
                            AND e_calls.edge_type = 'call'
    WHERE n.type = 'method'
      AND (si.package LIKE '%open-auction-base%'
           OR si.package LIKE '%vpauto%')
    GROUP BY si.symbol_id, si.fqn, si.package, n.type
    ORDER BY caller_count DESC
    """


def get_method_argument_types_query(method_symbol_id: int) -> str:
    """
    Requete SQL pour recuperer les types d'arguments d'une methode.

    Args:
        method_symbol_id: Symbol ID de la methode

    Returns:
        Requete SQL
    """
    return f"""
    SELECT
        si_arg.fqn as argument_type,
        e.kind
    FROM edges e
    JOIN symbol_index si_arg ON e.from_symbol = si_arg.symbol_id
    WHERE e.to_symbol = {method_symbol_id}
      AND e.edge_type = 'member_of'
      AND e.kind = 'argument'
    ORDER BY si_arg.fqn
    """


def get_method_return_type_query(method_symbol_id: int) -> str:
    """
    Requete SQL pour recuperer le type de retour d'une methode.

    Args:
        method_symbol_id: Symbol ID de la methode

    Returns:
        Requete SQL
    """
    return f"""
    SELECT
        si_ret.fqn as return_type
    FROM edges e
    JOIN symbol_index si_ret ON e.from_symbol = si_ret.symbol_id
    WHERE e.to_symbol = {method_symbol_id}
      AND e.edge_type = 'member_of'
      AND e.kind = 'return'
    LIMIT 1
    """


def get_method_constructor_calls_query(method_symbol_id: int) -> str:
    """
    Requete SQL pour recuperer les constructeurs appeles par une methode (new X()).

    Args:
        method_symbol_id: Symbol ID de la methode

    Returns:
        Requete SQL
    """
    return f"""
    SELECT DISTINCT
        si_constructor.fqn as constructor_fqn
    FROM edges e
    JOIN symbol_index si_constructor ON e.to_symbol = si_constructor.symbol_id
    WHERE e.from_symbol = {method_symbol_id}
      AND e.edge_type = 'call'
      AND e.kind = 'new'
      AND si_constructor.fqn LIKE '%.<init>%'
    ORDER BY si_constructor.fqn
    """


def format_method_criticality_report(
    methods: List[MethodCriticality],
    top_n: int = 20
) -> str:
    """
    Formate un rapport de criticite des methodes.

    Args:
        methods: Liste de MethodCriticality
        top_n: Nombre de methodes a afficher

    Returns:
        Rapport formate
    """
    lines = []
    lines.append("=" * 80)
    lines.append("ANALYSE DE CRITICITE DES METHODES")
    lines.append("(avec bonus entites critiques)")
    lines.append("=" * 80)
    lines.append("")

    # Statistiques globales
    total_methods = len(methods)
    methods_with_bonus = sum(1 for m in methods if m.entity_bonus > 0)
    avg_bonus = sum(m.entity_bonus for m in methods) / total_methods if total_methods > 0 else 0

    lines.append("Statistiques Globales:")
    lines.append(f"  Methodes analysees: {total_methods}")
    lines.append(f"  Methodes avec bonus entites: {methods_with_bonus}")
    lines.append(f"  Bonus moyen: {avg_bonus:.2f} points")
    lines.append("")

    # Configuration
    lines.append("Configuration (poids differencies):")
    lines.append(f"  Constructor calls: {MethodCriticalityCalculator.CONSTRUCTOR_CALL_BONUS_WEIGHT} (creation)")
    lines.append(f"  Arguments: {MethodCriticalityCalculator.ARGUMENT_BONUS_WEIGHT} (manipulation)")
    lines.append(f"  Return type: {MethodCriticalityCalculator.RETURN_BONUS_WEIGHT} (lecture)")
    lines.append(f"  Seuil entite critique: {MethodCriticalityCalculator.ENTITY_CRITICAL_THRESHOLD}/1000")
    lines.append("")

    # Statistiques par type
    methods_with_constructor = sum(1 for m in methods if m.constructor_bonus > 0)
    methods_with_arguments = sum(1 for m in methods if m.argument_bonus > 0)
    methods_with_return = sum(1 for m in methods if m.return_bonus > 0)

    lines.append("Statistiques par Type:")
    lines.append(f"  Methodes creant des entites: {methods_with_constructor}")
    lines.append(f"  Methodes avec arguments critiques: {methods_with_arguments}")
    lines.append(f"  Methodes retournant entites: {methods_with_return}")
    lines.append("")

    # Top methodes
    lines.append(f"Top {top_n} Methodes (Score Total):")
    lines.append("-" * 80)

    # Trier par score total
    sorted_methods = sorted(methods, key=lambda m: m.total_score, reverse=True)[:top_n]

    for i, method in enumerate(sorted_methods, 1):
        method_name = method.method_fqn.split('.')[-1]

        lines.append(f"{i:2d}. {method_name}")
        lines.append(f"    Base: {method.base_score:.0f} | "
                    f"Callers: {method.caller_score:.0f} ({method.caller_count}) | "
                    f"Bonus: {method.entity_bonus:.1f} | "
                    f"TOTAL: {method.total_score:.1f}")

        # Details des entites par type
        total_entities = len(method.entities_created) + len(method.entities_arguments) + len(method.entities_returned)

        if total_entities > 0:
            entity_details = []
            if method.entities_created:
                entity_details.append(f"{len(method.entities_created)} creees")
            if method.entities_arguments:
                entity_details.append(f"{len(method.entities_arguments)} args")
            if method.entities_returned:
                entity_details.append(f"{len(method.entities_returned)} return")

            lines.append(f"    Entites: {', '.join(entity_details)}")

            # Afficher top 3 toutes categories confondues
            all_entities = []
            all_entities.extend([{'name': e['entity_fqn'].split('.')[-1],
                                 'score': e['entity_score'],
                                 'bonus': e['bonus'],
                                 'type': 'new'} for e in method.entities_created])
            all_entities.extend([{'name': e['entity_fqn'].split('.')[-1],
                                 'score': e['entity_score'],
                                 'bonus': e['bonus'],
                                 'type': 'arg'} for e in method.entities_arguments])
            all_entities.extend([{'name': e['entity_fqn'].split('.')[-1],
                                 'score': e['entity_score'],
                                 'bonus': e['bonus'],
                                 'type': 'ret'} for e in method.entities_returned])

            all_entities = sorted(all_entities, key=lambda e: e['bonus'], reverse=True)[:3]

            for entity in all_entities:
                lines.append(f"      - {entity['name']} ({entity['type']}): "
                           f"{entity['score']}/1000 -> +{entity['bonus']:.1f}")

        lines.append("")

    lines.append("=" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # Exemple d'utilisation
    print("Method Criticality Calculator")
    print("=" * 80)
    print()
    print("Configuration:")
    print(f"  Poids bonus entites: {MethodCriticalityCalculator.ENTITY_BONUS_WEIGHT}")
    print(f"  Seuil entite critique: {MethodCriticalityCalculator.ENTITY_CRITICAL_THRESHOLD}/1000")
    print()
    print("Requetes SQL pour recuperer les donnees:")
    print()
    print("1. Recuperer toutes les methodes:")
    print(get_methods_with_types_query())
    print()
    print("2. Pour chaque methode, recuperer ses types d'arguments:")
    print(get_method_argument_types_query(12345))
    print()
    print("3. Pour chaque methode, recuperer son type de retour:")
    print(get_method_return_type_query(12345))
