"""
Démonstration de l'Analyse de Criticité Transitive

Ce script montre un exemple d'analyse avec des données réelles récupérées via MCP SQLite.
"""

import sys
from pathlib import Path

# Ajouter le répertoire src au path pour imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from mcp_semantic_search.transitive_criticality import (
    TransitiveCriticalityCalculator,
    format_transitive_report
)


def main():
    """Démonstration avec données d'exemple"""

    # Créer le calculateur
    calc = TransitiveCriticalityCalculator()

    # ============================================================================
    # DONNÉES D'EXEMPLE: Top 30 getters avec types de retour (récupérés via MCP)
    # ============================================================================
    returns_data = [
        {'return_type': 'com.axelor.apps.openauction.db.Lot', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getLot()', 'call_count': 208},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionLine', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getAuctionLine()', 'call_count': 188},
        {'return_type': 'com.axelor.apps.openauction.db.MissionHeader', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getMissionHeader()', 'call_count': 149},
        {'return_type': 'com.axelor.apps.openauction.db.LotValueEntry', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getLotValueEntry()', 'call_count': 129},
        {'return_type': 'com.axelor.apps.base.db.Partner', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getVendorNo()', 'call_count': 113},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getAuctionHeader()', 'call_count': 113},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getAuctionHeader()', 'call_count': 93},
        {'return_type': 'com.axelor.apps.base.db.Partner', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getBuyer()', 'call_count': 66},
        {'return_type': 'com.axelor.apps.base.db.Product', 'getter_fqn': 'com.axelor.apps.openauction.db.MissionServiceLine.getProductNo()', 'call_count': 65},
        {'return_type': 'com.axelor.apps.openauction.db.Lot', 'getter_fqn': 'com.axelor.apps.openauction.db.MissionServiceLine.getLot()', 'call_count': 62},
        {'return_type': 'com.axelor.apps.base.db.Company', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getCompany()', 'call_count': 61},
        {'return_type': 'com.axelor.apps.stock.db.StockLocation', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getInventLocation()', 'call_count': 58},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionTemplate', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionHeader.getAuctionTemplate()', 'call_count': 55},
        {'return_type': 'com.axelor.apps.account.db.Invoice', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getBuyerInvoice()', 'call_count': 51},
        {'return_type': 'com.axelor.apps.stock.db.StockLocation', 'getter_fqn': 'com.axelor.apps.stock.db.StockMove.getToFinalStockLocation()', 'call_count': 49},
        {'return_type': 'com.axelor.apps.base.db.Partner', 'getter_fqn': 'com.axelor.apps.openauction.db.MissionHeader.getVendorNo()', 'call_count': 48},
        {'return_type': 'com.axelor.apps.openauction.db.Lot', 'getter_fqn': 'com.axelor.apps.stock.db.StockMove.getLot()', 'call_count': 46},
        {'return_type': 'com.axelor.apps.openauction.db.Photorama', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getPhotorama()', 'call_count': 44},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionHeaderLotCatalog.getAuctionHeader()', 'call_count': 43},
        {'return_type': 'com.axelor.apps.openauction.db.LotNature', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getLotNature()', 'call_count': 39},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionRoom', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionHeader.getAuctionRoom()', 'call_count': 35},
        {'return_type': 'com.axelor.apps.openauction.db.Lot', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionHeaderLotCatalog.getLot()', 'call_count': 35},
        {'return_type': 'com.axelor.apps.openauction.db.LotTemplate', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getLotTemplate()', 'call_count': 29},
        {'return_type': 'com.axelor.apps.stock.db.StockLocation', 'getter_fqn': 'com.axelor.apps.openauction.db.TransportOrder.getToFinalStockLocation()', 'call_count': 29},
        {'return_type': 'com.axelor.apps.openauction.db.MissionTemplate', 'getter_fqn': 'com.axelor.apps.openauction.db.MissionHeader.getMissionTemplate()', 'call_count': 27},
        {'return_type': 'com.axelor.apps.base.db.Partner', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getBuyerContact()', 'call_count': 25},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionLine', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionReportLine.getAuctionLine()', 'call_count': 25},
        {'return_type': 'com.axelor.apps.account.db.Invoice', 'getter_fqn': 'com.axelor.apps.openauction.db.AuctionLine.getSellerInvoice()', 'call_count': 24},
        {'return_type': 'com.axelor.apps.openauction.db.Lot', 'getter_fqn': 'com.axelor.apps.openauction.db.LotValueEntry.getLot()', 'call_count': 23},
        {'return_type': 'com.axelor.apps.openauction.db.AuctionHeaderSubAuction', 'getter_fqn': 'com.axelor.apps.openauction.db.Lot.getSubAuction()', 'call_count': 22},
    ]

    # ============================================================================
    # DONNÉES D'EXEMPLE: Top 30 méthodes avec types d'arguments (récupérés via MCP)
    # ============================================================================
    arguments_data = [
        {'argument_type': 'com.axelor.apps.openauction.db.LotValueEntry', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setLotValueEntry(com.axelor.apps.openauction.db.LotValueEntry)', 'call_count': 21},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.vpauto.service.tariff.AuctionFeePriceFindHelperVPAuto.findPrice(com.axelor.apps.openauction.db.Lot, java.math.BigDecimal)', 'call_count': 20},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setVendorNo(com.axelor.apps.base.db.Partner)', 'call_count': 18},
        {'argument_type': 'com.axelor.apps.stock.db.StockLocation', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setToInventLocation(com.axelor.apps.stock.db.StockLocation)', 'call_count': 18},
        {'argument_type': 'com.axelor.apps.openauction.db.AuctionHeaderSubAuction', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setSubAuction(com.axelor.apps.openauction.db.AuctionHeaderSubAuction)', 'call_count': 15},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.vpauto.repository.LotRepositoryVPAuto.save(com.axelor.apps.openauction.db.Lot)', 'call_count': 14},
        {'argument_type': 'com.axelor.apps.stock.db.StockLocation', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setInventLocation(com.axelor.apps.stock.db.StockLocation)', 'call_count': 14},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.AuctionLine.setBuyerContact(com.axelor.apps.base.db.Partner)', 'call_count': 13},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setMasterContact(com.axelor.apps.base.db.Partner)', 'call_count': 13},
        {'argument_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setAuctionHeader(com.axelor.apps.openauction.db.AuctionHeader)', 'call_count': 13},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauction.db.MissionServiceLine.setLot(com.axelor.apps.openauction.db.Lot)', 'call_count': 13},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.MissionHeader.setVendorNo(com.axelor.apps.base.db.Partner)', 'call_count': 12},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauctionbase.service.logistic.LogisticManagementImpl.addStockMoveToLot(com.axelor.apps.stock.db.StockMove, com.axelor.apps.openauction.db.Lot)', 'call_count': 12},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.vpauto.service.tariff.AuctionFeePriceFindHelperVPAuto.findPriceReverse(com.axelor.apps.openauction.db.Lot, java.math.BigDecimal)', 'call_count': 12},
        {'argument_type': 'com.axelor.apps.base.db.Company', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setCompany(com.axelor.apps.base.db.Company)', 'call_count': 11},
        {'argument_type': 'com.axelor.apps.openauction.db.MissionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setMissionHeader(com.axelor.apps.openauction.db.MissionHeader)', 'call_count': 11},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.AuctionLine.setBuyer(com.axelor.apps.base.db.Partner)', 'call_count': 10},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauction.db.PictureAttachement.setSourceLot(com.axelor.apps.openauction.db.Lot)', 'call_count': 10},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauctionbase.repository.LotRepositoryExt.save(com.axelor.apps.openauction.db.Lot)', 'call_count': 10},
        {'argument_type': 'com.axelor.apps.openauction.db.Photorama', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setPhotorama(com.axelor.apps.openauction.db.Photorama)', 'call_count': 10},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.AuctionBiddingPaddle.setBuyer(com.axelor.apps.base.db.Partner)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.AuctionBiddingPaddle.setAuctionHeader(com.axelor.apps.openauction.db.AuctionHeader)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.AuctionLine.setAuctionHeader(com.axelor.apps.openauction.db.AuctionHeader)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauction.db.LotValueEntry.setLot(com.axelor.apps.openauction.db.Lot)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.Lot', 'method_fqn': 'com.axelor.apps.openauction.db.Photorama.setSourceLot(com.axelor.apps.openauction.db.Lot)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.LotTemplate', 'method_fqn': 'com.axelor.apps.openauction.db.Lot.setLotTemplate(com.axelor.apps.openauction.db.LotTemplate)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.openauction.db.MissionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.MissionServiceLine.setMissionHeader(com.axelor.apps.openauction.db.MissionHeader)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.stock.db.StockLocation', 'method_fqn': 'com.axelor.apps.stock.db.StockMove.setToFinalStockLocation(com.axelor.apps.stock.db.StockLocation)', 'call_count': 9},
        {'argument_type': 'com.axelor.apps.base.db.Partner', 'method_fqn': 'com.axelor.apps.openauction.db.MissionHeader.setMasterContact(com.axelor.apps.base.db.Partner)', 'call_count': 7},
        {'argument_type': 'com.axelor.apps.openauction.db.AuctionHeader', 'method_fqn': 'com.axelor.apps.openauction.db.MissionServiceLine.setAuctionHeader(com.axelor.apps.openauction.db.AuctionHeader)', 'call_count': 8},
    ]

    print("="*80)
    print("DEMONSTRATION: Analyse de Criticite Transitive")
    print("="*80)
    print()

    # Alimenter le calculateur avec les returns
    print(f">> Chargement de {len(returns_data)} getters avec types de retour...")
    for row in returns_data:
        calc.add_getter_return_type(
            getter_fqn=row['getter_fqn'],
            return_type_fqn=row['return_type'],
            call_count=row['call_count']
        )

    # Alimenter le calculateur avec les arguments
    print(f">> Chargement de {len(arguments_data)} methodes avec types d'arguments...")
    for row in arguments_data:
        calc.add_method_argument_type(
            method_fqn=row['method_fqn'],
            argument_type_fqn=row['argument_type'],
            call_count=row['call_count']
        )

    # Pour la demo, on va ajouter des appels directs simules pour quelques entites cles
    print(">> Ajout d'appels directs simules pour les entites principales...")
    calc.set_direct_calls('com.axelor.apps.openauction.db.Lot', direct_calls=4397, symbol_id=21244)
    calc.set_direct_calls('com.axelor.apps.openauction.db.AuctionLine', direct_calls=2500, symbol_id=19919)
    calc.set_direct_calls('com.axelor.apps.openauction.db.AuctionHeader', direct_calls=1500, symbol_id=19589)
    calc.set_direct_calls('com.axelor.apps.openauction.db.MissionHeader', direct_calls=1200, symbol_id=22267)
    calc.set_direct_calls('com.axelor.apps.base.db.Partner', direct_calls=1800, symbol_id=0)
    calc.set_direct_calls('com.axelor.apps.openauction.db.MissionServiceLine', direct_calls=800, symbol_id=22535)

    print()
    print("="*80)
    print("RAPPORT DE CRITICITÉ TRANSITIVE")
    print("="*80)
    print()

    # Générer et afficher le rapport
    report = format_transitive_report(calc, top_n=15)
    print(report)

    # Sauvegarder le rapport
    output_file = Path(__file__).parent.parent / 'transitive_criticality_demo.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)

    print()
    print(f"[OK] Rapport sauvegarde dans: {output_file}")
    print()

    # Afficher quelques exemples detailles
    print("="*80)
    print("EXEMPLES DETAILLES")
    print("="*80)
    print()

    # Exemple 1: Lot (la plus critique)
    lot_entity = calc.get_entity_criticality('com.axelor.apps.openauction.db.Lot')
    if lot_entity:
        print("* Entite: Lot")
        print(lot_entity)
        print()

    # Exemple 2: Partner (beaucoup utilise en returns et arguments)
    partner_entity = calc.get_entity_criticality('com.axelor.apps.base.db.Partner')
    if partner_entity:
        print("* Entite: Partner")
        print(partner_entity)
        print()

    # Exemple 3: StockLocation (utilise surtout en returns et arguments)
    stock_entity = calc.get_entity_criticality('com.axelor.apps.stock.db.StockLocation')
    if stock_entity:
        print("* Entite: StockLocation")
        print(stock_entity)
        print()

    print("="*80)
    print("ANALYSE TERMINEE")
    print("="*80)
    print()
    print("NOTE: Ceci est une demonstration avec un echantillon de donnees.")
    print("Pour une analyse complete, recuperer TOUTES les donnees via MCP SQLite.")


if __name__ == "__main__":
    main()
