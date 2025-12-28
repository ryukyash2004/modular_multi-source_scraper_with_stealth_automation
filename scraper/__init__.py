"""
Review scraper package.
"""
from scraper.base_scraper import BaseScraper
from scraper.g2_scraper import G2Scraper
from scraper.capterra_scraper import CapterraScraper
from scraper.trustradius_scraper import TrustRadiusScraper

__all__ = ['BaseScraper', 'G2Scraper', 'CapterraScraper', 'TrustRadiusScraper']

