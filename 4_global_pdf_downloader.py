#!/usr/bin/env python3
"""
Global Earnings Presentations Scraper - 8 THREADS PARALLEL
Doar earnings presentations din toată lumea

Features:
- 8 fire paralele pentru scraping rapid
- Filtru inteligent: prioritizează "earnings" și "presentation"
- Exclude fișiere cu "report", "financial statement"
- Fiecare thread procesează câte o companie
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Thread-safe logging
log_lock = threading.Lock()
file_lock = threading.Lock()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [Thread-%(thread)d] - %(message)s',
    handlers=[
        logging.FileHandler('global_earnings.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class GlobalEarningsScraper:
    """Parallel scraper pentru earnings presentations - 8 threads"""
    
    def __init__(self, output_dir: str = "global_earnings", num_threads: int = 8):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.num_threads = num_threads
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
        
        self.delay = 1.5
        
        # HIGH PRIORITY keywords
        self.high_priority = ['earnings', 'presentation', 'slides', 'deck', 'investor presentation']
        
        # EARNINGS keywords - obligatoriu
        self.earnings_kw = [
            'earnings', 'results', 'q1', 'q2', 'q3', 'q4',
            'first quarter', 'second quarter', 'third quarter', 'fourth quarter',
            'fy20', 'fy21', 'fy22', 'fy23', 'fy24', 'fy25',
            'h1', 'h2', 'half year', 'interim'
        ]
        
        # EXCLUDE keywords
        self.exclude = [
            'annual report', 'sustainability report', 'esg report',
            'financial statement', 'income statement', 'balance sheet',
            'proxy statement', 'form 10-k', 'form 10-q', 'press release'
        ]
    
    def get_all_companies(self) -> List[Tuple[Dict, str]]:
        """Get all companies from all regions"""
        all_companies = []
        
        # FTSE 100 (UK)
        ftse = [
            {'ticker': 'SHEL.L', 'name': 'Shell', 'domain': 'shell.com'},
            {'ticker': 'AZN.L', 'name': 'AstraZeneca', 'domain': 'astrazeneca.com'},
            {'ticker': 'HSBA.L', 'name': 'HSBC', 'domain': 'hsbc.com'},
            {'ticker': 'BP.L', 'name': 'BP', 'domain': 'bp.com'},
            {'ticker': 'DGE.L', 'name': 'Diageo', 'domain': 'diageo.com'},
            {'ticker': 'ULVR.L', 'name': 'Unilever', 'domain': 'unilever.com'},
            {'ticker': 'GSK.L', 'name': 'GSK', 'domain': 'gsk.com'},
            {'ticker': 'RIO.L', 'name': 'Rio Tinto', 'domain': 'riotinto.com'},
            {'ticker': 'BARC.L', 'name': 'Barclays', 'domain': 'barclays.com'},
            {'ticker': 'VOD.L', 'name': 'Vodafone', 'domain': 'vodafone.com'},
            {'ticker': 'LSEG.L', 'name': 'LSEG', 'domain': 'lseg.com'},
            {'ticker': 'REL.L', 'name': 'RELX', 'domain': 'relx.com'},
            {'ticker': 'NG.L', 'name': 'National Grid', 'domain': 'nationalgrid.com'},
            {'ticker': 'LLOY.L', 'name': 'Lloyds', 'domain': 'lloydsbankinggroup.com'},
            {'ticker': 'NWG.L', 'name': 'NatWest', 'domain': 'natwestgroup.com'},
            {'ticker': 'IMB.L', 'name': 'Imperial Brands', 'domain': 'imperialbrandsplc.com'},
            {'ticker': 'SSE.L', 'name': 'SSE', 'domain': 'sse.com'},
            {'ticker': 'PRU.L', 'name': 'Prudential', 'domain': 'prudentialplc.com'},
            {'ticker': 'BT.L', 'name': 'BT Group', 'domain': 'bt.com'},
            {'ticker': 'GLEN.L', 'name': 'Glencore', 'domain': 'glencore.com'},
            {'ticker': 'AAL.L', 'name': 'Anglo American', 'domain': 'angloamerican.com'},
            {'ticker': 'ANTO.L', 'name': 'Antofagasta', 'domain': 'antofagasta.co.uk'},
            {'ticker': 'CRDA.L', 'name': 'Croda', 'domain': 'croda.com'},
            {'ticker': 'EXPN.L', 'name': 'Experian', 'domain': 'experianplc.com'},
            {'ticker': 'FERG.L', 'name': 'Ferguson', 'domain': 'fergusonplc.com'},
            {'ticker': 'FLTR.L', 'name': 'Flutter', 'domain': 'flutter.com'},
            {'ticker': 'HLMA.L', 'name': 'Halma', 'domain': 'halma.com'},
            {'ticker': 'III.L', 'name': '3i Group', 'domain': '3i.com'},
            {'ticker': 'INF.L', 'name': 'Informa', 'domain': 'informa.com'},
            {'ticker': 'IHG.L', 'name': 'IHG', 'domain': 'ihgplc.com'},
            {'ticker': 'JMAT.L', 'name': 'Johnson Matthey', 'domain': 'matthey.com'},
            {'ticker': 'KGF.L', 'name': 'Kingfisher', 'domain': 'kingfisher.com'},
            {'ticker': 'LAND.L', 'name': 'Land Securities', 'domain': 'landsec.com'},
            {'ticker': 'LGEN.L', 'name': 'Legal & General', 'domain': 'legalandgeneralgroup.com'},
            {'ticker': 'MNG.L', 'name': 'M&G', 'domain': 'mandg.com'},
            {'ticker': 'NXT.L', 'name': 'Next', 'domain': 'nextplc.co.uk'},
            {'ticker': 'PSON.L', 'name': 'Pearson', 'domain': 'pearson.com'},
            {'ticker': 'RKT.L', 'name': 'Reckitt', 'domain': 'reckitt.com'},
            {'ticker': 'RR.L', 'name': 'Rolls-Royce', 'domain': 'rolls-royce.com'},
            {'ticker': 'SGE.L', 'name': 'Sage', 'domain': 'sage.com'},
            {'ticker': 'SBRY.L', 'name': 'Sainsbury', 'domain': 'sainsburys.co.uk'},
            {'ticker': 'SGRO.L', 'name': 'Segro', 'domain': 'segro.com'},
            {'ticker': 'SVT.L', 'name': 'Severn Trent', 'domain': 'severntrent.com'},
            {'ticker': 'SMIN.L', 'name': 'Smiths Group', 'domain': 'smiths.com'},
            {'ticker': 'SPX.L', 'name': 'Spirax', 'domain': 'spiraxsarco.com'},
            {'ticker': 'TW.L', 'name': 'Taylor Wimpey', 'domain': 'taylorwimpey.co.uk'},
            {'ticker': 'TSCO.L', 'name': 'Tesco', 'domain': 'tescoplc.com'},
            {'ticker': 'UTG.L', 'name': 'United Utilities', 'domain': 'unitedutilities.com'},
            {'ticker': 'WTB.L', 'name': 'Whitbread', 'domain': 'whitbread.co.uk'},
            {'ticker': 'WPP.L', 'name': 'WPP', 'domain': 'wpp.com'},
        ]
        
        # DAX (Germany)
        dax = [
            {'ticker': 'SAP.DE', 'name': 'SAP', 'domain': 'sap.com'},
            {'ticker': 'SIE.DE', 'name': 'Siemens', 'domain': 'siemens.com'},
            {'ticker': 'AIR.DE', 'name': 'Airbus', 'domain': 'airbus.com'},
            {'ticker': 'ALV.DE', 'name': 'Allianz', 'domain': 'allianz.com'},
            {'ticker': 'BAS.DE', 'name': 'BASF', 'domain': 'basf.com'},
            {'ticker': 'BAYN.DE', 'name': 'Bayer', 'domain': 'bayer.com'},
            {'ticker': 'BMW.DE', 'name': 'BMW', 'domain': 'bmwgroup.com'},
            {'ticker': 'DAI.DE', 'name': 'Mercedes-Benz', 'domain': 'group.mercedes-benz.com'},
            {'ticker': 'DBK.DE', 'name': 'Deutsche Bank', 'domain': 'db.com'},
            {'ticker': 'DB1.DE', 'name': 'Deutsche Boerse', 'domain': 'deutsche-boerse.com'},
            {'ticker': 'DTE.DE', 'name': 'Deutsche Telekom', 'domain': 'telekom.com'},
            {'ticker': 'EOAN.DE', 'name': 'E.ON', 'domain': 'eon.com'},
            {'ticker': 'FRE.DE', 'name': 'Fresenius', 'domain': 'fresenius.com'},
            {'ticker': 'HEI.DE', 'name': 'Heidelberg Materials', 'domain': 'heidelbergmaterials.com'},
            {'ticker': 'HEN3.DE', 'name': 'Henkel', 'domain': 'henkel.com'},
            {'ticker': 'IFX.DE', 'name': 'Infineon', 'domain': 'infineon.com'},
            {'ticker': 'MRK.DE', 'name': 'Merck', 'domain': 'merckgroup.com'},
            {'ticker': 'MUV2.DE', 'name': 'Munich Re', 'domain': 'munichre.com'},
            {'ticker': 'RWE.DE', 'name': 'RWE', 'domain': 'rwe.com'},
            {'ticker': 'VOW3.DE', 'name': 'Volkswagen', 'domain': 'volkswagenag.com'},
            {'ticker': 'ADS.DE', 'name': 'Adidas', 'domain': 'adidas-group.com'},
            {'ticker': 'BEI.DE', 'name': 'Beiersdorf', 'domain': 'beiersdorf.com'},
            {'ticker': 'CON.DE', 'name': 'Continental', 'domain': 'continental.com'},
            {'ticker': 'HNR1.DE', 'name': 'Hannover Re', 'domain': 'hannover-re.com'},
            {'ticker': 'PUM.DE', 'name': 'Puma', 'domain': 'about.puma.com'},
            {'ticker': 'SHL.DE', 'name': 'Siemens Healthineers', 'domain': 'siemens-healthineers.com'},
            {'ticker': 'ZAL.DE', 'name': 'Zalando', 'domain': 'zalando.com'},
        ]
        
        # CAC 40 (France)
        cac = [
            {'ticker': 'MC.PA', 'name': 'LVMH', 'domain': 'lvmh.com'},
            {'ticker': 'OR.PA', 'name': "L'Oreal", 'domain': 'loreal.com'},
            {'ticker': 'SAN.PA', 'name': 'Sanofi', 'domain': 'sanofi.com'},
            {'ticker': 'TTE.PA', 'name': 'TotalEnergies', 'domain': 'totalenergies.com'},
            {'ticker': 'AIR.PA', 'name': 'Airbus', 'domain': 'airbus.com'},
            {'ticker': 'BN.PA', 'name': 'Danone', 'domain': 'danone.com'},
            {'ticker': 'BNP.PA', 'name': 'BNP Paribas', 'domain': 'bnpparibas.com'},
            {'ticker': 'CA.PA', 'name': 'Carrefour', 'domain': 'carrefour.com'},
            {'ticker': 'ACA.PA', 'name': 'Credit Agricole', 'domain': 'credit-agricole.com'},
            {'ticker': 'AI.PA', 'name': 'Air Liquide', 'domain': 'airliquide.com'},
            {'ticker': 'CS.PA', 'name': 'AXA', 'domain': 'axa.com'},
            {'ticker': 'DG.PA', 'name': 'Vinci', 'domain': 'vinci.com'},
            {'ticker': 'EN.PA', 'name': 'Bouygues', 'domain': 'bouygues.com'},
            {'ticker': 'ENGI.PA', 'name': 'Engie', 'domain': 'engie.com'},
            {'ticker': 'HO.PA', 'name': 'Thales', 'domain': 'thalesgroup.com'},
            {'ticker': 'KER.PA', 'name': 'Kering', 'domain': 'kering.com'},
            {'ticker': 'ORA.PA', 'name': 'Orange', 'domain': 'orange.com'},
            {'ticker': 'PUB.PA', 'name': 'Publicis', 'domain': 'publicisgroupe.com'},
            {'ticker': 'RMS.PA', 'name': 'Hermes', 'domain': 'hermes.com'},
            {'ticker': 'RNO.PA', 'name': 'Renault', 'domain': 'renaultgroup.com'},
            {'ticker': 'SAF.PA', 'name': 'Safran', 'domain': 'safran-group.com'},
            {'ticker': 'SGO.PA', 'name': 'Saint-Gobain', 'domain': 'saint-gobain.com'},
            {'ticker': 'SU.PA', 'name': 'Schneider Electric', 'domain': 'se.com'},
            {'ticker': 'GLE.PA', 'name': 'Societe Generale', 'domain': 'societegenerale.com'},
            {'ticker': 'VIE.PA', 'name': 'Veolia', 'domain': 'veolia.com'},
        ]
        
        # TSX (Canada)
        tsx = [
            {'ticker': 'SHOP.TO', 'name': 'Shopify', 'domain': 'shopify.com'},
            {'ticker': 'RY.TO', 'name': 'Royal Bank', 'domain': 'rbc.com'},
            {'ticker': 'TD.TO', 'name': 'TD Bank', 'domain': 'td.com'},
            {'ticker': 'ENB.TO', 'name': 'Enbridge', 'domain': 'enbridge.com'},
            {'ticker': 'CNR.TO', 'name': 'CN Rail', 'domain': 'cn.ca'},
            {'ticker': 'BMO.TO', 'name': 'Bank of Montreal', 'domain': 'bmo.com'},
            {'ticker': 'BNS.TO', 'name': 'Scotiabank', 'domain': 'scotiabank.com'},
            {'ticker': 'CP.TO', 'name': 'CP Rail', 'domain': 'cpr.ca'},
            {'ticker': 'TRP.TO', 'name': 'TC Energy', 'domain': 'tcenergy.com'},
            {'ticker': 'CNQ.TO', 'name': 'Canadian Natural', 'domain': 'cnrl.com'},
            {'ticker': 'BCE.TO', 'name': 'BCE', 'domain': 'bce.ca'},
            {'ticker': 'SU.TO', 'name': 'Suncor', 'domain': 'suncor.com'},
            {'ticker': 'CVE.TO', 'name': 'Cenovus', 'domain': 'cenovus.com'},
            {'ticker': 'CM.TO', 'name': 'CIBC', 'domain': 'cibc.com'},
            {'ticker': 'ABX.TO', 'name': 'Barrick Gold', 'domain': 'barrick.com'},
            {'ticker': 'MFC.TO', 'name': 'Manulife', 'domain': 'manulife.com'},
            {'ticker': 'WCN.TO', 'name': 'Waste Connections', 'domain': 'wasteconnections.com'},
            {'ticker': 'FNV.TO', 'name': 'Franco-Nevada', 'domain': 'franco-nevada.com'},
            {'ticker': 'TOU.TO', 'name': 'Tourmaline', 'domain': 'tourmalineoil.com'},
            {'ticker': 'NA.TO', 'name': 'National Bank', 'domain': 'nbc.ca'},
        ]
        
        # ASX (Australia)
        asx = [
            {'ticker': 'BHP.AX', 'name': 'BHP', 'domain': 'bhp.com'},
            {'ticker': 'CBA.AX', 'name': 'CommBank', 'domain': 'commbank.com.au'},
            {'ticker': 'CSL.AX', 'name': 'CSL', 'domain': 'csl.com'},
            {'ticker': 'WBC.AX', 'name': 'Westpac', 'domain': 'westpac.com.au'},
            {'ticker': 'NAB.AX', 'name': 'NAB', 'domain': 'nab.com.au'},
            {'ticker': 'ANZ.AX', 'name': 'ANZ', 'domain': 'anz.com'},
            {'ticker': 'WES.AX', 'name': 'Wesfarmers', 'domain': 'wesfarmers.com.au'},
            {'ticker': 'MQG.AX', 'name': 'Macquarie', 'domain': 'macquarie.com'},
            {'ticker': 'RIO.AX', 'name': 'Rio Tinto', 'domain': 'riotinto.com'},
            {'ticker': 'WOW.AX', 'name': 'Woolworths', 'domain': 'woolworthsgroup.com.au'},
            {'ticker': 'FMG.AX', 'name': 'Fortescue', 'domain': 'fmgl.com.au'},
            {'ticker': 'TLS.AX', 'name': 'Telstra', 'domain': 'telstra.com.au'},
            {'ticker': 'GMG.AX', 'name': 'Goodman', 'domain': 'goodman.com'},
            {'ticker': 'TCL.AX', 'name': 'Transurban', 'domain': 'transurban.com'},
            {'ticker': 'WDS.AX', 'name': 'Woodside', 'domain': 'woodside.com'},
            {'ticker': 'ALL.AX', 'name': 'Aristocrat', 'domain': 'aristocrat.com'},
            {'ticker': 'REA.AX', 'name': 'REA Group', 'domain': 'rea-group.com'},
            {'ticker': 'COL.AX', 'name': 'Coles', 'domain': 'colesgroup.com.au'},
            {'ticker': 'STO.AX', 'name': 'Santos', 'domain': 'santos.com'},
            {'ticker': 'QBE.AX', 'name': 'QBE', 'domain': 'qbe.com'},
        ]
        
        # Nikkei (Japan)
        nikkei = [
            {'ticker': '7203.T', 'name': 'Toyota', 'domain': 'global.toyota'},
            {'ticker': '6758.T', 'name': 'Sony', 'domain': 'sony.com'},
            {'ticker': '9984.T', 'name': 'SoftBank', 'domain': 'softbank.jp'},
            {'ticker': '6861.T', 'name': 'Keyence', 'domain': 'keyence.com'},
            {'ticker': '8306.T', 'name': 'Mitsubishi UFJ', 'domain': 'mufg.jp'},
            {'ticker': '7974.T', 'name': 'Nintendo', 'domain': 'nintendo.co.jp'},
            {'ticker': '6902.T', 'name': 'Denso', 'domain': 'denso.com'},
            {'ticker': '9432.T', 'name': 'NTT', 'domain': 'ntt.com'},
            {'ticker': '6098.T', 'name': 'Recruit', 'domain': 'recruit.co.jp'},
            {'ticker': '4063.T', 'name': 'Shin-Etsu', 'domain': 'shinetsu.co.jp'},
            {'ticker': '8035.T', 'name': 'Tokyo Electron', 'domain': 'tel.com'},
            {'ticker': '4502.T', 'name': 'Takeda', 'domain': 'takeda.com'},
            {'ticker': '4503.T', 'name': 'Astellas', 'domain': 'astellas.com'},
            {'ticker': '7267.T', 'name': 'Honda', 'domain': 'honda.com'},
            {'ticker': '6954.T', 'name': 'Fanuc', 'domain': 'fanuc.com'},
            {'ticker': '8058.T', 'name': 'Mitsubishi Corp', 'domain': 'mitsubishicorp.com'},
            {'ticker': '9434.T', 'name': 'SoftBank Corp', 'domain': 'softbank.jp'},
            {'ticker': '7741.T', 'name': 'Hoya', 'domain': 'hoya.com'},
            {'ticker': '9433.T', 'name': 'KDDI', 'domain': 'kddi.com'},
            {'ticker': '6367.T', 'name': 'Daikin', 'domain': 'daikin.com'},
        ]
        
        # HK/China
        hk = [
            {'ticker': '0700.HK', 'name': 'Tencent', 'domain': 'tencent.com'},
            {'ticker': '9988.HK', 'name': 'Alibaba', 'domain': 'alibaba.com'},
            {'ticker': '3690.HK', 'name': 'Meituan', 'domain': 'meituan.com'},
            {'ticker': '1299.HK', 'name': 'AIA', 'domain': 'aia.com'},
            {'ticker': '0941.HK', 'name': 'China Mobile', 'domain': 'chinamobileltd.com'},
            {'ticker': '0005.HK', 'name': 'HSBC', 'domain': 'hsbc.com'},
            {'ticker': '1398.HK', 'name': 'ICBC', 'domain': 'icbc.com.cn'},
            {'ticker': '3988.HK', 'name': 'Bank of China', 'domain': 'boc.cn'},
            {'ticker': '0939.HK', 'name': 'China Construction Bank', 'domain': 'ccb.com'},
            {'ticker': '0857.HK', 'name': 'PetroChina', 'domain': 'petrochina.com.cn'},
            {'ticker': '0386.HK', 'name': 'Sinopec', 'domain': 'sinopec.com'},
            {'ticker': '2318.HK', 'name': 'Ping An', 'domain': 'pingan.cn'},
            {'ticker': '1810.HK', 'name': 'Xiaomi', 'domain': 'mi.com'},
            {'ticker': '2020.HK', 'name': 'ANTA Sports', 'domain': 'anta.com'},
            {'ticker': '2382.HK', 'name': 'Sunny Optical', 'domain': 'sunnyoptical.com'},
        ]
        
        all_companies.extend([(c, 'FTSE100') for c in ftse])
        all_companies.extend([(c, 'DAX') for c in dax])
        all_companies.extend([(c, 'CAC40') for c in cac])
        all_companies.extend([(c, 'TSX') for c in tsx])
        all_companies.extend([(c, 'ASX') for c in asx])
        all_companies.extend([(c, 'Nikkei') for c in nikkei])
        all_companies.extend([(c, 'HK_China') for c in hk])
        
        return all_companies
    
    def find_ir_url(self, domain: str) -> Optional[str]:
        """Find IR URL"""
        patterns = [
            f"https://www.{domain}/investors",
            f"https://www.{domain}/en/investors",
            f"https://investors.{domain}",
            f"https://investor.{domain}",
            f"https://ir.{domain}",
        ]
        
        session = requests.Session()
        for url in patterns:
            try:
                r = session.head(url, headers=self.headers, timeout=5, allow_redirects=True)
                time.sleep(0.5)
                if r.status_code == 200:
                    return url
            except:
                continue
        return None
    
    def should_download(self, filename: str, text: str) -> Tuple[bool, int]:
        """Check if file should be downloaded. Returns (should_download, priority)"""
        combined = f"{filename} {text}".lower()
        
        # Exclude
        if any(ex in combined for ex in self.exclude):
            return (False, 0)
        
        # Must have earnings keyword
        if not any(kw in combined for kw in self.earnings_kw):
            return (False, 0)
        
        # Priority
        priority = 2 if any(hp in combined for hp in self.high_priority) else 1
        return (True, priority)
    
    def scrape_presentations(self, ir_url: str, ticker: str) -> List[Dict]:
        """Scrape earnings presentations"""
        presentations = []
        visited = set()
        session = requests.Session()
        
        def crawl(url: str, depth: int = 0):
            if depth > 2 or url in visited:
                return
            visited.add(url)
            
            try:
                r = session.get(url, headers=self.headers, timeout=10)
                time.sleep(self.delay)
                if r.status_code != 200:
                    return
                
                soup = BeautifulSoup(r.text, 'html.parser')
                
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    text = link.get_text().strip()
                    full_url = urljoin(url, href)
                    
                    if href.lower().endswith(('.pdf', '.ppt', '.pptx')):
                        should, priority = self.should_download(href, text)
                        if should:
                            presentations.append({
                                'url': full_url,
                                'filename': href.split('/')[-1],
                                'ticker': ticker,
                                'priority': priority
                            })
                    elif depth < 2:
                        if any(kw in href.lower() or kw in text.lower() for kw in 
                              ['earnings', 'results', 'financial', 'quarterly']):
                            if full_url.startswith(url[:30]):
                                crawl(full_url, depth + 1)
            except:
                pass
        
        crawl(ir_url)
        presentations.sort(key=lambda x: x['priority'], reverse=True)
        return presentations
    
    def download_file(self, url: str, path: Path) -> bool:
        """Download file"""
        session = requests.Session()
        try:
            r = session.get(url, headers=self.headers, timeout=30, stream=True)
            time.sleep(self.delay)
            if r.status_code == 200:
                with file_lock:
                    with open(path, 'wb') as f:
                        for chunk in r.iter_content(8192):
                            f.write(chunk)
                return True
        except:
            pass
        return False
    
    def scrape_company(self, company: Dict, region: str) -> Dict:
        """Scrape one company (thread function)"""
        ticker = company['ticker']
        name = company['name']
        domain = company['domain']
        
        with log_lock:
            logger.info(f"{name} ({ticker})...")
        
        result = {'ticker': ticker, 'name': name, 'region': region, 'found': 0, 'downloaded': 0}
        
        ir_url = self.find_ir_url(domain)
        if not ir_url:
            return result
        
        with log_lock:
            logger.info(f"  IR: {ir_url}")
        
        presentations = self.scrape_presentations(ir_url, ticker)
        result['found'] = len(presentations)
        
        if len(presentations) == 0:
            return result
        
        with log_lock:
            logger.info(f"  Found {len(presentations)} presentations")
        
        company_dir = self.output_dir / region / ticker
        company_dir.mkdir(parents=True, exist_ok=True)
        
        download_count = 0
        for pres in presentations:
            filename = pres['filename']
            path = company_dir / filename
            if path.exists():
                continue
            
            if self.download_file(pres['url'], path):
                with log_lock:
                    star = "⭐⭐" if pres['priority'] == 2 else "⭐"
                    logger.info(f"  {star} {filename}")
                download_count += 1
        
        result['downloaded'] = download_count
        return result
    
    def run(self):
        """Run parallel scraper"""
        logger.info("="*70)
        logger.info("GLOBAL EARNINGS SCRAPER - 8 THREADS")
        logger.info("="*70)
        
        all_companies = self.get_all_companies()
        logger.info(f"Total: {len(all_companies)} companies")
        logger.info(f"Threads: {self.num_threads}")
        logger.info("="*70)
        
        results = []
        
        with ThreadPoolExecutor(max_workers=self.num_threads) as executor:
            futures = {executor.submit(self.scrape_company, c, r): (c, r) 
                      for c, r in all_companies}
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                    
                    if len(results) % 10 == 0:
                        with file_lock:
                            pd.DataFrame(results).to_csv(self.output_dir / 'progress.csv', index=False)
                except Exception as e:
                    c, r = futures[future]
                    with log_lock:
                        logger.error(f"Error: {c['name']}: {e}")
        
        df = pd.DataFrame(results)
        df.to_csv(self.output_dir / 'final_results.csv', index=False)
        
        total = df['downloaded'].sum()
        
        logger.info("\n" + "="*70)
        logger.info("DONE!")
        logger.info(f"Total presentations: {total}")
        logger.info(f"Companies with presentations: {sum(1 for r in results if r['downloaded'] > 0)}")
        logger.info("\nBy region:")
        for region in df['region'].unique():
            count = df[df['region'] == region]['downloaded'].sum()
            logger.info(f"  {region}: {count}")
        logger.info("="*70)


def main():
    scraper = GlobalEarningsScraper(output_dir="global_earnings", num_threads=8)
    scraper.run()


if __name__ == "__main__":
    main()