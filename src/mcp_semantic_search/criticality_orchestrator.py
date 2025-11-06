"""
Criticality Orchestrator - Orchestration des calculs de criticite a trois niveaux

Principe:
Coordonne les 3 calculateurs dans le bon ordre:
1. EntityCriticalityCalculator (TransitiveCriticalityCalculator) -> scores 1-1000
2. MethodCriticalityCalculator -> bonus entites ponderes
3. ServiceCriticalityCalculator -> agregation + repositories

Chaque niveau depend des resultats du niveau precedent.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from collections import defaultdict

from .transitive_criticality import (
    TransitiveCriticalityCalculator,
    TransitiveCriticality,
    format_transitive_report
)
from .method_criticality import (
    MethodCriticalityCalculator,
    MethodCriticality,
    format_method_criticality_report
)
from .service_criticality import (
    ServiceCriticalityCalculator,
    ServiceCriticality,
    format_service_criticality_report
)
from .criticality_calculator import (
    CriticalityCalculator,
    SymbolCriticality
)


@dataclass
class CriticalityReport:
    """Rapport consolide de criticite a tous les niveaux"""

    # Niveau 1: Entites
    entity_scores: Dict[str, int] = field(default_factory=dict)
    entities: List[TransitiveCriticality] = field(default_factory=list)

    # Niveau 2: Methodes
    methods: List[MethodCriticality] = field(default_factory=list)

    # Niveau 3: Services
    services: List[ServiceCriticality] = field(default_factory=list)

    # Statistiques globales
    total_entities: int = 0
    total_methods: int = 0
    total_services: int = 0

    def get_top_entities(self, n: int = 20) -> List[TransitiveCriticality]:
        """Top N entites par score normalise"""
        return sorted(
            self.entities,
            key=lambda e: self.entity_scores.get(e.entity_fqn, 0),
            reverse=True
        )[:n]

    def get_top_methods(self, n: int = 20) -> List[MethodCriticality]:
        """Top N methodes par score total"""
        return sorted(
            self.methods,
            key=lambda m: m.total_score,
            reverse=True
        )[:n]

    def get_top_services(self, n: int = 20) -> List[ServiceCriticality]:
        """Top N services par score total"""
        return sorted(
            self.services,
            key=lambda s: s.total_score,
            reverse=True
        )[:n]


class CriticalityOrchestrator:
    """
    Orchestrateur principal pour le calcul de criticite a trois niveaux.

    Workflow:
    1. Calculer les scores normalises des entites (1-1000)
    2. Calculer les scores des methodes avec bonus entites
    3. Calculer les scores des services avec agregation + repositories
    """

    def __init__(self):
        """Initialise l'orchestrateur"""
        self.entity_calculator = TransitiveCriticalityCalculator()
        self.method_calculator = None  # Initialise apres etape 1
        self.service_calculator = None  # Initialise apres etape 1

        self.report = CriticalityReport()

    # ========================================================================
    # Etape 1: Calculer la criticite des entites
    # ========================================================================

    def add_entity_direct_calls(self, entity_fqn: str, direct_calls: int):
        """
        Ajoute les appels directs pour une entite.

        Args:
            entity_fqn: FQN de l'entite
            direct_calls: Nombre d'appels directs a ses methodes
        """
        self.entity_calculator.set_direct_calls(entity_fqn, direct_calls)

    def add_getter_return_type(self, getter_fqn: str, return_type_fqn: str, call_count: int):
        """
        Ajoute un getter qui retourne une entite.

        Args:
            getter_fqn: FQN du getter
            return_type_fqn: FQN du type de retour
            call_count: Nombre d'appels au getter
        """
        self.entity_calculator.add_getter_return_type(getter_fqn, return_type_fqn, call_count)

    def add_method_argument_type(self, method_fqn: str, argument_type_fqn: str, call_count: int):
        """
        Ajoute une methode qui prend une entite en argument.

        Args:
            method_fqn: FQN de la methode
            argument_type_fqn: FQN du type d'argument
            call_count: Nombre d'appels a la methode
        """
        self.entity_calculator.add_method_argument_type(method_fqn, argument_type_fqn, call_count)

    def finalize_entity_scores(self) -> Dict[str, int]:
        """
        Finalise les scores d'entites et normalise sur 1-1000.

        Returns:
            Dict[entity_fqn, normalized_score]
        """
        # Normaliser les scores
        entity_scores = self.entity_calculator.normalize_scores(min_score=1, max_score=1000)

        # Sauvegarder dans le rapport
        self.report.entity_scores = entity_scores
        self.report.entities = list(self.entity_calculator.entities.values())
        self.report.total_entities = len(self.report.entities)

        # Initialiser les calculateurs de niveau 2 et 3
        self.method_calculator = MethodCriticalityCalculator(entity_scores)
        self.service_calculator = ServiceCriticalityCalculator(entity_scores)

        return entity_scores

    # ========================================================================
    # Etape 2: Calculer la criticite des methodes
    # ========================================================================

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
        Calcule la criticite d'une methode.

        PREREQUIS: finalize_entity_scores() doit avoir ete appele avant.

        Args:
            method_fqn: FQN de la methode
            base_score: Score de base
            caller_count: Nombre d'appelants
            argument_types: Liste des FQN des types d'arguments
            return_type: FQN du type de retour
            constructor_calls: Liste des FQN des constructeurs appeles
            symbol_id: Symbol ID

        Returns:
            MethodCriticality
        """
        if self.method_calculator is None:
            raise RuntimeError("Appeler finalize_entity_scores() d'abord")

        method = self.method_calculator.calculate_method_criticality(
            method_fqn=method_fqn,
            base_score=base_score,
            caller_count=caller_count,
            argument_types=argument_types,
            return_type=return_type,
            constructor_calls=constructor_calls,
            symbol_id=symbol_id
        )

        # Ajouter au rapport
        self.report.methods.append(method)

        return method

    # ========================================================================
    # Etape 3: Calculer la criticite des services
    # ========================================================================

    def calculate_service_criticality(
        self,
        service_fqn: str,
        base_score: float,
        total_method_calls: int,
        method_count: int,
        injected_repository_types: List[str]
    ) -> ServiceCriticality:
        """
        Calcule la criticite d'un service.

        PREREQUIS: finalize_entity_scores() doit avoir ete appele avant.

        Args:
            service_fqn: FQN du service
            base_score: Score de base
            total_method_calls: Somme des appels a toutes les methodes
            method_count: Nombre de methodes
            injected_repository_types: Liste des FQN des repositories injectes

        Returns:
            ServiceCriticality
        """
        if self.service_calculator is None:
            raise RuntimeError("Appeler finalize_entity_scores() d'abord")

        service = self.service_calculator.calculate_service_criticality(
            service_fqn=service_fqn,
            base_score=base_score,
            total_method_calls=total_method_calls,
            method_count=method_count,
            injected_repository_types=injected_repository_types
        )

        # Ajouter au rapport
        self.report.services.append(service)

        return service

    # ========================================================================
    # Rapports et statistiques
    # ========================================================================

    def get_report(self) -> CriticalityReport:
        """
        Retourne le rapport complet de criticite.

        Returns:
            CriticalityReport
        """
        self.report.total_methods = len(self.report.methods)
        self.report.total_services = len(self.report.services)
        return self.report

    def format_full_report(self, top_n: int = 20) -> str:
        """
        Formate un rapport complet avec les 3 niveaux.

        Args:
            top_n: Nombre d'elements a afficher par niveau

        Returns:
            Rapport formate
        """
        lines = []
        lines.append("=" * 100)
        lines.append("RAPPORT COMPLET DE CRITICITE - 3 NIVEAUX")
        lines.append("=" * 100)
        lines.append("")

        # Statistiques globales
        lines.append("STATISTIQUES GLOBALES")
        lines.append("-" * 100)
        lines.append(f"Entites analysees: {self.report.total_entities}")
        lines.append(f"Methodes analysees: {self.report.total_methods}")
        lines.append(f"Services analyses: {self.report.total_services}")
        lines.append("")

        # Niveau 1: Entites
        lines.append("=" * 100)
        lines.append("NIVEAU 1: CRITICITE DES ENTITES (scores 1-1000)")
        lines.append("=" * 100)
        lines.append("")

        if self.report.entities:
            entity_report = format_transitive_report(
                self.entity_calculator,
                top_n=top_n,
                show_normalized=True
            )
            lines.append(entity_report)
        else:
            lines.append("Aucune entite analysee")

        lines.append("")
        lines.append("")

        # Niveau 2: Methodes
        lines.append("=" * 100)
        lines.append("NIVEAU 2: CRITICITE DES METHODES (avec bonus entites)")
        lines.append("=" * 100)
        lines.append("")

        if self.report.methods:
            method_report = format_method_criticality_report(
                self.report.methods,
                top_n=top_n
            )
            lines.append(method_report)
        else:
            lines.append("Aucune methode analysee")

        lines.append("")
        lines.append("")

        # Niveau 3: Services
        lines.append("=" * 100)
        lines.append("NIVEAU 3: CRITICITE DES SERVICES (agregation + repositories)")
        lines.append("=" * 100)
        lines.append("")

        if self.report.services:
            service_report = format_service_criticality_report(
                self.report.services,
                top_n=top_n
            )
            lines.append(service_report)
        else:
            lines.append("Aucun service analyse")

        lines.append("")
        lines.append("=" * 100)
        lines.append("FIN DU RAPPORT")
        lines.append("=" * 100)

        return "\n".join(lines)

    def get_summary_statistics(self) -> Dict:
        """
        Retourne un resume statistique de tous les niveaux.

        Returns:
            Dict avec statistiques
        """
        # Statistiques entites
        entity_stats = self.entity_calculator.get_statistics()

        # Statistiques methodes
        methods_with_bonus = sum(1 for m in self.report.methods if m.entity_bonus > 0)
        avg_method_score = sum(m.total_score for m in self.report.methods) / len(self.report.methods) if self.report.methods else 0

        # Statistiques services
        services_with_repos = sum(1 for s in self.report.services if s.repository_bonus > 0)
        avg_service_score = sum(s.total_score for s in self.report.services) / len(self.report.services) if self.report.services else 0

        return {
            'entities': {
                'total': self.report.total_entities,
                'total_criticality': entity_stats['total_criticality'],
                'indirect_only': entity_stats['indirect_only_count'],
                'top_score': max(self.report.entity_scores.values()) if self.report.entity_scores else 0
            },
            'methods': {
                'total': self.report.total_methods,
                'with_entity_bonus': methods_with_bonus,
                'avg_score': avg_method_score,
                'top_score': max((m.total_score for m in self.report.methods), default=0)
            },
            'services': {
                'total': self.report.total_services,
                'with_repositories': services_with_repos,
                'avg_score': avg_service_score,
                'top_score': max((s.total_score for s in self.report.services), default=0)
            }
        }


# ============================================================================
# Fonctions utilitaires pour integration avec MCP SQLite
# ============================================================================

def create_orchestrator_from_database() -> CriticalityOrchestrator:
    """
    Cree un orchestrateur et le remplit avec les donnees de la base.

    Note: Cette fonction est un squelette. L'utilisateur doit appeler
    les requetes MCP SQLite et alimenter l'orchestrateur.

    Returns:
        CriticalityOrchestrator initialise
    """
    orchestrator = CriticalityOrchestrator()

    # TODO: Implementer le chargement depuis la base
    # 1. Charger les entites (direct calls + returns + arguments)
    # 2. Finaliser les scores d'entites
    # 3. Charger les methodes avec leurs types
    # 4. Charger les services avec agregation + repositories

    return orchestrator


def format_summary_report(stats: Dict) -> str:
    """
    Formate un resume statistique concis.

    Args:
        stats: Statistiques retournees par get_summary_statistics()

    Returns:
        Resume formate
    """
    lines = []
    lines.append("=" * 80)
    lines.append("RESUME STATISTIQUE - 3 NIVEAUX DE CRITICITE")
    lines.append("=" * 80)
    lines.append("")

    # Entites
    lines.append("NIVEAU 1: ENTITES")
    lines.append(f"  Total: {stats['entities']['total']}")
    lines.append(f"  Criticite totale: {stats['entities']['total_criticality']:,}")
    lines.append(f"  Entites indirectes uniquement: {stats['entities']['indirect_only']}")
    lines.append(f"  Score max: {stats['entities']['top_score']}/1000")
    lines.append("")

    # Methodes
    lines.append("NIVEAU 2: METHODES")
    lines.append(f"  Total: {stats['methods']['total']}")
    lines.append(f"  Avec bonus entites: {stats['methods']['with_entity_bonus']}")
    lines.append(f"  Score moyen: {stats['methods']['avg_score']:.1f}")
    lines.append(f"  Score max: {stats['methods']['top_score']:.1f}")
    lines.append("")

    # Services
    lines.append("NIVEAU 3: SERVICES")
    lines.append(f"  Total: {stats['services']['total']}")
    lines.append(f"  Avec repositories: {stats['services']['with_repositories']}")
    lines.append(f"  Score moyen: {stats['services']['avg_score']:.1f}")
    lines.append(f"  Score max: {stats['services']['top_score']:.1f}")
    lines.append("")

    lines.append("=" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # Exemple d'utilisation
    print("Criticality Orchestrator")
    print("=" * 80)
    print()
    print("Workflow:")
    print("1. Creer un orchestrateur")
    print("2. Alimenter avec les donnees d'entites (direct + indirect)")
    print("3. Finaliser les scores d'entites (normalisation 1-1000)")
    print("4. Calculer les methodes avec bonus entites")
    print("5. Calculer les services avec agregation + repositories")
    print("6. Generer le rapport complet")
    print()
    print("Exemple de code:")
    print()
    print("""
    orchestrator = CriticalityOrchestrator()

    # Etape 1: Entites
    orchestrator.add_entity_direct_calls('com.axelor.db.Lot', 836)
    orchestrator.add_getter_return_type('getAuctionLine()', 'AuctionLine', 188)
    entity_scores = orchestrator.finalize_entity_scores()

    # Etape 2: Methodes
    method = orchestrator.calculate_method_criticality(
        method_fqn='createInvoice(Lot, Partner)',
        base_score=80,
        caller_count=12,
        argument_types=['Lot', 'Partner'],
        return_type='Invoice'
    )

    # Etape 3: Services
    service = orchestrator.calculate_service_criticality(
        service_fqn='InvoiceService',
        base_score=130,
        total_method_calls=350,
        method_count=25,
        injected_repository_types=['LotRepository', 'PartnerRepository']
    )

    # Rapport
    print(orchestrator.format_full_report(top_n=20))
    """)
