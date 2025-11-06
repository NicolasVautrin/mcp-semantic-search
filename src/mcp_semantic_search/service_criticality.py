"""
Service Criticality - Calcul de la criticite des services avec agregation et repositories

Principe:
Un service gagne des points selon:
1. L'agregation des appels a TOUTES ses methodes (popularite)
2. Les repositories/entites critiques qu'il injecte (proximite avec les donnees)

Exemple:
InvoiceService avec:
- 35 appels totaux sur ses methodes
- @Inject LotRepository (Lot = 1000/1000)
- @Inject PartnerService (ignore - pas un Repository)

Score:
- Base: 130 (Service + custom)
- Agregation: 35 / 10 = 3.5 points
- Repository Lot: 1000 x 0.05 = 50 points
- Total: 183.5 points
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ServiceCriticality:
    """Criticite d'un service (classe) avec agregation et repositories"""
    service_fqn: str

    # Composantes du score
    base_score: float = 0  # Score de base (type: Service, custom, etc.)
    total_method_calls: int = 0  # Somme des appels a TOUTES les methodes

    # Repositories/Entites injectes
    injected_repositories: List[Dict] = field(default_factory=list)
    repository_bonus: float = 0  # Bonus pour repositories critiques

    # Metadata
    method_count: int = 0  # Nombre de methodes dans le service

    @property
    def method_aggregation_score(self) -> float:
        """Score d'agregation des methodes (/ 10)"""
        return self.total_method_calls / 10.0

    @property
    def total_score(self) -> float:
        """Score total = base + agregation + repositories"""
        return self.base_score + self.method_aggregation_score + self.repository_bonus

    def __str__(self):
        return (f"Service: {self.service_fqn}\n"
                f"  Base score: {self.base_score:.1f}\n"
                f"  Method calls (aggregated): {self.total_method_calls} ({self.method_count} methods)\n"
                f"  Aggregation score: {self.method_aggregation_score:.1f}\n"
                f"  Repository bonus: {self.repository_bonus:.1f} ({len(self.injected_repositories)} repositories)\n"
                f"  TOTAL: {self.total_score:.1f}")


