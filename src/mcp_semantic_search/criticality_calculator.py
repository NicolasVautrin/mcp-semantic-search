"""
Criticality Calculator - Calcul des scores de criticité pour prioriser l'indexation

Ce module calcule un score de criticité pour chaque symbol afin de déterminer
l'ordre optimal d'indexation (approche hybride par criticité).
"""

from dataclasses import dataclass
from typing import List, Dict, Optional
from enum import IntEnum


class IndexingPhase(IntEnum):
    """Phases d'indexation par ordre de priorité"""
    PHASE_1_ENTRY_POINTS = 1  # Score >= 150
    PHASE_2_HOT_SERVICES = 2  # Score >= 80, caller_count >= 2
    PHASE_3_DEPENDENCIES = 3  # Score >= 50
    PHASE_4_ENTITIES = 4      # Score >= 20
    PHASE_5_SKIP = 5          # Score < 20


@dataclass
class SymbolCriticality:
    """Représente un symbol avec son score de criticité"""
    symbol_id: int
    fqn: str
    uri: str
    package: str
    symbol_type: str  # 'class' ou 'method'
    line: Optional[int]
    visibility: Optional[str]  # 'public', 'protected', 'private', 'package'

    # Facteurs de criticité
    caller_count: int
    is_entry_point: bool
    is_custom_module: bool
    is_public_api: bool

    # Scores
    criticality_score: float
    phase: IndexingPhase

    def __str__(self):
        return f"[Phase {self.phase}] Score {self.criticality_score:3.0f} - {self.fqn}"

    def get_short_name(self) -> str:
        """Retourne le nom court du symbol (dernière partie du FQN)"""
        if '.' in self.fqn:
            parts = self.fqn.split('.')
            # Pour les méthodes, retourner Class.method
            if self.symbol_type == 'method' and '(' in parts[-1]:
                if len(parts) >= 2:
                    return f"{parts[-2]}.{parts[-1].split('(')[0]}()"
                return parts[-1].split('(')[0] + "()"
            return parts[-1]
        return self.fqn


