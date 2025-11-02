"""
COMPLETE IR SITE MAPPER & PDF DOWNLOADER - IMPROVED
====================================================
1. Maps entire IR site structure (all subsections)
2. Aggressively extracts ALL PDFs from every page
3. Better logging to show what's being found

Key improvements:
- More aggressive PDF extraction with multiple methods
- Better pattern matching for ~/media/ style links
- Logs each PDF found for visibility
- Tries harder to find embedded PDFs in JavaScript/JSON
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import json
import os
import time
from datetime import datetime
from urllib.parse import urljoin, urlparse, unquote
import logging
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CompleteSiteMapper:
    
    def __init__(self, ir_urls_file='complete_ir_urls/all_ir_urls.json', 
                 output_dir='pdf_downloads'):
        self.ir_urls_file = ir_urls_file
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        
        self.ir_mappings = {}
        self.all_pdfs = []
        self.site_maps = {}  # Store site structure
        
        self.download_stats = {
            'total_companies': 0,
            'total_pages_crawled': 0,
            'total_pdfs_found': 0,
            'total_pdfs_downloaded': 0
        }
    
    def load_ir_urls(self):
        """Load IR URLs"""
        logger.info(f"📥 Loading IR URLs from {self.ir_urls_file}...")
        
        with open(self.ir_urls_file, 'r') as f:
            self.ir_mappings = json.load(f)
        
        self.download_stats['total_companies'] = len(self.ir_mappings)
        logger.info(f"✅ Loaded {len(self.ir_mappings)} companies")
        
        return self.ir_mappings
    
    def map_entire_site(self, base_url, max_pages=100):
        """
        Map ENTIRE IR site structure
        
        STRATEGY:
        1. Start at base IR URL
        2. Find ALL links on same domain
        3. Categorize by section (presentations, earnings, reports, etc.)
        4. Return complete site map
        
        Returns:
        {
            'all_pages': [list of all URLs],
            'by_category': {
                'presentations': [...],
                'financial-releases': [...],
                'earnings': [...],
                'reports': [...],
                'events': [...],
                'sec-filings': [...],
                'other': [...]
            }
        }
        """
        logger.info(f"   🗺️  Mapping entire IR site structure...")
        
        visited = set()
        to_visit = [base_url]
        all_pages = []
        by_category = defaultdict(list)
        
        base_domain = urlparse(base_url).netloc.replace('www.', '')
        
        while to_visit and len(visited) < max_pages:
            url = to_visit.pop(0)
            
            if url in visited:
                continue
            
            visited.add(url)
            
            try:
                response = self.session.get(url, timeout=10, verify=False)
                if response.status_code != 200:
                    continue
                
                all_pages.append(url)
                
                # Categorize this page
                category = self._categorize_url(url)
                by_category[category].append(url)
                
                # Find all links
                soup = BeautifulSoup(response.text, 'html.parser')
                
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    full_url = urljoin(url, href)
                    
                    # Only follow same-domain links
                    link_domain = urlparse(full_url).netloc.replace('www.', '')
                    
                    if link_domain == base_domain and full_url not in visited:
                        # Clean URL (remove fragments)
                        clean_url = full_url.split('#')[0].split('?')[0]
                        
                        # Only add HTML pages (not PDFs, images, etc.)
                        if not self._is_file_url(clean_url):
                            to_visit.append(clean_url)
                
                time.sleep(0.2)  # Be polite
                
            except Exception as e:
                logger.debug(f"Error mapping {url}: {e}")
                continue
        
        logger.info(f"      ✅ Mapped {len(all_pages)} pages")
        
        # Log categories found
        for category, urls in by_category.items():
            if urls:
                logger.info(f"      📁 {category}: {len(urls)} pages")
        
        return {
            'all_pages': all_pages,
            'by_category': dict(by_category)
        }
    
    def _categorize_url(self, url):
        """
        Categorize URL by type
        
        Categories:
        - presentations
        - financial-releases / earnings
        - reports / annual-reports
        - sec-filings
        - events / webcasts
        - press / news
        - governance
        - other
        """
        url_lower = url.lower()
        
        # Presentations
        if any(k in url_lower for k in ['presentation', 'slide', 'deck']):
            return 'presentations'
        
        # Financial releases / Earnings
        if any(k in url_lower for k in ['financial-release', 'earning', 'quarterly-result', 'results']):
            return 'financial-releases'
        
        # Reports
        if any(k in url_lower for k in ['annual-report', 'report', 'publication']):
            return 'reports'
        
        # SEC filings
        if any(k in url_lower for k in ['sec-filing', 'filing', 'edgar']):
            return 'sec-filings'
        
        # Events
        if any(k in url_lower for k in ['event', 'webcast', 'conference', 'meeting']):
            return 'events'
        
        # Press/News
        if any(k in url_lower for k in ['press', 'news', 'media']):
            return 'press'
        
        # Governance
        if any(k in url_lower for k in ['governance', 'board', 'committee']):
            return 'governance'
        
        return 'other'
    
    def _is_file_url(self, url):
        """Check if URL is a file (PDF, image, etc.)"""
        file_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.zip', '.doc', '.docx', '.xls', '.xlsx']
        url_lower = url.lower()
        return any(url_lower.endswith(ext) for ext in file_extensions)
    
    def find_all_pdfs_in_sitemap(self, site_map):
        """
        Find ALL PDFs across entire site map
        
        Args:
            site_map: Output from map_entire_site()
        
        Returns:
            List of PDF URLs with metadata
        """
        all_pdfs = []
        
        # Prioritize certain categories
        priority_categories = [
            'presentations',
            'financial-releases',
            'reports',
            'events',
            'sec-filings'
        ]
        
        # First check priority categories
        for category in priority_categories:
            if category in site_map['by_category']:
                logger.info(f"      🔍 Checking {category} pages...")
                for page_url in site_map['by_category'][category]:
                    pdfs = self._extract_pdfs_from_page(page_url)
                    if pdfs:
                        logger.info(f"         📄 Found {len(pdfs)} PDFs on {page_url}")
                    for pdf_url in pdfs:
                        all_pdfs.append({
                            'url': pdf_url,
                            'source_page': page_url,
                            'category': category
                        })
        
        # Then check all other pages
        logger.info(f"      🔍 Checking remaining pages...")
        for page_url in site_map['all_pages']:
            # Skip if already checked
            already_checked = any(
                page_url in site_map['by_category'].get(cat, []) 
                for cat in priority_categories
            )
            if not already_checked:
                pdfs = self._extract_pdfs_from_page(page_url)
                if pdfs:
                    logger.info(f"         📄 Found {len(pdfs)} PDFs on {page_url}")
                for pdf_url in pdfs:
                    all_pdfs.append({
                        'url': pdf_url,
                        'source_page': page_url,
                        'category': 'other'
                    })
        
        # Deduplicate PDFs
        unique_pdfs = {}
        for pdf in all_pdfs:
            if pdf['url'] not in unique_pdfs:
                unique_pdfs[pdf['url']] = pdf
        
        logger.info(f"      ✅ Total unique PDFs after deduplication: {len(unique_pdfs)}")
        return list(unique_pdfs.values())
    
    def _extract_pdfs_from_page(self, url):
        """
        Extract all PDF URLs from a page - IMPROVED VERSION
        
        Uses multiple aggressive extraction methods:
        1. <a> tags with href to PDFs
        2. Regex search in raw HTML for any PDF URLs
        3. Special handling for ~/media/ style paths
        4. Q4 CDN pattern detection
        5. Data attributes and JavaScript object inspection
        """
        pdfs = set()
        
        try:
            response = self.session.get(url, timeout=10, verify=False)
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            base_url = url
            
            # METHOD 1: Find <a> tags with PDF links
            for link in soup.find_all('a', href=True):
                href = link['href']
                
                # Handle ~/media/ style paths specially
                if href.startswith('~/'):
                    # Extract domain from current URL
                    parsed = urlparse(url)
                    base_domain = f"{parsed.scheme}://{parsed.netloc}"
                    # Remove ~ and create full URL
                    clean_href = href.lstrip('~')
                    full_url = base_domain + clean_href
                else:
                    full_url = urljoin(url, href)
                
                if self._is_pdf_link(full_url):
                    pdfs.add(full_url)
                    logger.debug(f"            [Method 1] {full_url}")
            
            # METHOD 2: Aggressive regex search in HTML source
            # Pattern for standard PDF URLs
            pdf_patterns = [
                r'(https?://[^\s\'"<>]+\.pdf[^\s\'"<>]*)',  # Standard https URLs
                r'(//[^\s\'"<>]+\.pdf[^\s\'"<>]*)',  # Protocol-relative URLs
                r'(/[^\s\'"<>]+\.pdf[^\s\'"<>]*)',  # Absolute paths
                r'(~/[^\s\'"<>]+\.pdf[^\s\'"<>]*)',  # ~/ style paths
            ]
            
            for pattern in pdf_patterns:
                matches = re.findall(pattern, html, re.IGNORECASE)
                for match in matches:
                    # Clean up the match
                    pdf_url = match.strip()
                    
                    # Remove trailing quotes, brackets, etc.
                    pdf_url = re.sub(r'["\')}\]]+$', '', pdf_url)
                    
                    # Convert to full URL
                    if pdf_url.startswith('~/'):
                        parsed = urlparse(url)
                        base_domain = f"{parsed.scheme}://{parsed.netloc}"
                        pdf_url = base_domain + pdf_url.lstrip('~')
                    elif pdf_url.startswith('//'):
                        parsed = urlparse(url)
                        pdf_url = f"{parsed.scheme}:{pdf_url}"
                    elif pdf_url.startswith('/'):
                        parsed = urlparse(url)
                        base_domain = f"{parsed.scheme}://{parsed.netloc}"
                        pdf_url = base_domain + pdf_url
                    
                    if self._is_pdf_link(pdf_url) and pdf_url.startswith('http'):
                        pdfs.add(pdf_url)
                        logger.debug(f"            [Method 2] {pdf_url}")
            
            # METHOD 3: Q4 CDN detection
            q4_pattern = r'https://s(\d+)\.q4cdn\.com/(\d{9})'
            q4_matches = re.findall(q4_pattern, html)
            if q4_matches:
                server_num, company_id = q4_matches[0]
                # Look for all Q4 PDF patterns
                q4_pdf_pattern = rf'https://s\d+\.q4cdn\.com/{company_id}/files/[^"\'>\s]+\.pdf'
                q4_pdfs = re.findall(q4_pdf_pattern, html, re.IGNORECASE)
                for q4_pdf in q4_pdfs:
                    pdfs.add(q4_pdf)
                    logger.debug(f"            [Method 3-Q4] {q4_pdf}")
            
            # METHOD 4: Search in data attributes
            for elem in soup.find_all(attrs={'data-url': True}):
                data_url = elem['data-url']
                full_url = urljoin(url, data_url)
                if self._is_pdf_link(full_url):
                    pdfs.add(full_url)
                    logger.debug(f"            [Method 4] {full_url}")
            
            # METHOD 5: Look for PDF links in JavaScript/JSON structures
            # Find script tags that might contain PDF URLs
            for script in soup.find_all('script'):
                script_text = script.string
                if script_text:
                    # Search for PDF URLs in script content
                    for pattern in pdf_patterns:
                        matches = re.findall(pattern, script_text, re.IGNORECASE)
                        for match in matches:
                            pdf_url = match.strip().rstrip('",\']}')
                            
                            # Convert to full URL
                            if pdf_url.startswith('~/'):
                                parsed = urlparse(url)
                                base_domain = f"{parsed.scheme}://{parsed.netloc}"
                                pdf_url = base_domain + pdf_url.lstrip('~')
                            elif pdf_url.startswith('//'):
                                parsed = urlparse(url)
                                pdf_url = f"{parsed.scheme}:{pdf_url}"
                            elif pdf_url.startswith('/') and not pdf_url.startswith('//'):
                                parsed = urlparse(url)
                                base_domain = f"{parsed.scheme}://{parsed.netloc}"
                                pdf_url = base_domain + pdf_url
                            
                            if self._is_pdf_link(pdf_url) and pdf_url.startswith('http'):
                                pdfs.add(pdf_url)
                                logger.debug(f"            [Method 5-JS] {pdf_url}")
            
        except Exception as e:
            logger.debug(f"Error extracting PDFs from {url}: {e}")
        
        return list(pdfs)
    
    def _is_pdf_link(self, url):
        """Check if URL is a PDF - IMPROVED"""
        if not url:
            return False
        url_lower = url.lower()
        # Check for .pdf extension with optional query params or fragments
        return (url_lower.endswith('.pdf') or 
                '.pdf?' in url_lower or 
                '.pdf#' in url_lower or
                url_lower.endswith('.pdf"') or
                url_lower.endswith(".pdf'"))
    
    def _get_safe_filename(self, ticker, pdf_info, index):
        """Generate safe filename"""
        url = pdf_info['url']
        category = pdf_info['category']
        
        path = urlparse(url).path
        filename = os.path.basename(path)
        filename = unquote(filename)
        filename = re.sub(r'[^\w\s\-\.]', '_', filename)
        
        if not filename.lower().endswith('.pdf'):
            filename += '.pdf'
        
        if len(filename) > 80:
            filename = filename[:70] + '.pdf'
        
        # Add category prefix
        return f"{ticker}_{category}_{index:03d}_{filename}"
    
    def download_pdf(self, url, output_path):
        """Download a PDF"""
        try:
            response = self.session.get(url, timeout=30, verify=False, stream=True)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Verify it's actually a PDF
            if os.path.getsize(output_path) < 1000:
                os.remove(output_path)
                return False
            
            return True
            
        except Exception as e:
            logger.debug(f"Download failed: {e}")
            return False
    
    def process_company(self, ticker, info):
        """Process one company - complete site mapping + PDF download"""
        company_name = info['company']
        ir_url = info['ir_url']
        
        logger.info(f"\n{'='*70}")
        logger.info(f"🏢 [{ticker}] {company_name}")
        logger.info(f"   IR: {ir_url}")
        
        company_dir = os.path.join(self.output_dir, ticker)
        os.makedirs(company_dir, exist_ok=True)
        
        # STEP 1: Map entire site
        try:
            site_map = self.map_entire_site(ir_url, max_pages=100)
            self.site_maps[ticker] = site_map
            self.download_stats['total_pages_crawled'] += len(site_map['all_pages'])
        except Exception as e:
            logger.error(f"   ❌ Site mapping failed: {e}")
            return self._empty_result(ticker, company_name, ir_url)
        
        # STEP 2: Find all PDFs across entire site
        logger.info(f"   🔍 Searching for PDFs across all pages...")
        try:
            all_pdfs = self.find_all_pdfs_in_sitemap(site_map)
            logger.info(f"   ✅ Found {len(all_pdfs)} unique PDFs")
        except Exception as e:
            logger.error(f"   ❌ PDF search failed: {e}")
            return self._empty_result(ticker, company_name, ir_url)
        
        if not all_pdfs:
            logger.info(f"   ⚠️  No PDFs found")
            return self._empty_result(ticker, company_name, ir_url)
        
        # STEP 3: Download all PDFs
        logger.info(f"   ⬇️  Downloading {len(all_pdfs)} PDFs...")
        downloaded = 0
        pdf_records = []
        
        for idx, pdf_info in enumerate(all_pdfs, 1):
            pdf_url = pdf_info['url']
            filename = self._get_safe_filename(ticker, pdf_info, idx)
            output_path = os.path.join(company_dir, filename)
            
            # Skip if exists
            if os.path.exists(output_path):
                downloaded += 1
                pdf_records.append({
                    'url': pdf_url,
                    'filename': filename,
                    'category': pdf_info['category'],
                    'source_page': pdf_info['source_page'],
                    'status': 'exists'
                })
                continue
            
            # Download
            if self.download_pdf(pdf_url, output_path):
                size = os.path.getsize(output_path)
                logger.info(f"      ✅ [{idx}/{len(all_pdfs)}] {filename} ({size/1024:.0f}KB)")
                downloaded += 1
                pdf_records.append({
                    'url': pdf_url,
                    'filename': filename,
                    'category': pdf_info['category'],
                    'source_page': pdf_info['source_page'],
                    'size': size,
                    'status': 'downloaded'
                })
            else:
                logger.error(f"      ❌ [{idx}/{len(all_pdfs)}] {filename}")
                pdf_records.append({
                    'url': pdf_url,
                    'filename': filename,
                    'category': pdf_info['category'],
                    'source_page': pdf_info['source_page'],
                    'status': 'failed'
                })
            
            time.sleep(0.3)
        
        logger.info(f"   📊 Result: {downloaded}/{len(all_pdfs)} PDFs downloaded")
        
        self.download_stats['total_pdfs_found'] += len(all_pdfs)
        self.download_stats['total_pdfs_downloaded'] += downloaded
        
        return {
            'ticker': ticker,
            'company': company_name,
            'ir_url': ir_url,
            'sector': info.get('sector', ''),
            'pages_mapped': len(site_map['all_pages']),
            'pdfs_found': len(all_pdfs),
            'pdfs_downloaded': downloaded,
            'site_structure': site_map['by_category'],
            'pdf_details': pdf_records
        }
    
    def _empty_result(self, ticker, company_name, ir_url):
        """Empty result"""
        return {
            'ticker': ticker,
            'company': company_name,
            'ir_url': ir_url,
            'pages_mapped': 0,
            'pdfs_found': 0,
            'pdfs_downloaded': 0,
            'pdf_details': []
        }
    
    def process_all_companies(self, max_companies=None):
        """Process all companies"""
        logger.info("\n" + "="*70)
        logger.info("🚀 COMPLETE SITE MAPPER & PDF DOWNLOADER")
        logger.info("="*70)
        
        companies = list(self.ir_mappings.items())
        if max_companies:
            companies = companies[:max_companies]
        
        for idx, (ticker, info) in enumerate(companies, 1):
            logger.info(f"\n[{idx}/{len(companies)}]")
            result = self.process_company(ticker, info)
            self.all_pdfs.append(result)
            
            if idx % 5 == 0:
                self._save_results()
        
        self._save_results()
    
    def _save_results(self):
        """Save all results"""
        # Main results
        with open(os.path.join(self.output_dir, 'download_results.json'), 'w') as f:
            json.dump({
                'stats': self.download_stats,
                'timestamp': datetime.now().isoformat(),
                'companies': self.all_pdfs
            }, f, indent=2)
        
        # Site maps
        with open(os.path.join(self.output_dir, 'site_maps.json'), 'w') as f:
            json.dump(self.site_maps, f, indent=2)
        
        # Summary CSV
        if self.all_pdfs:
            df = pd.DataFrame([{
                'ticker': r['ticker'],
                'company': r['company'],
                'sector': r.get('sector', ''),
                'ir_url': r['ir_url'],
                'pages_mapped': r['pages_mapped'],
                'pdfs_found': r['pdfs_found'],
                'pdfs_downloaded': r['pdfs_downloaded']
            } for r in self.all_pdfs])
            df.to_csv(os.path.join(self.output_dir, 'download_summary.csv'), index=False)
        
        logger.info(f"💾 Progress saved")
    
    def run(self, max_companies=None):
        """Run complete pipeline"""
        start = datetime.now()
        
        logger.info("\n" + "="*70)
        logger.info("🚀 COMPLETE IR SITE MAPPER & PDF DOWNLOADER - IMPROVED")
        logger.info("="*70)
        
        self.load_ir_urls()
        self.process_all_companies(max_companies=max_companies)
        
        duration = datetime.now() - start
        
        logger.info("\n" + "="*70)
        logger.info("✅ COMPLETE!")
        logger.info("="*70)
        logger.info(f"Companies: {len(self.all_pdfs)}")
        logger.info(f"Pages mapped: {self.download_stats['total_pages_crawled']}")
        logger.info(f"PDFs found: {self.download_stats['total_pdfs_found']}")
        logger.info(f"PDFs downloaded: {self.download_stats['total_pdfs_downloaded']}")
        logger.info(f"Duration: {duration}")
        
        if self.all_pdfs:
            logger.info("\n📊 TOP 10 BY PDF COUNT:")
            sorted_results = sorted(self.all_pdfs, key=lambda x: x['pdfs_downloaded'], reverse=True)
            for i, r in enumerate(sorted_results[:10], 1):
                logger.info(f"   {i}. {r['ticker']}: {r['pdfs_downloaded']} PDFs from {r['pages_mapped']} pages")


if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    mapper = CompleteSiteMapper(
        ir_urls_file='complete_ir_urls/all_ir_urls.json',
        output_dir='pdf_downloads'
    )
    
    # Test with 5 companies first
    mapper.run(max_companies=5)