class ServiceCriticalityCalculator:
    """
    Calculateur de criticite pour les services (classes).

    Approche (Option 1 - Repositories uniquement):
    1. Agregation: Somme des appels a toutes les methodes du service
    2. Repositories: Bonus pour chaque Repository injecte (entite critique)

    Note: On ignore les services injectes pour eviter les dependances circulaires.
    """

    # Poids pour le bonus repositories
    REPOSITORY_BONUS_WEIGHT = 0.05  # Meme poids que les arguments de methodes

    # Seuil: ne compter que les entites vraiment critiques
    ENTITY_CRITICAL_THRESHOLD = 500  # Score normalise >= 500

    # Facteur de division pour l'agregation des appels
    METHOD_AGGREGATION_DIVISOR = 10

    def __init__(self, entity_scores_normalized: Dict[str, int]):
        """
        Initialise le calculateur.

        Args:
            entity_scores_normalized: Dict[entity_fqn, normalized_score]
                                     Scores normalises (1-1000) des entites
        """
        self.entity_scores = entity_scores_normalized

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

        Args:
            service_fqn: FQN du service
            base_score: Score de base (Service, custom, etc.)
            total_method_calls: Somme des appels a toutes les methodes
            method_count: Nombre de methodes dans le service
            injected_repository_types: Liste des FQN des entites/repositories injectes

        Returns:
            ServiceCriticality avec scores calcules
        """
        injected_repositories = []
        repository_bonus = 0.0

        # Calculer le bonus pour chaque Repository injecte
        for repo_fqn in injected_repository_types:
            # Extraire le type d'entite depuis le Repository
            # Ex: "com.axelor.apps.openauction.repository.LotRepository" -> "com.axelor.apps.openauction.db.Lot"
            entity_fqn = self._extract_entity_from_repository(repo_fqn)

            # Verifier si l'entite est dans nos scores
            if entity_fqn and entity_fqn in self.entity_scores:
                entity_score = self.entity_scores[entity_fqn]

                # Ne compter que les entites critiques
                if entity_score >= self.ENTITY_CRITICAL_THRESHOLD:
                    bonus = entity_score * self.REPOSITORY_BONUS_WEIGHT
                    repository_bonus += bonus

                    injected_repositories.append({
                        'repository_fqn': repo_fqn,
                        'entity_fqn': entity_fqn,
                        'entity_score': entity_score,
                        'bonus': bonus
                    })

        return ServiceCriticality(
            service_fqn=service_fqn,
            base_score=base_score,
            total_method_calls=total_method_calls,
            method_count=method_count,
            injected_repositories=injected_repositories,
            repository_bonus=repository_bonus
        )

    def _extract_entity_from_repository(self, repository_fqn: str) -> Optional[str]:
        """
        Extrait le FQN de l'entite depuis un Repository.

        Heuristiques:
        - XxxRepository -> Xxx
        - com.axelor.apps.openauction.repository.LotRepository
          -> com.axelor.apps.openauction.db.Lot

        Args:
            repository_fqn: FQN du repository

        Returns:
            FQN de l'entite ou None
        """
        if not repository_fqn:
            return None

        # Extraire le nom court du repository
        # Ex: "com.axelor.apps.openauction.repository.LotRepository" -> "LotRepository"
        repo_name = repository_fqn.split('.')[-1]

        # Enlever "Repository" du nom
        if repo_name.endswith('Repository'):
            entity_name = repo_name[:-len('Repository')]
        else:
            # Pas un repository standard
            return None

        # Construire le FQN de l'entite en remplacant 'repository' par 'db'
        # Ex: com.axelor.apps.openauction.repository.LotRepository
        #  -> com.axelor.apps.openauction.db.Lot
        parts = repository_fqn.rsplit('.', 2)
        if len(parts) >= 3:
            package_base = parts[0]  # com.axelor.apps.openauction
            entity_fqn = f"{package_base}.db.{entity_name}"
            return entity_fqn

        return None

    def get_repository_details(self, service: ServiceCriticality) -> str:
        """
        Retourne les details des repositories injectes pour un service.

        Args:
            service: ServiceCriticality

        Returns:
            String formate avec details
        """
        if not service.injected_repositories:
            return "Aucun repository critique injecte"

        lines = []
        lines.append(f"Repositories INJECTES ({len(service.injected_repositories)}):")

        for repo_info in service.injected_repositories:
            repo_name = repo_info['repository_fqn'].split('.')[-1]
            entity_name = repo_info['entity_fqn'].split('.')[-1]

            lines.append(
                f"  - {repo_name} (entite: {entity_name}): "
                f"score {repo_info['entity_score']}/1000 -> +{repo_info['bonus']:.1f} bonus"
            )

        lines.append("")
        lines.append(f"BONUS TOTAL: +{service.repository_bonus:.1f} points")

        return "\n".join(lines)


# ============================================================================
# Requetes SQL pour MCP SQLite
# ============================================================================

def get_services_with_method_aggregation_query() -> str:
    """
    Requete SQL pour recuperer tous les services avec l'agregation des appels
    a leurs methodes.

    Service = Toute classe qui N'EST PAS une entite (is_entity = 0)

    Utilise une CTE pour:
    1. Compter les appels pour chaque methode
    2. Agreger par classe
    3. Filtrer les services (is_entity = 0)

    Returns:
        Requete SQL a executer via mcp__sqlite_db__read_query
    """
    return """
    WITH MethodCallCounts AS (
        -- Etape 1: Compter les appels pour chaque methode
        SELECT
            n.fqn AS method_fqn,
            -- Extraire le FQN de la classe en enlevant la partie methode
            -- Ex: "com.axelor.Service.method()" -> "com.axelor.Service"
            SUBSTR(
                n.fqn,
                1,
                CASE
                    WHEN INSTR(n.fqn, '(') > 0
                    THEN LENGTH(n.fqn) - LENGTH(SUBSTR(n.fqn, INSTR(n.fqn, '('))) -
                         LENGTH(SUBSTR(REVERSE(SUBSTR(n.fqn, 1, INSTR(n.fqn, '(') - 1)),
                                       INSTR(REVERSE(SUBSTR(n.fqn, 1, INSTR(n.fqn, '(') - 1)), '.')))
                    ELSE LENGTH(n.fqn)
                END
            ) AS class_fqn,
            COUNT(e.id) AS caller_count
        FROM nodes n
        JOIN symbol_index si ON n.fqn = si.fqn
        LEFT JOIN edges e ON e.to_fqn = n.fqn AND e.edge_type = 'call'
        WHERE n.type = 'method'
          AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
        GROUP BY n.fqn
    )
    -- Etape 2: Agreger par classe (seulement les services = is_entity = 0)
    SELECT
        mcc.class_fqn,
        SUM(mcc.caller_count) AS total_method_calls,
        COUNT(mcc.method_fqn) AS method_count
    FROM MethodCallCounts mcc
    JOIN symbol_index si ON si.fqn = mcc.class_fqn
    WHERE si.is_entity = 0  -- Service = Tout ce qui n'est pas une entite
    GROUP BY mcc.class_fqn
    HAVING total_method_calls > 0
    ORDER BY total_method_calls DESC
    """


def get_injected_repositories_query(service_fqn: str) -> str:
    """
    Requete SQL pour recuperer les repositories injectes dans un service.

    Strategie:
    1. Trouver les champs du service (edge_type='member_of', kind='field')
    2. Filtrer sur les types qui finissent par 'Repository'

    Args:
        service_fqn: FQN du service

    Returns:
        Requete SQL
    """
    service_escaped = service_fqn.replace("'", "''")

    return f"""
    SELECT DISTINCT
        n_field_type.fqn AS repository_fqn
    FROM edges e
    -- Le champ lui-meme
    JOIN nodes n_field ON e.from_fqn = n_field.fqn
    -- Le service qui contient le champ
    JOIN nodes n_service ON e.to_fqn = n_service.fqn
    -- Le type du champ (via edge 'member_of' + kind='type')
    JOIN edges e_type ON e_type.to_fqn = n_field.fqn
                      AND e_type.edge_type = 'member_of'
                      AND e_type.kind = 'type'
    JOIN nodes n_field_type ON e_type.from_fqn = n_field_type.fqn
    WHERE e.edge_type = 'member_of'
      AND e.kind = 'field'
      AND n_service.fqn = '{service_escaped}'
      AND (
          n_field_type.fqn LIKE '%Repository'
          OR n_field_type.fqn LIKE '%Repo'
      )
    ORDER BY n_field_type.fqn
    """


def get_all_services_with_repositories_query() -> str:
    """
    Requete SQL pour recuperer tous les services avec leurs repositories injectes.

    Service = Toute classe qui N'EST PAS une entite (is_entity = 0)

    Version optimisee qui recupere tout en une seule requete.

    Returns:
        Requete SQL
    """
    return """
    SELECT DISTINCT
        n_service.fqn AS service_fqn,
        n_field_type.fqn AS repository_fqn
    FROM edges e
    JOIN nodes n_field ON e.from_fqn = n_field.fqn
    JOIN nodes n_service ON e.to_fqn = n_service.fqn
    JOIN edges e_type ON e_type.to_fqn = n_field.fqn
                      AND e_type.edge_type = 'member_of'
                      AND e_type.kind = 'type'
    JOIN nodes n_field_type ON e_type.from_fqn = n_field_type.fqn
    JOIN symbol_index si_service ON n_service.fqn = si_service.fqn
    WHERE e.edge_type = 'member_of'
      AND e.kind = 'field'
      AND (si_service.package LIKE '%open-auction-base%' OR si_service.package LIKE '%vpauto%')
      AND si_service.is_entity = 0  -- Service = Tout ce qui n'est pas une entite
      AND (n_field_type.fqn LIKE '%Repository'
           OR n_field_type.fqn LIKE '%Repo')
    ORDER BY n_service.fqn, n_field_type.fqn
    """


def format_service_criticality_report(
    services: List[ServiceCriticality],
    top_n: int = 20
) -> str:
    """
    Formate un rapport de criticite des services.

    Args:
        services: Liste de ServiceCriticality
        top_n: Nombre de services a afficher

    Returns:
        Rapport formate
    """
    lines = []
    lines.append("=" * 80)
    lines.append("ANALYSE DE CRITICITE DES SERVICES")
    lines.append("(avec agregation methodes + repositories injectes)")
    lines.append("=" * 80)
    lines.append("")

    # Statistiques globales
    total_services = len(services)
    services_with_repos = sum(1 for s in services if s.repository_bonus > 0)
    avg_method_calls = sum(s.total_method_calls for s in services) / total_services if total_services > 0 else 0
    avg_repo_bonus = sum(s.repository_bonus for s in services) / total_services if total_services > 0 else 0

    lines.append("Statistiques Globales:")
    lines.append(f"  Services analyses: {total_services}")
    lines.append(f"  Services avec repositories: {services_with_repos}")
    lines.append(f"  Appels moyens par service: {avg_method_calls:.1f}")
    lines.append(f"  Bonus moyen repositories: {avg_repo_bonus:.2f} points")
    lines.append("")

    # Configuration
    lines.append("Configuration:")
    lines.append(f"  Repository bonus weight: {ServiceCriticalityCalculator.REPOSITORY_BONUS_WEIGHT}")
    lines.append(f"  Method aggregation divisor: {ServiceCriticalityCalculator.METHOD_AGGREGATION_DIVISOR}")
    lines.append(f"  Seuil entite critique: {ServiceCriticalityCalculator.ENTITY_CRITICAL_THRESHOLD}/1000")
    lines.append("")

    # Top services
    lines.append(f"Top {top_n} Services (Score Total):")
    lines.append("-" * 80)

    # Trier par score total
    sorted_services = sorted(services, key=lambda s: s.total_score, reverse=True)[:top_n]

    for i, service in enumerate(sorted_services, 1):
        service_name = service.service_fqn.split('.')[-1]

        lines.append(f"{i:2d}. {service_name}")
        lines.append(f"    Base: {service.base_score:.0f} | "
                    f"Methods: {service.total_method_calls} calls ({service.method_count} methods) = {service.method_aggregation_score:.1f} | "
                    f"Repos: +{service.repository_bonus:.1f} | "
                    f"TOTAL: {service.total_score:.1f}")

        # Details des repositories
        if service.injected_repositories:
            lines.append(f"    Repositories injectes ({len(service.injected_repositories)}):")
            for repo_info in service.injected_repositories[:3]:  # Top 3
                repo_name = repo_info['repository_fqn'].split('.')[-1]
                entity_name = repo_info['entity_fqn'].split('.')[-1]
                lines.append(f"      - {repo_name} ({entity_name}): "
                           f"{repo_info['entity_score']}/1000 -> +{repo_info['bonus']:.1f}")

            if len(service.injected_repositories) > 3:
                lines.append(f"      ... et {len(service.injected_repositories) - 3} autres")

        lines.append("")

    lines.append("=" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # Exemple d'utilisation
    print("Service Criticality Calculator")
    print("=" * 80)
    print()
    print("Configuration:")
    print(f"  Repository bonus weight: {ServiceCriticalityCalculator.REPOSITORY_BONUS_WEIGHT}")
    print(f"  Method aggregation divisor: {ServiceCriticalityCalculator.METHOD_AGGREGATION_DIVISOR}")
    print(f"  Seuil entite critique: {ServiceCriticalityCalculator.ENTITY_CRITICAL_THRESHOLD}/1000")
    print()
    print("Requetes SQL:")
    print()
    print("1. Services avec agregation des appels:")
    print(get_services_with_method_aggregation_query())
    print()
    print("2. Repositories injectes pour un service:")
    print(get_injected_repositories_query("com.axelor.apps.vpauto.service.InvoiceService"))