class CriticalityCalculator:
    """
    Calculateur de criticité pour les symbols.

    Formule de criticité:
    score = (100 si entry_point) +
            (caller_count × 5) +
            (50 si custom_module) +
            (30 si public_api)

    Note: La complexité cyclomatique et les modifications récentes
    ne sont pas disponibles dans .callgraph.db, donc non incluses.
    """

    # Seuils de score pour les phases
    PHASE_1_THRESHOLD = 150  # Entry points critiques
    PHASE_2_THRESHOLD = 80   # Hot services
    PHASE_3_THRESHOLD = 50   # Dependencies
    PHASE_4_THRESHOLD = 20   # Entities

    # Poids des facteurs
    WEIGHT_ENTRY_POINT = 100
    WEIGHT_CALLER = 5
    WEIGHT_CUSTOM_MODULE = 50
    WEIGHT_PUBLIC_API = 30
    WEIGHT_VISIBILITY_PUBLIC = 30
    WEIGHT_VISIBILITY_PROTECTED = 15

    @staticmethod
    def is_entry_point(fqn: str, symbol_type: str) -> bool:
        """
        Détermine si un symbol est un point d'entrée.

        Entry points:
        - Classes Controller
        - Classes avec @RestController, @Controller (détectable via nom)
        """
        if symbol_type != 'class':
            return False

        return 'Controller' in fqn

    @staticmethod
    def is_custom_module(package: str) -> bool:
        """
        Détermine si un symbol appartient à un module custom.
        """
        return 'open-auction-base' in package or 'vpauto' in package

    @staticmethod
    def is_public_api(fqn: str, symbol_type: str, visibility: Optional[str] = None) -> bool:
        """
        Détermine si un symbol est une API publique.

        Args:
            fqn: Fully Qualified Name
            symbol_type: Type du symbol
            visibility: Visibility du symbol (si disponible)

        Heuristique:
        - Si visibility est disponible: vérifier si public
        - Sinon: heuristique basée sur le FQN (Controller, Service, etc.)
        """
        # Si visibility est disponible, l'utiliser directement
        if visibility is not None:
            return visibility == 'public'

        # Sinon, utiliser l'heuristique basée sur le FQN
        return any(keyword in fqn for keyword in [
            'Controller',
            'Service',
            'Repository',
            'Manager',
            'Factory'
        ])

    @classmethod
    def calculate_score(cls, symbol_data: Dict) -> float:
        """
        Calcule le score de criticité pour un symbol.

        Args:
            symbol_data: Dictionnaire contenant les données du symbol
                - fqn: Fully Qualified Name
                - type: 'class' ou 'method'
                - package: Package du symbol
                - caller_count: Nombre d'appelants
                - visibility: Visibility du symbol (optionnel)

        Returns:
            Score de criticité (float)
        """
        fqn = symbol_data.get('fqn', '')
        symbol_type = symbol_data.get('type', '')
        package = symbol_data.get('package', '')
        caller_count = symbol_data.get('caller_count', 0)
        visibility = symbol_data.get('visibility')

        score = 0.0

        # Entry point
        if cls.is_entry_point(fqn, symbol_type):
            score += cls.WEIGHT_ENTRY_POINT

        # Popularité (nombre d'appelants)
        score += caller_count * cls.WEIGHT_CALLER

        # Module custom
        if cls.is_custom_module(package):
            score += cls.WEIGHT_CUSTOM_MODULE

        # API publique (heuristique basée sur FQN)
        if cls.is_public_api(fqn, symbol_type, visibility):
            score += cls.WEIGHT_PUBLIC_API

        # Bonus visibility
        if visibility == 'public':
            score += cls.WEIGHT_VISIBILITY_PUBLIC
        elif visibility == 'protected':
            score += cls.WEIGHT_VISIBILITY_PROTECTED

        return score

    @classmethod
    def assign_phase(cls, score: float, caller_count: int) -> IndexingPhase:
        """
        Assigne une phase d'indexation selon le score.

        Args:
            score: Score de criticité
            caller_count: Nombre d'appelants

        Returns:
            Phase d'indexation
        """
        if score >= cls.PHASE_1_THRESHOLD:
            return IndexingPhase.PHASE_1_ENTRY_POINTS

        # Phase 2: score >= 80 ET caller_count >= 2
        if score >= cls.PHASE_2_THRESHOLD and caller_count >= 2:
            return IndexingPhase.PHASE_2_HOT_SERVICES

        if score >= cls.PHASE_3_THRESHOLD:
            return IndexingPhase.PHASE_3_DEPENDENCIES

        if score >= cls.PHASE_4_THRESHOLD:
            return IndexingPhase.PHASE_4_ENTITIES

        return IndexingPhase.PHASE_5_SKIP

    @classmethod
    def create_symbol_criticality(cls, symbol_data: Dict) -> SymbolCriticality:
        """
        Crée un objet SymbolCriticality à partir des données brutes.

        Args:
            symbol_data: Dictionnaire contenant les données du symbol

        Returns:
            SymbolCriticality
        """
        fqn = symbol_data.get('fqn', '')
        symbol_type = symbol_data.get('type', '')
        package = symbol_data.get('package', '')
        caller_count = symbol_data.get('caller_count', 0)
        visibility = symbol_data.get('visibility')

        # Calculer le score
        score = cls.calculate_score(symbol_data)

        # Assigner la phase
        phase = cls.assign_phase(score, caller_count)

        return SymbolCriticality(
            symbol_id=symbol_data.get('symbol_id'),
            fqn=fqn,
            uri=symbol_data.get('uri', ''),
            package=package,
            symbol_type=symbol_type,
            line=symbol_data.get('line'),
            visibility=visibility,
            caller_count=caller_count,
            is_entry_point=cls.is_entry_point(fqn, symbol_type),
            is_custom_module=cls.is_custom_module(package),
            is_public_api=cls.is_public_api(fqn, symbol_type, visibility),
            criticality_score=score,
            phase=phase
        )

    @staticmethod
    def get_phase_statistics(symbols: List[SymbolCriticality]) -> Dict:
        """
        Calcule les statistiques par phase.

        Args:
            symbols: Liste de SymbolCriticality

        Returns:
            Dictionnaire de statistiques par phase
        """
        stats = {
            IndexingPhase.PHASE_1_ENTRY_POINTS: [],
            IndexingPhase.PHASE_2_HOT_SERVICES: [],
            IndexingPhase.PHASE_3_DEPENDENCIES: [],
            IndexingPhase.PHASE_4_ENTITIES: [],
            IndexingPhase.PHASE_5_SKIP: []
        }

        for symbol in symbols:
            stats[symbol.phase].append(symbol)

        return {
            'phase_1': {
                'name': 'Entry Points Critiques',
                'threshold': 'score >= 150',
                'count': len(stats[IndexingPhase.PHASE_1_ENTRY_POINTS]),
                'symbols': stats[IndexingPhase.PHASE_1_ENTRY_POINTS]
            },
            'phase_2': {
                'name': 'Hot Services',
                'threshold': 'score >= 80, callers >= 2',
                'count': len(stats[IndexingPhase.PHASE_2_HOT_SERVICES]),
                'symbols': stats[IndexingPhase.PHASE_2_HOT_SERVICES]
            },
            'phase_3': {
                'name': 'Dependencies',
                'threshold': 'score >= 50',
                'count': len(stats[IndexingPhase.PHASE_3_DEPENDENCIES]),
                'symbols': stats[IndexingPhase.PHASE_3_DEPENDENCIES]
            },
            'phase_4': {
                'name': 'Entities',
                'threshold': 'score >= 20',
                'count': len(stats[IndexingPhase.PHASE_4_ENTITIES]),
                'symbols': stats[IndexingPhase.PHASE_4_ENTITIES]
            },
            'phase_5': {
                'name': 'Skip',
                'threshold': 'score < 20',
                'count': len(stats[IndexingPhase.PHASE_5_SKIP]),
                'symbols': stats[IndexingPhase.PHASE_5_SKIP]
            }
        }

    @staticmethod
    def format_phase_summary(stats: Dict, top_n: int = 10) -> str:
        """
        Formate un résumé lisible des phases.

        Args:
            stats: Statistiques par phase (retour de get_phase_statistics)
            top_n: Nombre de top symbols à afficher par phase

        Returns:
            Chaîne formatée
        """
        lines = []
        lines.append("=" * 80)
        lines.append("ANALYSE DE CRITICITÉ - RÉPARTITION PAR PHASES")
        lines.append("=" * 80)
        lines.append("")

        total_symbols = sum(phase['count'] for phase in stats.values())

        for phase_key in ['phase_1', 'phase_2', 'phase_3', 'phase_4', 'phase_5']:
            phase = stats[phase_key]
            count = phase['count']
            percentage = (count / total_symbols * 100) if total_symbols > 0 else 0

            lines.append(f"Phase {phase_key[-1]}: {phase['name']}")
            lines.append(f"  Critère : {phase['threshold']}")
            lines.append(f"  Symbols : {count:,} ({percentage:.1f}%)")

            # Top symbols
            if count > 0:
                lines.append(f"  Top {min(top_n, count)} :")
                top_symbols = sorted(
                    phase['symbols'],
                    key=lambda s: s.criticality_score,
                    reverse=True
                )[:top_n]

                for i, symbol in enumerate(top_symbols, 1):
                    lines.append(
                        f"    {i:2d}. [Score: {symbol.criticality_score:3.0f}, "
                        f"Callers: {symbol.caller_count:2d}] "
                        f"{symbol.get_short_name()}"
                    )

            lines.append("")

        lines.append("=" * 80)
        lines.append(f"TOTAL: {total_symbols:,} symbols analysés")
        lines.append("=" * 80)

        return "\n".join(lines)


