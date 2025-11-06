"""
Script de calcul de criticite des services

Execute les requetes SQL via MCP et calcule les scores de criticite.
"""

import sys
import os
from collections import defaultdict

# Ajouter le repertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_semantic_search.criticality_orchestrator import CriticalityOrchestrator
from mcp_semantic_search.criticality_calculator import CriticalityCalculator


def main():
    print("=" * 100)
    print("CALCUL DE LA CRITICITE DES SERVICES")
    print("=" * 100)
    print()

    # Creer l'orchestrateur
    orchestrator = CriticalityOrchestrator()

    # NOTE: Les donnees doivent etre chargees via mcp__sqlite_db__read_query
    # Voici les requetes SQL a executer:

    print("ETAPE 1: Charger les donnees d'entites")
    print("-" * 100)
    print()
    print("Requete 1 - Getters avec return types:")
    print("""
SELECT
    n_from.fqn as return_type,
    n_to.fqn as getter_fqn,
    COUNT(DISTINCT e_calls.id) as call_count
FROM edges e
JOIN nodes n_from ON e.from_fqn = n_from.fqn
JOIN nodes n_to ON e.to_fqn = n_to.fqn
JOIN symbol_index si ON n_to.fqn = si.fqn
LEFT JOIN edges e_calls ON e_calls.to_fqn = n_to.fqn AND e_calls.edge_type = 'call'
WHERE e.edge_type = 'member_of'
  AND e.kind = 'return'
  AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
  AND (n_to.fqn LIKE '%.get%()' OR n_to.fqn LIKE '%.is%()')
GROUP BY n_from.fqn, n_to.fqn
HAVING call_count > 0
ORDER BY call_count DESC
    """)
    print()

    print("Requete 2 - Methodes avec argument types:")
    print("""
SELECT
    n_from.fqn as argument_type,
    n_to.fqn as method_fqn,
    COUNT(DISTINCT e_calls.id) as call_count
FROM edges e
JOIN nodes n_from ON e.from_fqn = n_from.fqn
JOIN nodes n_to ON e.to_fqn = n_to.fqn
JOIN symbol_index si ON n_to.fqn = si.fqn
LEFT JOIN edges e_calls ON e_calls.to_fqn = n_to.fqn AND e_calls.edge_type = 'call'
WHERE e.edge_type = 'member_of'
  AND e.kind = 'argument'
  AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
  AND n_from.fqn NOT LIKE 'java.lang%'
  AND n_from.fqn NOT LIKE 'java.util%'
GROUP BY n_from.fqn, n_to.fqn
HAVING call_count > 0
ORDER BY call_count DESC
    """)
    print()

    print("=" * 100)
    print("ETAPE 2: Charger les donnees de services")
    print("-" * 100)
    print()
    print("Requete 3 - Services avec agregation des methodes:")
    print("""
WITH MethodCallCounts AS (
    SELECT
        n.fqn AS method_fqn,
        SUBSTR(n.fqn, 1,
            CASE WHEN INSTR(n.fqn, '(') > 0
            THEN INSTR(n.fqn, '(') - INSTR(REVERSE(SUBSTR(n.fqn, 1, INSTR(n.fqn, '(') - 1)), '.') - 1
            ELSE LENGTH(n.fqn) END
        ) AS class_fqn,
        COUNT(e.id) AS caller_count
    FROM nodes n
    JOIN symbol_index si ON n.fqn = si.fqn
    LEFT JOIN edges e ON e.to_fqn = n.fqn AND e.edge_type = 'call'
    WHERE n.type = 'method'
      AND (si.package LIKE '%open-auction-base%' OR si.package LIKE '%vpauto%')
    GROUP BY n.fqn
)
SELECT
    mcc.class_fqn,
    SUM(mcc.caller_count) AS total_method_calls,
    COUNT(mcc.method_fqn) AS method_count
FROM MethodCallCounts mcc
JOIN symbol_index si ON si.fqn = mcc.class_fqn
WHERE si.is_entity = 0
GROUP BY mcc.class_fqn
HAVING total_method_calls > 0
ORDER BY total_method_calls DESC
    """)
    print()

    print("Requete 4 - Repositories injectes par service:")
    print("""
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
  AND si_service.is_entity = 0
  AND (n_field_type.fqn LIKE '%Repository' OR n_field_type.fqn LIKE '%Repo')
ORDER BY n_service.fqn, n_field_type.fqn
    """)
    print()

    print("=" * 100)
    print("INSTRUCTIONS:")
    print("=" * 100)
    print()
    print("1. Executez les 4 requetes ci-dessus via Claude Code + MCP SQLite")
    print("2. Alimentez l'orchestrateur avec les resultats")
    print("3. Generez le rapport complet")
    print()
    print("Exemple de code Python:")
    print("""
# Alimenter avec resultats de requete 1
for row in results_query1:
    orchestrator.add_getter_return_type(
        getter_fqn=row['getter_fqn'],
        return_type_fqn=row['return_type'],
        call_count=row['call_count']
    )

# Alimenter avec resultats de requete 2
for row in results_query2:
    orchestrator.add_method_argument_type(
        method_fqn=row['method_fqn'],
        argument_type_fqn=row['argument_type'],
        call_count=row['call_count']
    )

# Finaliser les scores d'entites (1-1000)
entity_scores = orchestrator.finalize_entity_scores()
print(f"Entites: {len(entity_scores)}")

# Regrouper repositories par service
service_repos = defaultdict(list)
for row in results_query4:
    service_repos[row['service_fqn']].append(row['repository_fqn'])

# Calculer criticite de chaque service
for row in results_query3:
    service_fqn = row['class_fqn']
    base_score = 130  # Service custom

    service = orchestrator.calculate_service_criticality(
        service_fqn=service_fqn,
        base_score=base_score,
        total_method_calls=row['total_method_calls'],
        method_count=row['method_count'],
        injected_repository_types=service_repos.get(service_fqn, [])
    )

# Afficher top 20
report = orchestrator.get_report()
top_services = report.get_top_services(n=20)

for i, service in enumerate(top_services, 1):
    print(f"{i:2d}. {service.service_fqn.split('.')[-1]}")
    print(f"    Score total: {service.total_score:.1f}")
    print(f"    Appels methodes: {service.total_method_calls}")
    print(f"    Repositories: {len(service.injected_repositories)}")
    """)


if __name__ == "__main__":
    main()
