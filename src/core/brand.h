// The working name of the market. Change it here (and in assets/) once the final name is known.
#pragma once

namespace mk {

const char* const MARKET_ID = "market";                       // folder in applications/
const char* const SIGNED_COMMENT_PREFIX = "market catalog ";  // + serial, see openCatalog

// The published catalogue; its signature is at the same address + ".minisig".
const char* const CATALOG_URL =
    "https://raw.githubusercontent.com/misko903/pocketbook-market/main/catalog/catalog.json";

// New versions of the owner's own applications. A robot on GitHub signs them with a key of its own, see addOwnUpdates.
const char* const OWN_COMMENT_PREFIX = "market own ";  // + serial
const char* const OWN_URL = "https://raw.githubusercontent.com/misko903/pocketbook-market/own-updates/own.json";

// What users say, put together by tools/feedback.py. Not signed: it is only shown, see addFeedback.
const char* const FEEDBACK_URL = "https://raw.githubusercontent.com/misko903/pocketbook-market/feedback/feedback.json";
// Takes "It works for me" from the readers, without an account; anybody can read it. tools/feedback.py collects it there.
const char* const WORKS_URL = "https://ntfy.sh/pb-community-market-works";
// Downloads and release notes, put together by tools/stats.py. Not signed either, see addStats.
const char* const STATS_URL = "https://raw.githubusercontent.com/misko903/pocketbook-market/stats/stats.json";

}  // namespace mk