def format_criticality_details(symbol: SymbolCriticality) -> str:
    """
    Formate les détails de criticité d'un symbol.

    Args:
        symbol: SymbolCriticality

    Returns:
        Chaîne formatée avec les détails
    """
    lines = []
    lines.append("-" * 80)
    lines.append(f"Symbol: {symbol.fqn}")
    lines.append(f"Type: {symbol.symbol_type}")
    lines.append(f"Package: {symbol.package}")
    lines.append(f"URI: {symbol.uri}")
    lines.append(f"Line: {symbol.line if symbol.line else 'N/A'}")
    lines.append(f"Visibility: {symbol.visibility if symbol.visibility else 'N/A'}")
    lines.append("")
    lines.append(f"Criticality Score: {symbol.criticality_score:.0f}")
    lines.append(f"Phase: {symbol.phase} - {IndexingPhase(symbol.phase).name}")
    lines.append("")
    lines.append("Facteurs:")
    lines.append(f"  - Entry Point: {symbol.is_entry_point} "
                 f"({'+'+ str(CriticalityCalculator.WEIGHT_ENTRY_POINT) if symbol.is_entry_point else '+0'})")
    lines.append(f"  - Caller Count: {symbol.caller_count} "
                 f"(+{symbol.caller_count * CriticalityCalculator.WEIGHT_CALLER})")
    lines.append(f"  - Custom Module: {symbol.is_custom_module} "
                 f"({'+'+ str(CriticalityCalculator.WEIGHT_CUSTOM_MODULE) if symbol.is_custom_module else '+0'})")
    lines.append(f"  - Public API: {symbol.is_public_api} "
                 f"({'+'+ str(CriticalityCalculator.WEIGHT_PUBLIC_API) if symbol.is_public_api else '+0'})")

    # Bonus visibility
    visibility_bonus = 0
    if symbol.visibility == 'public':
        visibility_bonus = CriticalityCalculator.WEIGHT_VISIBILITY_PUBLIC
    elif symbol.visibility == 'protected':
        visibility_bonus = CriticalityCalculator.WEIGHT_VISIBILITY_PROTECTED
    lines.append(f"  - Visibility ({symbol.visibility}): +{visibility_bonus}")

    lines.append("-" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # Exemple d'utilisation
    example_symbol = {
        'symbol_id': 23640,
        'fqn': 'com.axelor.apps.openauctionbase.controller.InvoiceController',
        'uri': 'file:///path/to/InvoiceController.java',
        'package': 'open-auction-base-8.2.9',
        'type': 'class',
        'line': None,
        'caller_count': 0,
        'visibility': 'public'
    }

    calc = CriticalityCalculator()
    symbol = calc.create_symbol_criticality(example_symbol)

    print(format_criticality_details(symbol))
