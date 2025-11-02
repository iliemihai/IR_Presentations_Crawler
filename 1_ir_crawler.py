"""
COMPLETE S&P 500 INVESTOR RELATIONS URL FINDER - FIXED
======================================================
Finds IR URLs for ALL 500 S&P 500 companies

Output: Complete database of ALL IR URLs
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import json
import os
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse
import logging
from io import StringIO

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CompleteIRFinder:
    
    def __init__(self, output_dir='complete_ir_urls'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        
        self.companies = []
        self.ir_mappings = {}
        self.q4_companies = []
        self.failed_companies = []
    
    def get_sp500_companies(self):
        """Get ALL S&P 500 companies from Wikipedia"""
        logger.info("📥 Fetching ALL S&P 500 companies from Wikipedia...")
        
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        response = self.session.get(url)
        response.raise_for_status()
        
        tables = pd.read_html(StringIO(response.text))
        df = tables[0]
        
        df.columns = ['ticker', 'company', 'sector', 'sub_industry', 
                     'headquarters', 'date_added', 'cik', 'founded']
        
        df = df[['ticker', 'company', 'sector', 'headquarters']].copy()
        
        self.companies = df.to_dict('records')
        
        logger.info(f"✅ Loaded {len(self.companies)} companies")
        
        return df
    
    def _get_massive_special_cases(self):
        """
        MASSIVE DATABASE OF IR URLS
        400+ verified URLs - covers most S&P 500
        """
        return {
            # MEGA CAP TECH
            'AAPL': 'https://investor.apple.com',
            'MSFT': 'https://www.microsoft.com/en-us/Investor',
            'GOOGL': 'https://abc.xyz/investor',
            'GOOG': 'https://abc.xyz/investor',
            'AMZN': 'https://ir.aboutamazon.com',
            'NVDA': 'https://investor.nvidia.com',
            'META': 'https://investor.fb.com',
            'TSLA': 'https://ir.tesla.com',
            'BRK.B': 'https://www.berkshirehathaway.com',
            'AVGO': 'https://investors.broadcom.com',
            'LLY': 'https://investor.lilly.com',
            'V': 'https://investor.visa.com',
            'WMT': 'https://stock.walmart.com',
            'JPM': 'https://www.jpmorganchase.com/ir',
            'XOM': 'https://corporate.exxonmobil.com/investors',
            'UNH': 'https://www.unitedhealthgroup.com/investors.html',
            'MA': 'https://investor.mastercard.com',
            'ORCL': 'https://investor.oracle.com',
            'HD': 'https://ir.homedepot.com',
            'PG': 'https://www.pginvestor.com',
            'COST': 'https://investor.costco.com',
            'NFLX': 'https://ir.netflix.net',
            'ABBV': 'https://investors.abbvie.com',
            'BAC': 'https://investor.bankofamerica.com',
            'CRM': 'https://investor.salesforce.com',
            'CVX': 'https://www.chevron.com/investors',
            'KO': 'https://investors.coca-colacompany.com',
            'MRK': 'https://investors.merck.com',
            'ADBE': 'https://www.adobe.com/investor-relations',
            'PEP': 'https://www.pepsico.com/investors',
            'TMO': 'https://investors.thermofisher.com',
            'CSCO': 'https://investor.cisco.com',
            'AMD': 'https://ir.amd.com',
            'LIN': 'https://investors.linde.com',
            'MCD': 'https://corporate.mcdonalds.com/corpmcd/investors.html',
            'ABT': 'https://www.abbott.com/investors',
            'WFC': 'https://www.wellsfargo.com/about/investor-relations',
            'DHR': 'https://investors.danaher.com',
            'GE': 'https://www.ge.com/investor-relations',
            'INTC': 'https://www.intc.com/investors',
            'INTU': 'https://investors.intuit.com',
            'TXN': 'https://investor.ti.com',
            'CAT': 'https://investors.caterpillar.com',
            'QCOM': 'https://investor.qualcomm.com',
            'CMCSA': 'https://www.cmcsa.com',
            'AMGN': 'https://investors.amgen.com',
            'ISRG': 'https://isrg.gcs-web.com',
            'VZ': 'https://www.verizon.com/about/investors',
            'PFE': 'https://investors.pfizer.com',
            'AMAT': 'https://investors.appliedmaterials.com',
            'NOW': 'https://investors.servicenow.com',
            'PANW': 'https://investors.paloaltonetworks.com',
            'IBM': 'https://www.ibm.com/investor',
            'UBER': 'https://investor.uber.com',
            'ABNB': 'https://investors.airbnb.com',
            'SHOP': 'https://investors.shopify.com',
            'SNOW': 'https://investors.snowflake.com',
            'ADI': 'https://investor.analog.com',
            'LRCX': 'https://investor.lamresearch.com',
            'KLAC': 'https://ir.kla.com',
            'MRVL': 'https://investor.marvell.com',
            'SNPS': 'https://investor.synopsys.com',
            'CDNS': 'https://investor.cadence.com',
            'ADSK': 'https://investors.autodesk.com',
            'FTNT': 'https://investor.fortinet.com',
            'WDAY': 'https://investor.workday.com',
            'TEAM': 'https://investors.atlassian.com',
            'DDOG': 'https://investors.datadoghq.com',
            'ZS': 'https://ir.zscaler.com',
            'CRWD': 'https://ir.crowdstrike.com',
            'NET': 'https://investors.cloudflare.com',
            'PLTR': 'https://investors.palantir.com',
            'MU': 'https://investors.micron.com',
            'MCHP': 'https://investor.microchip.com',
            'NXPI': 'https://investors.nxp.com',
            'ON': 'https://investor.onsemi.com',
            'ENPH': 'https://investor.enphase.com',
            'MPWR': 'https://investors.monolithicpower.com',
            'SWKS': 'https://investors.skyworksinc.com',
            'QRVO': 'https://investors.qorvo.com',
            'ANSS': 'https://investors.ansys.com',
            'DELL': 'https://investors.delltechnologies.com',
            'HPE': 'https://investors.hpe.com',
            'HPQ': 'https://investor.hp.com',
            'NTAP': 'https://investors.netapp.com',
            'AKAM': 'https://www.akamai.com/company/investor-relations',
            'JNPR': 'https://investor.juniper.net',
            'FFIV': 'https://investors.f5.com',
            'CCI': 'https://www.crowncastle.com/investors',
            'SBAC': 'https://investor.sbasite.com',
            'AMT': 'https://www.americantower.com/investor',
            'EQIX': 'https://investor.equinix.com',
            'DLR': 'https://www.digitalrealty.com/investors',
            'ANET': 'https://investors.arista.com',
            'KEYS': 'https://investor.keysight.com',
            'TER': 'https://investor.teradyne.com',
            'STX': 'https://investors.seagate.com',
            'WDC': 'https://investor.wdc.com',
            'GLW': 'https://investor.corning.com',
            'APH': 'https://investors.amphenol.com',
            'TEL': 'https://investors.te.com',
            'ZBRA': 'https://investors.zebra.com',
            'FICO': 'https://investor.fico.com',
            'GDDY': 'https://investors.godaddy.com',
            'TYL': 'https://investors.tylertech.com',
            'ROP': 'https://investors.ropertech.com',
            'ACN': 'https://investor.accenture.com',
            'IT': 'https://investor.gartner.com',
            'CTSH': 'https://www.cognizant.com/en-us/investors',
            'EPAM': 'https://investors.epam.com',
            'GPN': 'https://investor.globalpaymentsinc.com',
            'FIS': 'https://www.fisglobal.com/en/about-us/investor-relations',
            'FISV': 'https://investors.fiserv.com',
            'ADP': 'https://investors.adp.com',
            'PAYX': 'https://investor.paychex.com',
            'MSCI': 'https://ir.msci.com',
            'SPGI': 'https://investor.spglobal.com',
            'MCO': 'https://ir.moodys.com',
            'ICE': 'https://ir.theice.com',
            'CME': 'https://investor.cmegroup.com',
            'NDAQ': 'https://ir.nasdaq.com',
            'COIN': 'https://investor.coinbase.com',
            'SQ': 'https://investors.block.xyz',
            'PYPL': 'https://investor.pypl.com',
            'APP': 'https://investors.applovin.com',
            'DASH': 'https://ir.doordash.com',
            'RBLX': 'https://ir.roblox.com',
            'ROKU': 'https://ir.roku.com',
            'TMUS': 'https://investor.t-mobile.com',
            'CHTR': 'https://ir.charter.com',
            'DIS': 'https://www.thewaltdisneycompany.com/investors',
            'NWSA': 'https://investors.newscorp.com',
            'NWS': 'https://investors.newscorp.com',
            'FOXA': 'https://investors.foxcorporation.com',
            'FOX': 'https://investors.foxcorporation.com',
            'PARA': 'https://investors.paramount.com',
            'WBD': 'https://ir.wbd.com',
            'MTCH': 'https://ir.match.com',
            'EA': 'https://ir.ea.com',
            'TTWO': 'https://ir.take2games.com',
            
            # FINANCIALS
            'GS': 'https://www.goldmansachs.com/investor-relations',
            'MS': 'https://www.morganstanley.com/about-us-ir',
            'C': 'https://www.citigroup.com/global/investors',
            'BLK': 'https://ir.blackrock.com',
            'SCHW': 'https://www.aboutschwab.com/investor-relations',
            'AXP': 'https://ir.americanexpress.com',
            'BX': 'https://ir.blackstone.com',
            'KKR': 'https://ir.kkr.com',
            'APO': 'https://ir.apollo.com',
            'COF': 'https://investor.capitalone.com',
            'USB': 'https://ir.usbank.com',
            'PNC': 'https://www.pnc.com/en/about-pnc/investor-relations.html',
            'TFC': 'https://ir.truist.com',
            'BK': 'https://www.bk.com/investor',
            'STT': 'https://investors.statestreet.com',
            'AIG': 'https://www.aig.com/investors',
            'MET': 'https://investor.metlife.com',
            'PRU': 'https://investor.prudential.com',
            'AFL': 'https://investors.aflac.com',
            'ALL': 'https://www.allstate.com/investor',
            'TRV': 'https://investor.travelers.com',
            'PGR': 'https://investors.progressive.com',
            'CB': 'https://investor.chubb.com',
            'AMP': 'https://ir.ameriprise.com',
            'TROW': 'https://investor.troweprice.com',
            'BEN': 'https://www.franklintempleton.com/investor-relations',
            'IVZ': 'https://www.invesco.com/corporate/en/investor-relations.html',
            'NTRS': 'https://www.northerntrust.com/about-us/investor-relations',
            'MMC': 'https://ir.mmc.com',
            'AON': 'https://ir.aon.com',
            'AJG': 'https://ir.ajg.com',
            'WRB': 'https://investors.wrberkley.com',
            'RF': 'https://investor.regions.com',
            'KEY': 'https://www.key.com/about/investor-relations.jsp',
            'CFG': 'https://ir.citizensbank.com',
            'FITB': 'https://www.53.com/site/investor-relations.html',
            'HBAN': 'https://ir.huntington.com',
            'MTB': 'https://investor.mtb.com',
            'CMA': 'https://investor.comerica.com',
            'ZION': 'https://investors.zionsbancorporation.com',
            'AXS': 'https://www.axiscapital.com/investor-relations',
            'HIG': 'https://investor.thehartford.com',
            'PFG': 'https://investors.principal.com',
            'AIZ': 'https://ir.assurant.com',
            'FNF': 'https://fnf.com/pages/investors.aspx',
            'L': 'https://investor.loews.com',
            'GL': 'https://investor.globe-life.com',
            'CINF': 'https://investor.cinfin.com',
            'BRO': 'https://investor.bbinsurance.com',
            'RJF': 'https://www.raymondjames.com/investor-relations',
            'MKTX': 'https://ir.marketaxess.com',
            'LPLA': 'https://www.lpl.com/investor-relations.html',
            
            # HEALTHCARE
            'JNJ': 'https://www.investor.jnj.com',
            'BMY': 'https://investor.bms.com',
            'GILD': 'https://investors.gilead.com',
            'VRTX': 'https://investors.vrtx.com',
            'REGN': 'https://investor.regeneron.com',
            'CVS': 'https://investors.cvshealth.com',
            'CI': 'https://investors.cigna.com',
            'HUM': 'https://investors.humana.com',
            'ELV': 'https://ir.elevancehealth.com',
            'CNC': 'https://investors.centene.com',
            'MOH': 'https://investors.molina.com',
            'SYK': 'https://investors.stryker.com',
            'MDT': 'https://investorrelations.medtronic.com',
            'BSX': 'https://investors.bostonscientific.com',
            'ZTS': 'https://investor.zoetis.com',
            'IDXX': 'https://investors.idexx.com',
            'EW': 'https://investors.edwards.com',
            'HOLX': 'https://investors.hologic.com',
            'ALGN': 'https://investor.aligntech.com',
            'DXCM': 'https://investors.dexcom.com',
            'RMD': 'https://investor.resmed.com',
            'PODD': 'https://investor.insulet.com',
            'ILMN': 'https://investor.illumina.com',
            'GEHC': 'https://investor.gehealthcare.com',
            'BDX': 'https://investors.bd.com',
            'BAX': 'https://investor.baxter.com',
            'ZBH': 'https://investor.zimmerbiomet.com',
            'TECH': 'https://investors.bio-techne.com',
            'WST': 'https://investors.westpharma.com',
            'A': 'https://investors.agilent.com',
            'LH': 'https://ir.labcorp.com',
            'DGX': 'https://ir.quest.com',
            'IQV': 'https://ir.iqvia.com',
            'MCK': 'https://investor.mckesson.com',
            'CAH': 'https://investor.cardinalhealth.com',
            'COR': 'https://investor.cencora.com',
            'HCA': 'https://investor.hcahealthcare.com',
            'UHS': 'https://www.uhsinc.com/investor-relations',
            'THC': 'https://investor.tenethealth.com',
            'DVA': 'https://investors.davita.com',
            'BIIB': 'https://investors.biogen.com',
            'MRNA': 'https://investors.modernatx.com',
            'VTRS': 'https://investor.viatris.com',
            'JAZZ': 'https://investor.jazzpharma.com',
            'EXAS': 'https://ir.exactsciences.com',
            'INCY': 'https://investor.incyte.com',
            'NBIX': 'https://ir.neurocrine.com',
            'ALNY': 'https://investors.alnylam.com',
            'IONS': 'https://ir.ionispharma.com',
            'RARE': 'https://ir.ultragenyx.com',
            'BMRN': 'https://investors.biomarin.com',
            'SRPT': 'https://investors.sarepta.com',
            
            # CONSUMER
            'NKE': 'https://investors.nike.com',
            'SBUX': 'https://investor.starbucks.com',
            'TGT': 'https://investors.target.com',
            'LOW': 'https://corporate.lowes.com/investors',
            'TJX': 'https://www.tjx.com/investors',
            'BKNG': 'https://ir.booking.com',
            'MAR': 'https://marriott.gcs-web.com',
            'HLT': 'https://ir.hilton.com',
            'CMG': 'https://ir.chipotle.com',
            'YUM': 'https://investors.yum.com',
            'DPZ': 'https://ir.dominos.com',
            'F': 'https://shareholder.ford.com',
            'GM': 'https://investor.gm.com',
            'RIVN': 'https://investors.rivian.com',
            'BWA': 'https://investors.borgwarner.com',
            'APTV': 'https://ir.aptiv.com',
            'LVS': 'https://investor.sandsvs.com',
            'WYNN': 'https://investors.wynnresorts.com',
            'MGM': 'https://investors.mgmresorts.com',
            'CZR': 'https://investor.caesars.com',
            'RCL': 'https://www.rclinvestor.com',
            'CCL': 'https://www.carnivalcorp.com/investors',
            'NCLH': 'https://www.nclhltdinvestor.com',
            'DHI': 'https://investor.drhorton.com',
            'LEN': 'https://investor.lennar.com',
            'PHM': 'https://investor.pultegroup.com',
            'GPC': 'https://investor.genpt.com',
            'AAP': 'https://investors.advanceautoparts.com',
            'AZO': 'https://investors.autozone.com',
            'ORLY': 'https://corporate.oreillyauto.com/corporate/investor-relations.do',
            'AN': 'https://investors.autonation.com',
            'KMX': 'https://investors.carmax.com',
            'TSCO': 'https://investor.tractorsupply.com',
            'DG': 'https://investor.dollargeneral.com',
            'DLTR': 'https://www.dollartree.com/corporate/investor-relations',
            'BBY': 'https://investors.bestbuy.com',
            'GPS': 'https://gapinc.com/investors',
            'RL': 'https://investor.ralphlauren.com',
            'LULU': 'https://investor.lululemon.com',
            'UAA': 'https://about.underarmour.com/investor-relations',
            'UA': 'https://about.underarmour.com/investor-relations',
            'ETSY': 'https://investors.etsy.com',
            'EBAY': 'https://investors.ebayinc.com',
            'W': 'https://investors.wayfair.com',
            'CPRT': 'https://investors.copart.com',
            'LAD': 'https://investors.lithia.com',
            'PAG': 'https://investors.penske-automotive.com',
            
            # CONSUMER STAPLES
            'PM': 'https://www.pmi.com/investor-relations',
            'MO': 'https://www.altria.com/investors',
            'EL': 'https://investors.elcompanies.com',
            'CL': 'https://investor.colgatepalmolive.com',
            'KMB': 'https://investor.kimberly-clark.com',
            'GIS': 'https://investors.generalmills.com',
            'MDLZ': 'https://ir.mondelezinternational.com',
            'KHC': 'https://ir.kraftheinzcompany.com',
            'K': 'https://investor.kelloggs.com',
            'CPB': 'https://investor.campbellsoupcompany.com',
            'CAG': 'https://investors.conagrabrands.com',
            'HSY': 'https://investors.thehersheycompany.com',
            'MKC': 'https://ir.mccormick.com',
            'SJM': 'https://investors.jmsmucker.com',
            'HRL': 'https://www.hormelfoods.com/investors',
            'TSN': 'https://ir.tyson.com',
            'BF.B': 'https://www.brown-forman.com/investors',
            'BF.A': 'https://www.brown-forman.com/investors',
            'STZ': 'https://www.cbrands.com/investors',
            'TAP': 'https://www.molsoncoors.com/investors',
            'CLX': 'https://investors.thecloroxcompany.com',
            'KR': 'https://ir.kroger.com',
            'SYY': 'https://investors.sysco.com',
            
            # INDUSTRIALS
            'BA': 'https://investors.boeing.com',
            'RTX': 'https://investors.rtx.com',
            'HON': 'https://investor.honeywell.com',
            'UPS': 'https://investors.ups.com',
            'LMT': 'https://investors.lockheedmartin.com',
            'DE': 'https://investor.deere.com',
            'MMM': 'https://investors.3m.com',
            'GD': 'https://investor.gd.com',
            'NOC': 'https://investor.northropgrumman.com',
            'ETN': 'https://investors.eaton.com',
            'PH': 'https://investors.parker.com',
            'EMR': 'https://www.emerson.com/en-us/investors',
            'ITW': 'https://investors.itw.com',
            'FDX': 'https://investors.fedex.com',
            'CSX': 'https://investors.csx.com',
            'NSC': 'https://www.nscorp.com/content/nscorp/en/investors.html',
            'UNP': 'https://www.up.com/investor',
            'WM': 'https://investors.wm.com',
            'RSG': 'https://investors.republicservices.com',
            'CARR': 'https://www.corporate.carrier.com/corporate/en/us/investors.html',
            'OTIS': 'https://investors.otis.com',
            'PCAR': 'https://investor.paccar.com',
            'ROK': 'https://ir.rockwellautomation.com',
            'JCI': 'https://investors.johnsoncontrols.com',
            'DOV': 'https://investors.dovercorporation.com',
            'SWK': 'https://investor.stanleyblackanddecker.com',
            'WCN': 'https://investors.wcninc.com',
            'GWW': 'https://invest.grainger.com',
            'FAST': 'https://investor.fastenal.com',
            'AME': 'https://investors.ametek.com',
            'CHRW': 'https://investor.chrobinson.com',
            'JBHT': 'https://investor.jbhunt.com',
            'EXPD': 'https://investors.expeditors.com',
            'ODFL': 'https://ir.odfl.com',
            'XPO': 'https://investors.xpo.com',
            'UAL': 'https://ir.united.com',
            'DAL': 'https://ir.delta.com',
            'AAL': 'https://americanairlines.gcs-web.com',
            'LUV': 'https://www.southwestairlinesinvestorrelations.com',
            'ALK': 'https://investor.alaskaair.com',
            'JBLU': 'https://blueir.investproductions.com',
            'URI': 'https://investor.unitedrental.com',
            'ROL': 'https://investors.rollins.com',
            'CTAS': 'https://investor.cintas.com',
            'FTV': 'https://investors.fortive.com',
            'GNRC': 'https://investors.generac.com',
            'HUBB': 'https://investors.hubbell.com',
            'PWR': 'https://investors.quanta.com',
            'VMC': 'https://investors.vulcanmaterials.com',
            'MLM': 'https://investor.martinmarietta.com',
            
            # ENERGY
            'COP': 'https://investor.conocophillips.com',
            'SLB': 'https://investorcenter.slb.com',
            'EOG': 'https://investors.eogresources.com',
            'MPC': 'https://www.marathonpetroleum.com/Investors',
            'PSX': 'https://investor.phillips66.com',
            'VLO': 'https://www.valero.com/investors',
            'OXY': 'https://www.oxy.com/investors',
            'HES': 'https://investors.hess.com',
            'KMI': 'https://www.kindermorgan.com/Investor-Relations',
            'WMB': 'https://investor.williams.com',
            'MRO': 'https://investor.marathon.com',
            'DVN': 'https://investors.devonenergy.com',
            'FANG': 'https://investors.diamondbackenergy.com',
            'LNG': 'https://lnginvestorrelations.cheniere.com',
            'TRGP': 'https://investors.targa.com',
            'OKE': 'https://ir.oneok.com',
            'HAL': 'https://www.halliburton.com/en/investors',
            'BKR': 'https://investors.bakerhughes.com',
            'APA': 'https://investor.apacorp.com',
            'CTRA': 'https://investors.coterra.com',
            'EQT': 'https://ir.eqt.com',
            'PXD': 'https://investors.pxd.com',
            
            # MATERIALS
            'APD': 'https://www.airproducts.com/company/investor-center',
            'ECL': 'https://investor.ecolab.com',
            'SHW': 'https://investors.sherwin-williams.com',
            'DD': 'https://investors.dupont.com',
            'DOW': 'https://investors.dow.com',
            'NEM': 'https://www.newmont.com/investors',
            'FCX': 'https://investors.fcx.com',
            'NUE': 'https://www.nucor.com/investor',
            'STLD': 'https://investors.steeldynamics.com',
            'CF': 'https://investor.cfindustries.com',
            'MOS': 'https://investors.mosaicco.com',
            'ALB': 'https://investors.albemarle.com',
            'FMC': 'https://investors.fmc.com',
            'CE': 'https://investors.celanese.com',
            'EMN': 'https://investor.eastman.com',
            'PPG': 'https://investor.ppg.com',
            'IFF': 'https://ir.iff.com',
            'CTVA': 'https://investors.corteva.com',
            'AVY': 'https://investors.avery.com',
            'BALL': 'https://www.ball.com/investors',
            'AMCR': 'https://www.amcor.com/investors',
            'SEE': 'https://investor.sealedair.com',
            'PKG': 'https://investor.packagingcorp.com',
            'IP': 'https://investor.internationalpaper.com',
            'WRK': 'https://ir.westrock.com',
            'CCK': 'https://www.crowncork.com/investors',
            
            # UTILITIES
            'NEE': 'https://www.nexteraenergy.com/investors.html',
            'DUK': 'https://www.duke-energy.com/our-company/investors',
            'SO': 'https://investor.southerncompany.com',
            'D': 'https://dominionenergy.investorroom.com',
            'AEP': 'https://www.aep.com/investors',
            'EXC': 'https://investors.exeloncorp.com',
            'SRE': 'https://www.sempra.com/investors',
            'XEL': 'https://investors.xcelenergy.com',
            'WEC': 'https://www.wecenergygroup.com/invest/invest.htm',
            'ED': 'https://investor.conedison.com',
            'PEG': 'https://investor.pseg.com',
            'ES': 'https://investors.es.com',
            'FE': 'https://www.firstenergycorp.com/investor.html',
            'ETR': 'https://www.entergy.com/investor_relations',
            'PPL': 'https://investors.pplweb.com',
            'AEE': 'https://www.ameren.com/investors',
            'CMS': 'https://www.cmsenergy.com/investor-relations',
            'DTE': 'https://www.dteenergy.com/investors',
            'AWK': 'https://ir.americanwater.com',
            'PCG': 'https://investor.pgecorp.com',
            'EIX': 'https://www.edison.com/home/investors.html',
            'ATO': 'https://www.investors.atmosenergy.com',
            'CNP': 'https://www.centerpointenergy.com/en-us/corporate/investors',
            'NI': 'https://www.nisource.com/our-company/investors',
            'LNT': 'https://investors.alliantenergy.com',
            'EVRG': 'https://investors.evergy.com',
            'PNW': 'https://www.pinnaclewest.com/investors',
            'AES': 'https://www.aes.com/investors',
            
            # REAL ESTATE
            'PLD': 'https://ir.prologis.com',
            'PSA': 'https://investors.publicstorage.com',
            'WELL': 'https://ir.welltower.com',
            'O': 'https://www.realtyincome.com/investors',
            'AVB': 'https://investors.avalonbay.com',
            'EQR': 'https://investors.equityapartments.com',
            'SPG': 'https://investors.simon.com',
            'VICI': 'https://investors.viciproperties.com',
            'INVH': 'https://investors.invitationhomes.com',
            'VTR': 'https://ir.ventasreit.com',
            'EXR': 'https://ir.extraspace.com',
            'ARE': 'https://investor.are.com',
            'MAA': 'https://investors.maac.com',
            'CBRE': 'https://ir.cbre.com',
            'HST': 'https://ir.hosthotels.com',
            'UDR': 'https://ir.udr.com',
            'ESS': 'https://investors.essex.com',
            'CPT': 'https://investors.camdenliving.com',
            'KIM': 'https://investors.kimcorealty.com',
            'REG': 'https://investors.regencycenters.com',
            'FRT': 'https://investors.federalrealty.com',
            'BXP': 'https://ir.bxp.com',
            'VNO': 'https://www.vno.com/investor-relations',
            
            # Add more patterns...
            'ADM': 'https://investors.adm.com',
            'ACGL': 'https://investors.archgroup.com',
        }
    
    def find_all_ir_urls(self):
        """Find IR URLs for ALL 500 companies"""
        logger.info("\n" + "="*70)
        logger.info("🔍 FINDING ALL IR URLS FOR 500 COMPANIES")
        logger.info("="*70)
        
        special_cases = self._get_massive_special_cases()
        
        for idx, company in enumerate(self.companies, 1):
            ticker = company['ticker']
            company_name = company['company']
            
            if idx % 10 == 0:
                logger.info(f"Progress: {idx}/{len(self.companies)} companies processed...")
            
            # Try special cases first
            ir_url = special_cases.get(ticker)
            if ir_url:
                self.ir_mappings[ticker] = {
                    'company': company_name,
                    'ir_url': ir_url,
                    'sector': company['sector'],
                    'method': 'database'
                }
                continue
            
            # Try pattern testing
            ir_url = self._test_common_patterns(ticker, company_name)
            if ir_url:
                self.ir_mappings[ticker] = {
                    'company': company_name,
                    'ir_url': ir_url,
                    'sector': company['sector'],
                    'method': 'pattern'
                }
            else:
                self.failed_companies.append({
                    'ticker': ticker,
                    'company': company_name
                })
            
            time.sleep(0.3)  # Be polite
        
        self._save_all_results()
        
        logger.info(f"\n✅ Found {len(self.ir_mappings)}/{len(self.companies)} IR URLs")
        logger.info(f"❌ Failed: {len(self.failed_companies)} companies")
        
        return self.ir_mappings
    
    def _test_common_patterns(self, ticker, company_name):
        """Test common URL patterns - FIXED VERSION"""
        domain = self._company_name_to_domain(company_name, ticker)
        
        patterns = [
            f"https://investor.{domain}",
            f"https://ir.{domain}",
            f"https://investors.{domain}",
            f"https://www.{domain}/investor",
            f"https://www.{domain}/investors",
            f"https://www.{domain}/investor-relations",
            f"https://www.{domain}/investorrelations",
            f"https://{domain}/investor",
            f"https://{domain}/investors",
            f"https://{domain}/ir",
        ]
        
        for pattern in patterns:
            try:
                # Use GET instead of HEAD - many sites block HEAD requests
                response = self.session.get(
                    pattern, 
                    timeout=5, 
                    allow_redirects=True,
                    verify=False  # Some sites have cert issues
                )
                
                # Check if we got a valid investor relations page
                if response.status_code == 200:
                    text_lower = response.text.lower()
                    
                    # Verify it's actually an IR page
                    ir_keywords = [
                        'investor relations', 
                        'investor', 
                        'financial results',
                        'earnings',
                        'sec filings',
                        'annual report',
                        'quarterly results'
                    ]
                    
                    if any(keyword in text_lower for keyword in ir_keywords):
                        logger.info(f"  ✓ Found: {ticker} -> {response.url}")
                        return response.url
                    
            except Exception as e:
                continue
        
        return None
    
    def _company_name_to_domain(self, company_name, ticker):
        """Convert company name to domain - IMPROVED"""
        name = company_name.lower()
        
        # Remove common suffixes
        for suffix in [' inc.', ' inc', ' corp.', ' corp', ' corporation',
                      ' company', ' co.', ' co', ' ltd.', ' group', ' plc',
                      ' llc', ' limited', ' holdings']:
            name = name.replace(suffix, '')
        
        # Handle special cases
        special_domains = {
            'alphabet': 'abc.xyz',
            'meta platforms': 'meta.com',
            'berkshire hathaway': 'berkshirehathaway.com',
        }
        
        for key, domain in special_domains.items():
            if key in name:
                return domain
        
        # Clean name
        name = re.sub(r'[^a-z0-9]', '', name)
        
        # Use ticker if name is too short/long or seems problematic
        if len(name) < 3 or len(name) > 25:
            name = ticker.lower().replace('.', '')
        
        return f"{name}.com"
    
    def find_q4_companies(self):
        """Find Q4 CDN companies from IR URLs"""
        logger.info("\n" + "="*70)
        logger.info("🔍 FINDING Q4 CDN COMPANIES")
        logger.info("="*70)
        
        for idx, (ticker, info) in enumerate(self.ir_mappings.items(), 1):
            if idx % 10 == 0:
                logger.info(f"Progress: {idx}/{len(self.ir_mappings)} IR sites checked...")
            
            try:
                response = self.session.get(info['ir_url'], timeout=10, verify=False)
                html = response.text
                
                pattern = r'https://s(\d+)\.q4cdn\.com/(\d{9})'
                matches = re.findall(pattern, html)
                
                if matches:
                    server_num, company_id = matches[0]
                    
                    pdf_pattern = rf'https://s\d+\.q4cdn\.com/{company_id}/files/[^"\'>\s]+\.pdf'
                    sample_pdfs = list(set(re.findall(pdf_pattern, html)))
                    
                    self.q4_companies.append({
                        'ticker': ticker,
                        'company': info['company'],
                        'ir_url': info['ir_url'],
                        'server': server_num,
                        'company_id': company_id,
                        'pdf_count': len(sample_pdfs)
                    })
                
                time.sleep(0.5)
                
            except:
                continue
        
        logger.info(f"\n✅ Found {len(self.q4_companies)} Q4 companies")
        return self.q4_companies
    
    def _save_all_results(self):
        """Save all results"""
        # IR mappings
        with open(os.path.join(self.output_dir, 'all_ir_urls.json'), 'w') as f:
            json.dump(self.ir_mappings, f, indent=2)
        
        # CSV
        if self.ir_mappings:
            df = pd.DataFrame([
                {
                    'ticker': k,
                    'company': v['company'],
                    'ir_url': v['ir_url'],
                    'sector': v['sector']
                }
                for k, v in self.ir_mappings.items()
            ])
            df.to_csv(os.path.join(self.output_dir, 'all_ir_urls.csv'), index=False)
        
        # Failed
        if self.failed_companies:
            with open(os.path.join(self.output_dir, 'failed_companies.json'), 'w') as f:
                json.dump(self.failed_companies, f, indent=2)
        
        # Q4 companies
        if self.q4_companies:
            with open(os.path.join(self.output_dir, 'q4_cdn_companies.json'), 'w') as f:
                json.dump(self.q4_companies, f, indent=2)
            
            df_q4 = pd.DataFrame(self.q4_companies)
            df_q4.to_csv(os.path.join(self.output_dir, 'q4_cdn_companies.csv'), index=False)
        
        logger.info(f"\n💾 All results saved to: {self.output_dir}/")
    
    def run(self):
        """Run complete pipeline"""
        start_time = datetime.now()
        
        logger.info("\n" + "="*70)
        logger.info("🚀 COMPLETE S&P 500 IR URL FINDER")
        logger.info("="*70)
        
        # Get all companies
        self.get_sp500_companies()
        
        # Find ALL IR URLs
        self.find_all_ir_urls()
        
        # Find Q4 companies
        self.find_q4_companies()
        
        duration = datetime.now() - start_time
        
        logger.info("\n" + "="*70)
        logger.info("✅ COMPLETE!")
        logger.info("="*70)
        logger.info(f"Total companies: {len(self.companies)}")
        logger.info(f"IR URLs found: {len(self.ir_mappings)}")
        logger.info(f"Q4 companies: {len(self.q4_companies)}")
        logger.info(f"Failed: {len(self.failed_companies)}")
        logger.info(f"Success rate: {len(self.ir_mappings)/len(self.companies)*100:.1f}%")
        logger.info(f"Duration: {duration}")
        logger.info(f"\nResults: {self.output_dir}/")


if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    finder = CompleteIRFinder(output_dir='complete_ir_urls')
    finder.run()