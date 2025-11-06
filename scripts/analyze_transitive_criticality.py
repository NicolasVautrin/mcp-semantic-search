"""
Script d'Analyse de Criticité Transitive

Ce script analyse la criticité transitive des entités en combinant:
1. Criticité directe: appels aux méthodes de l'entité
2. Criticité indirecte (returns): getters qui retournent cette entité
3. Criticité indirecte (arguments): méthodes qui prennent cette entité en argument

Usage avec Claude Code:
    1. Exécuter via: python scripts/analyze_transitive_criticality.py
    2. Les résultats sont affichés dans la console
    3. Un fichier transitive_criticality_report.txt est généré

Note: Ce script doit être exécuté avec Claude Code qui a accès au MCP SQLite.
"""

import sys
from pathlib import Path

# Ajouter le répertoire src au path pour imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from mcp_semantic_search.transitive_criticality import (
    TransitiveCriticalityCalculator,
    get_all_getters_with_return_types_query,
    get_all_methods_with_argument_types_query,
    format_transitive_report
)
from mcp_semantic_search.entity_detector import (
    get_entities_query,
    get_entity_methods_query
)


def main():
    """Fonction principale d'analyse"""

    print("="*80)
    print("ANALYSE DE CRITICITÉ TRANSITIVE")
    print("="*80)
    print()

    print("Ce script nécessite l'accès au serveur MCP SQLite.")
    print("Les requêtes SQL doivent être exécutées via:")
    print("  mcp__sqlite_db__read_query(query=...)")
    print()

    # Calculateur de criticité transitive
    calc = TransitiveCriticalityCalculator()

    # ============================================================================
    # ÉTAPE 1: Récupérer les getters avec leurs types de retour
    # ============================================================================
    print("ÉTAPE 1: Récupération des getters avec types de retour")
    print("-" * 80)
    print()
    print("Requête SQL à exécuter:")
    print()
    query_returns = get_all_getters_with_return_types_query()
    print(query_returns)
    print()
    print("⚠️  Exécuter cette requête manuellement via Claude Code:")
    print('   mcp__sqlite_db__read_query(query=get_all_getters_with_return_types_query())')
    print()
    print("   Puis alimenter le calculateur avec:")
    print("   for row in results:")
    print("       calc.add_getter_return_type(")
    print("           getter_fqn=row['getter_fqn'],")
    print("           return_type_fqn=row['return_type'],")
    print("           call_count=row['call_count']")
    print("       )")
    print()

    # ============================================================================
    # ÉTAPE 2: Récupérer les méthodes avec leurs types d'arguments
    # ============================================================================
    print("ÉTAPE 2: Récupération des méthodes avec types d'arguments")
    print("-" * 80)
    print()
    print("Requête SQL à exécuter:")
    print()
    query_arguments = get_all_methods_with_argument_types_query()
    print(query_arguments)
    print()
    print("⚠️  Exécuter cette requête manuellement via Claude Code:")
    print('   mcp__sqlite_db__read_query(query=get_all_methods_with_argument_types_query())')
    print()
    print("   Puis alimenter le calculateur avec:")
    print("   for row in results:")
    print("       calc.add_method_argument_type(")
    print("           method_fqn=row['method_fqn'],")
    print("           argument_type_fqn=row['argument_type'],")
    print("           call_count=row['call_count']")
    print("       )")
    print()

    # ============================================================================
    # ÉTAPE 3: Récupérer les entités et leurs appels directs
    # ============================================================================
    print("ÉTAPE 3: Récupération des entités et appels directs")
    print("-" * 80)
    print()
    print("Requête SQL à exécuter pour récupérer les entités:")
    print()
    query_entities = get_entities_query()
    print(query_entities)
    print()
    print("⚠️  Exécuter cette requête manuellement via Claude Code:")
    print('   entities = mcp__sqlite_db__read_query(query=get_entities_query())')
    print()
    print("   Pour chaque entité, récupérer ses méthodes:")
    print("   for entity in entities:")
    print("       methods = mcp__sqlite_db__read_query(")
    print("           query=get_entity_methods_query(entity['fqn'])")
    print("       )")
    print("       total_calls = sum(m['caller_count'] for m in methods)")
    print("       calc.set_direct_calls(")
    print("           entity_fqn=entity['fqn'],")
    print("           direct_calls=total_calls,")
    print("           symbol_id=entity['symbol_id']")
    print("       )")
    print()

    # ============================================================================
    # ÉTAPE 4: Générer le rapport
    # ============================================================================
    print("ÉTAPE 4: Génération du rapport final")
    print("-" * 80)
    print()
    print("Une fois toutes les données chargées dans le calculateur:")
    print()
    print("   # Générer le rapport formaté")
    print("   report = format_transitive_report(calc, top_n=20)")
    print("   print(report)")
    print()
    print("   # Sauvegarder dans un fichier")
    print("   with open('transitive_criticality_report.txt', 'w', encoding='utf-8') as f:")
    print("       f.write(report)")
    print()

    print("="*80)
    print("INSTRUCTIONS COMPLÈTES")
    print("="*80)
    print()
    print("Ce script fournit les requêtes SQL nécessaires.")
    print("Pour exécuter l'analyse complète, utilisez Claude Code pour:")
    print()
    print("1. Exécuter les 3 requêtes SQL via mcp__sqlite_db__read_query")
    print("2. Alimenter le TransitiveCriticalityCalculator avec les résultats")
    print("3. Générer le rapport avec format_transitive_report()")
    print()
    print("Voir le module transitive_criticality.py pour plus de détails.")
    print()


if __name__ == "__main__":
    main()
