"""Module containing name service package's constants."""

NAME_SERVICE_MULTIPLE = "Multiple: "

ANS_SUFFIX = "/ans"

NFD_SUFFIX = "/nfd"
NFD_APP_ID = 760937186
NFD_VERIFIED_CAALGO_KEY = "di5jYUFsZ28uMC5hcw=="
NFD_OWNER_KEY = "aS5vd25lci5h"
NFD_LOGICSIG_BYTECODE = [
    0x05,
    0x20,
    0x01,
    0x01,
    0x80,
    0x08,
    0x01,
    0x02,
    0x03,
    0x04,
    0x05,
    0x06,
    0x07,
    0x08,
    0x17,
    0x35,
    0x00,
    0x31,
    0x18,
    0x34,
    0x00,
    0x12,
    0x31,
    0x10,
    0x81,
    0x06,
    0x12,
    0x10,
    0x31,
    0x19,
    0x22,
    0x12,
    0x31,
    0x19,
    0x81,
    0x00,
    0x12,
    0x11,
    0x10,
    0x40,
    0x00,
    0x01,
    0x00,
    0x22,
    0x43,
    0x26,
    0x01,
]

#: NFD's reverse lookup: an address's primary NFD among those it is a verified
#: (caAlgo) address of. See docs/logbook.md (2026-11-30, nameservice/nfd.py).
NFD_LOOKUP_URL = "https://api.nf.domains/nfd/lookup"
NFD_LOOKUP_BATCH = 20
NFD_LOOKUP_TIMEOUT = 5
NFD_LOOKUP_CACHE_TTL = 24 * 60 * 60
NFD_LOOKUP_CACHE_PREFIX = "nfdname:"
