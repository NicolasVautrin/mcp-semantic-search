"""
Demo: Calcul de la criticite des services

Ce script calcule la criticite des services en utilisant:
1. Les scores normalises des entites (1-1000)
2. L'agregation des appels aux methodes
3. Les repositories injectes

Utilisation:
    python scripts/demo_service_criticality.py
"""

import sys
import os

# Ajouter le repertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_semantic_search.criticality_orchestrator import CriticalityOrchestrator
from mcp_semantic_search.service_criticality import (
    get_services_with_method_aggregation_query,
    get_all_services_with_repositories_query
)
from mcp_semantic_search.transitive_criticality import (
    get_all_getters_with_return_types_query,
    get_all_methods_with_argument_types_query
)
from collections import defaultdict


def main():
    """Fonction principale de demo"""
    print("=" * 100)
    print("DEMO: CALCUL DE LA CRITICITE DES SERVICES")
    print("=" * 100)
    print()

    # Etape 1: Calculer les scores d'entites
    print("ETAPE 1: Calcul des scores d'entites (1-1000)")
    print("-" * 100)
    print()
    print("Requete SQL pour les getters avec return types:")
    print(get_all_getters_with_return_types_query())
    print()
    print("NOTE: Executez cette requete via mcp__sqlite_db__read_query")
    print("      et alimentez l'orchestrateur avec les resultats")
    print()

    print("Requete SQL pour les methodes avec argument types:")
    print(get_all_methods_with_argument_types_query())
    print()

    # Exemple de code pour Etape 1
    print("Code Python pour Etape 1:")
    print("""
    # Via Claude Code avec MCP SQLite
    orchestrator = CriticalityOrchestrator()

    # Recuperer les getters avec return types
    query1 = get_all_getters_with_return_types_query()
    results1 = mcp__sqlite_db__read_query(query=query1)

    for row in results1:
        orchestrator.add_getter_return_type(
            getter_fqn=row['getter_fqn'],
            return_type_fqn=row['return_type'],
            call_count=row['call_count']
        )

    # Recuperer les methodes avec argument types
    query2 = get_all_methods_with_argument_types_query()
    results2 = mcp__sqlite_db__read_query(query=query2)

    for row in results2:
        orchestrator.add_method_argument_type(
            method_fqn=row['method_fqn'],
            argument_type_fqn=row['argument_type'],
            call_count=row['call_count']
        )

    # Finaliser les scores d'entites (normalisation 1-1000)
    entity_scores = orchestrator.finalize_entity_scores()

    print(f"Scores d'entites calcules: {len(entity_scores)}")
    """)
    print()

    # Etape 2: Calculer la criticite des services
    print("=" * 100)
    print("ETAPE 2: Calcul de la criticite des services")
    print("-" * 100)
    print()
    print("Requete SQL pour services avec agregation des methodes:")
    print(get_services_with_method_aggregation_query())
    print()

    print("Requete SQL pour repositories injectes:")
    print(get_all_services_with_repositories_query())
    print()

    # Exemple de code pour Etape 2
    print("Code Python pour Etape 2:")
    print("""
    # Recuperer les services avec agregation des appels
    query3 = get_services_with_method_aggregation_query()
    services_data = mcp__sqlite_db__read_query(query=query3)

    # Recuperer les repositories injectes
    query4 = get_all_services_with_repositories_query()
    repos_data = mcp__sqlite_db__read_query(query=query4)

    # Regrouper les repositories par service
    service_repos = defaultdict(list)
    for row in repos_data:
        service_repos[row['service_fqn']].append(row['repository_fqn'])

    # Calculer la criticite de chaque service
    services = []
    for service_data in services_data:
        service_fqn = service_data['class_fqn']

        # Score de base (Service = 80, custom = +50)
        base_score = 130  # Simplifie pour la demo

        # Recuperer les repositories injectes
        injected_repos = service_repos.get(service_fqn, [])

        service = orchestrator.calculate_service_criticality(
            service_fqn=service_fqn,
            base_score=base_score,
            total_method_calls=service_data['total_method_calls'],
            method_count=service_data['method_count'],
            injected_repository_types=injected_repos
        )

        services.append(service)

    # Afficher le rapport
    report = orchestrator.get_report()
    print(f"Services analyses: {len(report.services)}")

    # Top 20 services
    top_services = report.get_top_services(n=20)
    for i, service in enumerate(top_services, 1):
        print(f"{i}. {service.service_fqn.split('.')[-1]}")
        print(f"   Score: {service.total_score:.1f}")
        print(f"   Appels: {service.total_method_calls} ({service.method_count} methodes)")
        print(f"   Repositories: {len(service.injected_repositories)}")
        print()
    """)
    print()

    print("=" * 100)
    print("POUR EXECUTER CE SCRIPT:")
    print("=" * 100)
    print()
    print("1. Utilisez Claude Code avec acces MCP SQLite")
    print("2. Copiez les requetes SQL ci-dessus")
    print("3. Executez-les via mcp__sqlite_db__read_query")
    print("4. Alimentez l'orchestrateur avec les resultats")
    print("5. Generez le rapport complet")
    print()


if __name__ == "__main__":
    main()
