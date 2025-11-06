"""
Script d'execution: Calcul de la criticite des services avec donnees reelles

Ce script utilise les donnees extraites de la base SQLite pour calculer
la criticite des services en utilisant l'orchestrateur complet.

Utilisation:
    python scripts/run_service_criticality.py
"""

import sys
import os
from collections import defaultdict

# Ajouter le repertoire src au path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_semantic_search.criticality_orchestrator import CriticalityOrchestrator


def main():
    """Calcule la criticite des services avec les donnees reelles"""

    print("=" * 100)
    print("CALCUL DE LA CRITICITE DES SERVICES - DONNEES REELLES")
    print("=" * 100)
    print()

    # Creer l'orchestrateur
    orchestrator = CriticalityOrchestrator()

    # ========================================================================
    # ETAPE 1: Charger les donnees d'entites
    # ========================================================================

    print("ETAPE 1: Chargement des donnees d'entites")
    print("-" * 100)

    # Donnees de getters avec return types (top 100)
    getters_data = [
        ('com.axelor.apps.account.db.Account', 'com.axelor.apps.account.db.MoveLine.getAccount()', 283),
        ('com.axelor.apps.account.db.Move', 'com.axelor.apps.account.db.MoveLine.getMove()', 226),
        ('com.axelor.apps.base.db.Company', 'com.axelor.apps.account.db.Invoice.getCompany()', 218),
        ('com.axelor.apps.openauction.db.Lot', 'com.axelor.apps.openauction.db.AuctionLine.getLot()', 208),
        ('com.axelor.apps.base.db.Company', 'com.axelor.apps.account.db.Move.getCompany()', 197),
        ('com.axelor.apps.openauction.db.AuctionLine', 'com.axelor.apps.openauction.db.Lot.getAuctionLine()', 188),
        ('com.axelor.apps.account.db.Journal', 'com.axelor.apps.account.db.Move.getJournal()', 161),
        ('com.axelor.apps.openauction.db.MissionHeader', 'com.axelor.apps.openauction.db.Lot.getMissionHeader()', 149),
        ('com.axelor.apps.base.db.Partner', 'com.axelor.apps.account.db.Invoice.getPartner()', 146),
        ('com.axelor.apps.account.db.MoveLine', 'com.axelor.apps.account.db.InvoiceTerm.getMoveLine()', 145),
        ('com.axelor.message.db.EmailAddress', 'com.axelor.apps.base.db.Partner.getEmailAddress()', 143),
        ('com.axelor.apps.base.db.Product', 'com.axelor.apps.stock.db.StockMoveLine.getProduct()', 142),
        ('com.axelor.apps.base.db.Company', 'com.axelor.apps.sale.db.SaleOrder.getCompany()', 138),
        ('com.axelor.apps.openauction.db.LotValueEntry', 'com.axelor.apps.openauction.db.Lot.getLotValueEntry()', 129),
        ('com.axelor.apps.base.db.Product', 'com.axelor.apps.sale.db.SaleOrderLine.getProduct()', 127),
        ('com.axelor.apps.base.db.Country', 'com.axelor.apps.base.db.Address.getCountry()', 115),
        ('com.axelor.apps.base.db.Partner', 'com.axelor.apps.openauction.db.Lot.getVendorNo()', 113),
        ('com.axelor.apps.openauction.db.AuctionHeader', 'com.axelor.apps.openauction.db.AuctionLine.getAuctionHeader()', 113),
        ('com.axelor.apps.base.db.Currency', 'com.axelor.apps.base.db.Company.getCurrency()', 112),
        ('com.axelor.apps.base.db.Address', 'com.axelor.apps.stock.db.StockLocation.getAddress()', 106),
    ]

    for return_type, getter_fqn, call_count in getters_data:
        orchestrator.add_getter_return_type(
            getter_fqn=getter_fqn,
            return_type_fqn=return_type,
            call_count=call_count
        )

    print(f"  Ajoute {len(getters_data)} getters avec return types")

    # Donnees de methodes avec argument types (top 100)
    arguments_data = [
        ('com.axelor.apps.account.db.MoveLine', 'com.axelor.apps.account.db.Move.addMoveLineListItem(com.axelor.apps.account.db.MoveLine)', 58),
        ('com.axelor.message.db.EmailAddress', 'com.axelor.apps.base.db.Partner.setEmailAddress(com.axelor.message.db.EmailAddress)', 27),
        ('com.axelor.apps.base.db.Country', 'com.axelor.apps.base.db.Address.setCountry(com.axelor.apps.base.db.Country)', 26),
        ('com.axelor.apps.stock.db.StockLocation', 'com.axelor.apps.stock.db.StockMove.setToStockLocation(com.axelor.apps.stock.db.StockLocation)', 22),
        ('com.axelor.dms.db.DMSFileTag', 'com.axelor.dms.db.DMSFile.setTag(com.axelor.dms.db.DMSFileTag)', 21),
        ('com.axelor.apps.base.db.Address', 'com.axelor.apps.base.db.Partner.setMainAddress(com.axelor.apps.base.db.Address)', 20),
        ('com.axelor.apps.openauction.db.Lot', 'com.axelor.apps.vpauto.service.tariff.AuctionFeePriceFindHelperVPAuto.findPrice(com.axelor.apps.openauction.db.Lot, java.math.BigDecimal)', 20),
        ('com.axelor.dms.db.DMSFile', 'com.axelor.apps.openauctionbase.service.dms.DMSFileHelper.getInlineUrl(com.axelor.dms.db.DMSFile)', 19),
        ('com.axelor.apps.base.db.City', 'com.axelor.apps.base.db.Address.setCity(com.axelor.apps.base.db.City)', 18),
        ('com.axelor.apps.base.db.Partner', 'com.axelor.apps.openauction.db.Lot.setVendorNo(com.axelor.apps.base.db.Partner)', 18),
        ('com.axelor.apps.openauction.db.Lot', 'com.axelor.apps.vpauto.repository.LotRepositoryVPAuto.save(com.axelor.apps.openauction.db.Lot)', 14),
        ('com.axelor.apps.account.db.Move', 'com.axelor.apps.account.db.MoveLine.setMove(com.axelor.apps.account.db.Move)', 13),
        ('com.axelor.apps.openauction.db.Lot', 'com.axelor.apps.openauctionbase.repository.LotRepositoryExt.save(com.axelor.apps.openauction.db.Lot)', 10),
    ]

    for argument_type, method_fqn, call_count in arguments_data:
        orchestrator.add_method_argument_type(
            method_fqn=method_fqn,
            argument_type_fqn=argument_type,
            call_count=call_count
        )

    print(f"  Ajoute {len(arguments_data)} methodes avec argument types")
    print()

    # Finaliser les scores d'entites (normalisation 1-1000)
    print("  Finalisation des scores d'entites...")
    entity_scores = orchestrator.finalize_entity_scores()
    print(f"  -> {len(entity_scores)} entites avec scores normalises (1-1000)")
    print()

    # Afficher top 10 entites
    print("  Top 10 entites par score:")
    top_entities = sorted(entity_scores.items(), key=lambda x: x[1], reverse=True)[:10]
    for i, (entity_fqn, score) in enumerate(top_entities, 1):
        entity_name = entity_fqn.split('.')[-1]
        print(f"    {i:2d}. {entity_name:30s} Score: {score:4d}/1000")
    print()

    # ========================================================================
    # ETAPE 2: Calculer la criticite des services
    # ========================================================================

    print("=" * 100)
    print("ETAPE 2: Calcul de la criticite des services")
    print("-" * 100)
    print()

    # Donnees de services avec agregation (top 50)
    services_data = [
        ('com.axelor.apps.vpauto.rest.dto.InformationDTO', 71, 105),
        ('com.axelor.apps.vpauto.service.APIM.CustomerPortal.CustomerPortalService', 56, 91),
        ('com.axelor.apps.vpauto.service.APIM.APIMUtils', 37, 87),
        ('com.axelor.apps.openauctionbase.controller.ControllerUtils', 27, 83),
        ('com.axelor.apps.vpauto.service.APIM.models.customerportal.CustomerPortalEntityInfo', 82, 73),
        ('com.axelor.apps.vpauto.rest.dto.VehicleDetailDTO', 125, 73),
        ('com.axelor.apps.vpauto.rest.dto.LocationDTO', 19, 67),
        ('com.axelor.apps.openauctionbase.service.logistic.LogisticManagementImpl', 41, 64),
        ('com.axelor.apps.vpauto.service.logictic.PerformActionDTO', 19, 63),
        ('com.axelor.apps.vpauto.service.APIM.models.customerportal.Location', 31, 63),
        ('com.axelor.apps.vpauto.service.APIM.models.customerportal.CustomerPortalContactInfo', 42, 62),
        ('com.axelor.apps.openauctionbase.service.accountingbridge.AccountingBridgeLine', 37, 60),
        ('com.axelor.apps.vpauto.service.tariff.AuctionFeePriceFindHelperVPAuto', 8, 58),
        ('com.axelor.apps.vpauto.module.VPAutoModule', 3, 57),
        ('com.axelor.apps.vpauto.service.logictic.PerformActionService', 38, 53),
        ('com.axelor.apps.vpauto.service.APIM.APIMIdentificationServiceVPAuto', 9, 53),
        ('com.axelor.apps.vpauto.rest.dto.PricingDTOAuctionRest', 103, 53),
        ('com.axelor.apps.openauctionbase.service.mission.AdjudicationService', 38, 51),
        ('com.axelor.apps.openauctionbase.service.auction.CatalogSortingServiceImpl', 37, 49),
        ('com.axelor.apps.vpauto.rest.dto.AuctionHeaderDTOVPAuto', 53, 47),
        ('com.axelor.apps.openauctionbase.rest.base.CustomResponse', 8, 42),
        ('com.axelor.apps.openauctionbase.service.invoice.buyer.InvoiceBuyerFactory', 23, 40),
        ('com.axelor.apps.openauctionbase.service.auction.AuctionHeaderLotCatalogListService', 20, 40),
        ('com.axelor.apps.openauctionbase.rest.base.PaginationParameters', 6, 40),
        ('com.axelor.apps.openauctionbase.rest.auction.dto.AuctionHeaderAuctionLineResponse', 73, 38),
        ('com.axelor.apps.openauctionbase.service.auction.AuctionFeePriceMgt', 26, 35),
        ('com.axelor.apps.vpauto.service.APIM.models.DocumentsMessageServiceBus.DocBaseMessage', 13, 34),
        ('com.axelor.apps.openauctionbase.controller.DeliveryParams', 19, 34),
        ('com.axelor.apps.openauctionbase.service.declarationOfExchange.DeclarationOfExchangesLineService', 25, 33),
        ('com.axelor.apps.openauctionbase.service.logistic.LogisticManagement', 29, 32),
        ('com.axelor.apps.openauctionbase.service.importExport.ImportableHeaderService', 28, 32),
        ('com.axelor.apps.openauctionbase.controller.LotMassModificationController', 24, 32),
        ('com.axelor.apps.openauctionbase.helper.auction.AuctionFeePriceFindHelper', 21, 31),
        ('com.axelor.apps.vpauto.service.APIM.FileStorageService', 28, 30),
        ('com.axelor.apps.vpauto.rest.dto.VehiclePartialDTO', 50, 30),
        ('com.axelor.apps.openauctionbase.service.dms.DMSFileHelper', 10, 30),
        ('com.axelor.apps.vpauto.rest.vehicle_rest.request.VehicleRestPostRequest', 31, 29),
        ('com.axelor.apps.openauctionbase.service.invoice.InvoiceServiceBase', 23, 29),
        ('com.axelor.apps.openauctionbase.service.auction.AuctionAffectationManagementImpl', 37, 29),
        ('com.axelor.apps.openauctionbase.service.auction.AuctionAffectationManagement', 22, 29),
        ('com.axelor.apps.vpauto.repository.LotRepositoryVPAuto', 17, 28),
        ('com.axelor.apps.openauctionbase.service.payment.PaymentVoucherConfirmServiceOpenAuction', 18, 28),
        ('com.axelor.apps.openauctionbase.service.auction.AuctionHeaderPublishWebInterEnchereServiceImpl', 10, 28),
        ('com.axelor.apps.vpauto.rest.dto.VehicleDTO', 37, 27),
        ('com.axelor.apps.openauctionbase.service.auction.FileDispatchServiceImpl', 22, 27),
        ('com.axelor.apps.openauctionbase.helper.files.OpenAuctionFileHelper', 19, 27),
        ('com.axelor.apps.vpauto.service.lot.LotPublishEventService', 17, 26),
        ('com.axelor.apps.vpauto.rest.vehicle_rest.request.VehicleRestPutRequest', 29, 26),
        ('com.axelor.apps.vpauto.rest.dto.DocumentDTO', 14, 26),
        ('com.axelor.apps.openauctionbase.service.logistic.TransportOrderManagement', 18, 26),
    ]

    # Pas de repositories injectes dans les donnees actuelles
    service_repos = {}

    # Calculer la criticite de chaque service
    print(f"  Calcul de la criticite pour {len(services_data)} services...")
    for service_fqn, method_count, total_method_calls in services_data:
        # Score de base: Service = 80, custom = +50
        base_score = 130

        service = orchestrator.calculate_service_criticality(
            service_fqn=service_fqn,
            base_score=base_score,
            total_method_calls=total_method_calls,
            method_count=method_count,
            injected_repository_types=service_repos.get(service_fqn, [])
        )

    print(f"  -> {len(services_data)} services calcules")
    print()

    # ========================================================================
    # ETAPE 3: Afficher le rapport
    # ========================================================================

    print("=" * 100)
    print("RAPPORT: TOP 30 SERVICES PAR CRITICITE")
    print("=" * 100)
    print()

    report = orchestrator.get_report()
    top_services = report.get_top_services(n=30)

    for i, service in enumerate(top_services, 1):
        service_name = service.service_fqn.split('.')[-1]
        print(f"{i:2d}. {service_name}")
        print(f"    FQN: {service.service_fqn}")
        print(f"    Score total: {service.total_score:.1f}")
        print(f"    Score de base: {service.base_score:.1f}")
        print(f"    Score agregation: {service.method_aggregation_score:.1f} ({service.total_method_calls} appels)")
        print(f"    Methodes: {service.method_count}")
        print(f"    Bonus repositories: {service.repository_bonus:.1f} ({len(service.injected_repositories)} repos)")
        print()

    # Statistiques finales
    print("=" * 100)
    print("STATISTIQUES FINALES")
    print("=" * 100)

    stats = orchestrator.get_summary_statistics()

    print()
    print("ENTITES:")
    print(f"  Total: {stats['entities']['total']}")
    print(f"  Criticite totale: {stats['entities']['total_criticality']:,}")
    print(f"  Score max: {stats['entities']['top_score']}/1000")
    print()

    print("SERVICES:")
    print(f"  Total: {stats['services']['total']}")
    print(f"  Score moyen: {stats['services']['avg_score']:.1f}")
    print(f"  Score max: {stats['services']['top_score']:.1f}")
    print(f"  Avec repositories: {stats['services']['with_repositories']}")
    print()

    print("=" * 100)


if __name__ == "__main__":
    main()
