"""
Script d'Analyse de Criticité

Ce script analyse tous les symbols custom et calcule leur criticité
pour déterminer les phases d'indexation optimales.

Usage avec Claude Code:
    1. Exécuter via: python scripts/analyze_criticality.py
    2. Les résultats sont affichés dans la console
    3. Un fichier criticality_report.json est généré

Note: Ce script utilise les données récupérées via le serveur MCP SQLite.
      Il doit être exécuté avec Claude Code qui a accès au MCP.
"""

import sys
import json
from pathlib import Path

# Ajouter le répertoire src au path pour imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from mcp_semantic_search.criticality_calculator import (
    CriticalityCalculator,
    SymbolCriticality,
    format_criticality_details
)


def analyze_sample_data():
    """
    Analyse un échantillon de données pour démonstration.

    En production, les données seraient récupérées via:
    mcp__sqlite_db__read_query(query=MCPSQLiteAccessor.get_custom_symbols_query())
    """

    # Échantillon de données (les 100 premiers du résultat précédent)
    # En production, récupérer via MCP SQLite
    sample_symbols = [
        {
            'symbol_id': 21246,
            'fqn': 'com.axelor.apps.openauction.db.Lot.getId()',
            'uri': 'file:///C:/Users/nicolasv/Bricklead_Encheres/build/src-gen/java/com/axelor/apps/openauction/db/Lot.java',
            'package': 'open-auction-base-8.2.9',
            'type': 'method',
            'line': 3154,
            'caller_count': 215
        },
        {
            'symbol_id': 23640,
            'fqn': 'com.axelor.apps.openauctionbase.controller.InvoiceController',
            'uri': 'file:///path/to/InvoiceController.java',
            'package': 'open-auction-base-8.2.9',
            'type': 'class',
            'line': None,
            'caller_count': 0
        },
        {
            'symbol_id': 27074,
            'fqn': 'com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase',
            'uri': 'file:///path/to/InvoiceServiceBase.java',
            'package': 'open-auction-base-8.2.9',
            'type': 'class',
            'line': None,
            'caller_count': 2
        },
        # Ajouter plus de symbols...
    ]

    return sample_symbols


def main():
    """Fonction principale d'analyse"""

    print("="*80)
    print("ANALYSE DE CRITICITÉ - Symbols Custom")
    print("="*80)
    print()

    # Calculateur de criticité
    calc = CriticalityCalculator()

    # Récupérer les données (échantillon pour démo)
    print("📊 Chargement des données...")
    symbols_data = analyze_sample_data()
    print(f"   {len(symbols_data)} symbols chargés")
    print()

    # Calculer la criticité pour chaque symbol
    print("🔍 Calcul de la criticité...")
    symbols_with_criticality = []

    for symbol_data in symbols_data:
        symbol_crit = calc.create_symbol_criticality(symbol_data)
        symbols_with_criticality.append(symbol_crit)

    print(f"   ✅ Criticité calculée pour {len(symbols_with_criticality)} symbols")
    print()

    # Statistiques par phase
    print("📈 Répartition par phases:")
    print()

    stats = calc.get_phase_statistics(symbols_with_criticality)

    # Afficher le résumé
    summary = calc.format_phase_summary(stats, top_n=5)
    print(summary)
    print()

    # Afficher les détails de quelques symbols critiques
    print("="*80)
    print("EXEMPLES DE SYMBOLS PAR PHASE")
    print("="*80)
    print()

    # Phase 1: Entry Points
    if stats['phase_1']['count'] > 0:
        print("📌 PHASE 1 - Entry Point Exemple:")
        top_phase1 = sorted(
            stats['phase_1']['symbols'],
            key=lambda s: s.criticality_score,
            reverse=True
        )[0]
        print(format_criticality_details(top_phase1))
        print()

    # Phase 2: Hot Service
    if stats['phase_2']['count'] > 0:
        print("🔥 PHASE 2 - Hot Service Exemple:")
        top_phase2 = sorted(
            stats['phase_2']['symbols'],
            key=lambda s: s.criticality_score,
            reverse=True
        )[0]
        print(format_criticality_details(top_phase2))
        print()

    # Générer un rapport JSON
    print("="*80)
    print("GÉNÉRATION DU RAPPORT")
    print("="*80)

    report = {
        'total_symbols': len(symbols_with_criticality),
        'phases': {
            'phase_1': {
                'name': stats['phase_1']['name'],
                'count': stats['phase_1']['count'],
                'threshold': stats['phase_1']['threshold']
            },
            'phase_2': {
                'name': stats['phase_2']['name'],
                'count': stats['phase_2']['count'],
                'threshold': stats['phase_2']['threshold']
            },
            'phase_3': {
                'name': stats['phase_3']['name'],
                'count': stats['phase_3']['count'],
                'threshold': stats['phase_3']['threshold']
            },
            'phase_4': {
                'name': stats['phase_4']['name'],
                'count': stats['phase_4']['count'],
                'threshold': stats['phase_4']['threshold']
            },
            'phase_5': {
                'name': stats['phase_5']['name'],
                'count': stats['phase_5']['count'],
                'threshold': stats['phase_5']['threshold']
            }
        },
        'top_phase_1': [
            {
                'symbol_id': s.symbol_id,
                'fqn': s.fqn,
                'score': s.criticality_score,
                'callers': s.caller_count
            }
            for s in sorted(
                stats['phase_1']['symbols'],
                key=lambda x: x.criticality_score,
                reverse=True
            )[:10]
        ],
        'top_phase_2': [
            {
                'symbol_id': s.symbol_id,
                'fqn': s.fqn,
                'score': s.criticality_score,
                'callers': s.caller_count
            }
            for s in sorted(
                stats['phase_2']['symbols'],
                key=lambda x: x.criticality_score,
                reverse=True
            )[:10]
        ]
    }

    output_file = Path(__file__).parent.parent / 'criticality_report.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"✅ Rapport sauvegardé dans: {output_file}")
    print()

    print("="*80)
    print("ANALYSE TERMINÉE")
    print("="*80)


if __name__ == "__main__":
    main()
