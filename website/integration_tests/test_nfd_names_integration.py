"""Integration tests of the NFD reverse lookup, against NFD's public API.

ASA Stats' own NFD: asastats.algo has the address below as its verified one.
"""

from django.core.cache import cache
from django.test import TestCase

from nameservice.nfd import primary_names

ASASTATS_NFD_ADDRESS = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
#: The API documentation's example address; no NFD links it (checked 2026-11-30).
NO_NFD_ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"


class NfdNamesIntegrationTest(TestCase):
    """The names come back for linked addresses only."""

    def setUp(self):
        cache.clear()

    def test_nfd_names_integration_primary_names(self):
        names = primary_names([ASASTATS_NFD_ADDRESS, NO_NFD_ADDRESS])
        self.assertEqual(names, {ASASTATS_NFD_ADDRESS: "asastats.algo"})

    def test_nfd_names_integration_no_name_at_all(self):
        self.assertEqual(primary_names([NO_NFD_ADDRESS]), {})
