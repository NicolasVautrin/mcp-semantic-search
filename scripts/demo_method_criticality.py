"""
Demo Method Criticality - Test du calcul de criticite des methodes avec bonus entites

Ce script demontre le calcul de criticite des methodes en utilisant:
1. Score de base (type: Controller, Service, etc.)
2. Nombre d'appelants
3. Bonus des entites critiques manipulees (arguments + return)

Configuration:
- Poids bonus entites: 0.05
- Seuil entite critique: 500/1000
"""

import sys
from pathlib import Path

# Ajouter src au path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))

from mcp_semantic_search.method_criticality import (
    MethodCriticalityCalculator,
    format_method_criticality_report
)


def main():
    print("=" * 80)
    print("DEMO: CRITICITE DES METHODES AVEC BONUS ENTITES")
    print("=" * 80)
    print()

    # Scores normalises des entites (1-1000) issus de la criticite transitive
    entity_scores = {
        'com.axelor.apps.openauction.db.Lot': 1000,
        'com.axelor.apps.openauction.db.AuctionLine': 554,
        'com.axelor.apps.base.db.Partner': 435,
        'com.axelor.apps.openauction.db.AuctionHeader': 364,
        'com.axelor.apps.openauction.db.MissionHeader': 277,
        'com.axelor.apps.openauction.db.MissionServiceLine': 160,
        'com.axelor.apps.stock.db.StockLocation': 32,
        'com.axelor.apps.openauction.db.LotValueEntry': 26,
        'com.axelor.apps.account.db.Invoice': 11,
        'com.axelor.apps.base.db.Company': 10,
    }

    print(">> Scores normalises des entites (1-1000):")
    for entity_fqn, score in list(entity_scores.items())[:5]:
        entity_name = entity_fqn.split('.')[-1]
        print(f"  - {entity_name}: {score}/1000")
    print(f"  ... et {len(entity_scores) - 5} autres")
    print()

    # Creer le calculateur
    calc = MethodCriticalityCalculator(entity_scores)

    print(">> Configuration (poids differencies):")
    print(f"  - Constructor calls (creation): {calc.CONSTRUCTOR_CALL_BONUS_WEIGHT}")
    print(f"  - Arguments (manipulation): {calc.ARGUMENT_BONUS_WEIGHT}")
    print(f"  - Return type (lecture): {calc.RETURN_BONUS_WEIGHT}")
    print(f"  - Seuil entite critique: {calc.ENTITY_CRITICAL_THRESHOLD}/1000")
    print()

    # Exemples de methodes
    methods = []

    # Exemple 1: Service avec entites critiques (creation + arguments)
    print(">> Calcul exemple 1: createInvoice(Lot, Partner) - CREE Invoice")
    method1 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.service.invoice.InvoiceService.createInvoice(Lot, Partner)',
        base_score=80,  # Service public
        caller_count=12,
        argument_types=[
            'com.axelor.apps.openauction.db.Lot',
            'com.axelor.apps.base.db.Partner'
        ],
        return_type='com.axelor.apps.account.db.Invoice',
        constructor_calls=[
            'com.axelor.apps.account.db.Invoice.<init>()',  # Cree une Invoice
            'com.axelor.apps.openauction.db.AuctionLine.<init>()'  # Cree aussi AuctionLine
        ],
        symbol_id=45123
    )
    methods.append(method1)
    print(f"  Base: {method1.base_score:.0f} | Callers: {method1.caller_score:.0f}")
    print(f"  Constructor: {method1.constructor_bonus:.1f} | Argument: {method1.argument_bonus:.1f} | Return: {method1.return_bonus:.1f}")
    print(f"  TOTAL: {method1.total_score:.1f}")
    print()

    # Exemple 2: Controller avec argument critique SEULEMENT
    print(">> Calcul exemple 2: validateAuctionLine(AuctionLine) - argument seul")
    method2 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.openauction.web.AuctionController.validateAuctionLine(AuctionLine)',
        base_score=180,  # Controller
        caller_count=8,
        argument_types=[
            'com.axelor.apps.openauction.db.AuctionLine'
        ],
        return_type=None,
        constructor_calls=[],  # Pas de creation
        symbol_id=45124
    )
    methods.append(method2)
    print(f"  Base: {method2.base_score:.0f} | Callers: {method2.caller_score:.0f}")
    print(f"  Constructor: {method2.constructor_bonus:.1f} | Argument: {method2.argument_bonus:.1f} | Return: {method2.return_bonus:.1f}")
    print(f"  TOTAL: {method2.total_score:.1f}")
    print()

    # Exemple 3: Service sans entite critique (score < 500)
    print(">> Calcul exemple 3: updateLocation(StockLocation)")
    method3 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.service.LotService.updateLocation(StockLocation)',
        base_score=80,  # Service
        caller_count=5,
        argument_types=[
            'com.axelor.apps.stock.db.StockLocation'  # Score 32 < 500
        ],
        return_type=None,
        symbol_id=45125
    )
    methods.append(method3)
    print(f"  Base: {method3.base_score:.0f} | Callers: {method3.caller_score:.0f} | Bonus: {method3.entity_bonus:.1f} | TOTAL: {method3.total_score:.1f}")
    print(f"  Note: StockLocation (score 32) < seuil 500 --> pas de bonus")
    print()

    # Exemple 3bis: Repository - RETOURNE une entite (faible bonus)
    print(">> Calcul exemple 3bis: findLotById(Long) - retourne Lot")
    method3bis = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.repository.LotRepository.findLotById(Long)',
        base_score=30,  # Repository prive
        caller_count=45,
        argument_types=[],  # Juste un Long, pas une entite
        return_type='com.axelor.apps.openauction.db.Lot',  # RETOURNE Lot (poids 0.02)
        constructor_calls=[],  # Ne cree pas, juste lecture DB
        symbol_id=45125
    )
    methods.append(method3bis)
    print(f"  Base: {method3bis.base_score:.0f} | Callers: {method3bis.caller_score:.0f}")
    print(f"  Constructor: {method3bis.constructor_bonus:.1f} | Argument: {method3bis.argument_bonus:.1f} | Return: {method3bis.return_bonus:.1f}")
    print(f"  TOTAL: {method3bis.total_score:.1f}")
    print(f"  Note: Return Lot (poids 0.02) donne FAIBLE bonus")
    print()

    # Exemple 4: Service creant entite critique (poids 0.10 - fort bonus)
    print(">> Calcul exemple 4: createLotFromAuction(AuctionHeader) - CREE Lot")
    method4 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.service.LotService.createLotFromAuction(AuctionHeader)',
        base_score=80,  # Service public
        caller_count=25,
        argument_types=[
            'com.axelor.apps.openauction.db.AuctionHeader'
        ],
        return_type='com.axelor.apps.openauction.db.Lot',
        constructor_calls=[
            'com.axelor.apps.openauction.db.Lot.<init>()'  # CREE un Lot (poids 0.10)
        ],
        symbol_id=45126
    )
    methods.append(method4)
    print(f"  Base: {method4.base_score:.0f} | Callers: {method4.caller_score:.0f}")
    print(f"  Constructor: {method4.constructor_bonus:.1f} | Argument: {method4.argument_bonus:.1f} | Return: {method4.return_bonus:.1f}")
    print(f"  TOTAL: {method4.total_score:.1f}")
    print(f"  Note: new Lot() (poids 0.10) donne FORT bonus")
    print()

    # Exemple 5: Methode hot sans entites critiques
    print(">> Calcul exemple 5: calculateTotal()")
    method5 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.service.PriceService.calculateTotal()',
        base_score=80,  # Service
        caller_count=50,
        argument_types=[],
        return_type='java.math.BigDecimal',
        symbol_id=45127
    )
    methods.append(method5)
    print(f"  Base: {method5.base_score:.0f} | Callers: {method5.caller_score:.0f} | Bonus: {method5.entity_bonus:.1f} | TOTAL: {method5.total_score:.1f}")
    print(f"  Note: Aucune entite critique --> pas de bonus")
    print()

    # Exemple 6: Controller avec multiple entites critiques
    print(">> Calcul exemple 6: createMissionFromAuction(AuctionLine, MissionHeader)")
    method6 = calc.calculate_method_criticality(
        method_fqn='com.axelor.apps.vpauto.web.MissionController.createMissionFromAuction(AuctionLine, MissionHeader)',
        base_score=180,  # Controller
        caller_count=3,
        argument_types=[
            'com.axelor.apps.openauction.db.AuctionLine',
            'com.axelor.apps.openauction.db.MissionHeader'
        ],
        return_type=None,
        symbol_id=45128
    )
    methods.append(method6)
    print(f"  Base: {method6.base_score:.0f} | Callers: {method6.caller_score:.0f} | Bonus: {method6.entity_bonus:.1f} | TOTAL: {method6.total_score:.1f}")
    print()

    # Generer le rapport
    print()
    print("=" * 80)
    print("RAPPORT COMPLET")
    print("=" * 80)
    print()

    report = format_method_criticality_report(methods, top_n=10)
    print(report)

    # Analyser les details des bonus pour quelques methodes
    print()
    print("=" * 80)
    print("DETAILS DES BONUS ENTITES")
    print("=" * 80)
    print()

    for method in [method1, method2, method6]:
        method_name = method.method_fqn.split('.')[-1]
        print(f"Methode: {method_name}")
        details = calc.get_entity_bonus_details(method)
        print(details)
        print()

    print("=" * 80)
    print("[OK] Demo terminee")
    print("=" * 80)


if __name__ == "__main__":
    main()
