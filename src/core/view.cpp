#include "view.h"

#include <ctime>

#include <algorithm>
#include <cmath>
#include <cstring>

#include "i18n.h"
#include "qr.h"
#include "util.h"

namespace mk {

Pager::Pager(int top, int bottom, int rowHeight, int count)
    : perPage_(std::max(1, (bottom - top) / std::max(1, rowHeight))),
      count_(std::max(0, count)) {}

int Pager::pageCount() const { return std::max(1, (count_ + perPage_ - 1) / perPage_); }
void Pager::next() { page_ = std::min(page_ + 1, pageCount() - 1); }
void Pager::prev() { page_ = std::max(page_ - 1, 0); }
void Pager::show(int index) { page_ = std::max(0, std::min(index / perPage_, pageCount() - 1)); }

std::string neighbour(const std::vector<std::string>& ids, const std::string& id, int step) {
    const auto it = std::find(ids.begin(), ids.end(), id);
    if (it == ids.end()) return "";
    const long at = (it - ids.begin()) + step;
    return at < 0 || at >= static_cast<long>(ids.size()) ? "" : ids[at];
}

int pagerBottom(int top, int screenBottom, int footerHeight, int rowHeight, int count) {
    int fit = (screenBottom - top) / std::max(1, rowHeight);
    return count <= fit ? screenBottom : screenBottom - footerHeight;
}

int busyPercent(long long now, long long total, int elapsedSeconds) {
    if (total > 0) return static_cast<int>(std::min(100LL, now * 100 / total));
    return static_cast<int>(95.0 * (1.0 - std::exp(-elapsedSeconds / 40.0)));  // never looks finished
}

AutoCheck autoCheck(bool enabled, bool online, long long age) {
    if (!enabled || (age >= 0 && age < (online ? 1 : 24) * 60 * 60)) return AutoCheck::No;
    return online ? AutoCheck::Check : AutoCheck::ConnectFirst;
}

std::string catalogDate(long long serial) {
    if (serial < 200000000000LL) return "#" + std::to_string(serial);
    std::tm t = {};
    t.tm_min = static_cast<int>(serial % 100);
    t.tm_hour = static_cast<int>(serial / 100 % 100);
    t.tm_mday = static_cast<int>(serial / 10000 % 100);
    t.tm_mon = static_cast<int>(serial / 1000000 % 100) - 1;
    t.tm_year = static_cast<int>(serial / 100000000) - 1900;
    char text[64];
    return std::string(text, std::strftime(text, sizeof text, T("date_format"), &t));
}

std::string catalogName(const Catalog& c) {
    const std::string date = catalogDate(c.serial);
    return c.version.empty() ? date : c.version + " (" + date + ")";
}

std::string sizeText(long long bytes) {
    if (bytes <= 0) return "";
    const long long kb = (bytes + 1023) / 1024;
    if (kb < 1024) return std::to_string(kb) + " kB";
    const long long tenths = (bytes * 10 + 512 * 1024) / (1024 * 1024);
    return std::to_string(tenths / 10) + T("decimal_point") + std::to_string(tenths % 10) + " MB";
}

std::string categoryName(const std::string& category) {
    const std::string key = "cat_" + category;
    const char* name = T(key.c_str());
    return key == name ? category : name;
}

std::string languageNames(const std::vector<std::string>& codes, const std::string& current, size_t max) {
    static const struct {
        const char *code, *name;
    } NAMES[] = {{"en", "English"},    {"sk", "Slovenčina"}, {"cs", "Čeština"},    {"de", "Deutsch"},  {"pl", "Polski"},
                 {"fr", "Français"},   {"es", "Español"},    {"it", "Italiano"},   {"uk", "Українська"}, {"ru", "Русский"},
                 {"hu", "Magyar"},     {"nl", "Nederlands"}, {"pt", "Português"},  {"ro", "Română"},   {"sl", "Slovenščina"},
                 {"hr", "Hrvatski"},   {"da", "Dansk"},      {"sv", "Svenska"},    {"no", "Norsk"},    {"fi", "Suomi"},
                 {"tr", "Türkçe"}};
    auto has = [&codes](const std::string& c) { return std::find(codes.begin(), codes.end(), c) != codes.end(); };
    std::vector<std::string> names;
    for (const auto& n : NAMES)
        if (has(n.code)) names.insert(n.code == current ? names.begin() : names.end(), n.name);
    if (names.size() > max) names.resize(max);
    std::string out;
    for (const std::string& n : names) out += (out.empty() ? "" : ", ") + n;
    const size_t more = codes.size() - names.size();  // also those without a name here
    if (more) out += (out.empty() ? "+" : " +") + std::to_string(more);
    return out;
}

namespace {
std::string readerName(const std::string& model) {  // "743k3" -> "PB743K3"
    std::string out = "PB";
    for (char c : model) out += c >= 'a' && c <= 'z' ? static_cast<char>(c - 'a' + 'A') : c;
    return out;
}
}  // namespace

std::string confirmedModels(const App& app, size_t max) {
    std::vector<std::pair<std::string, int>> models(app.confirmed.begin(), app.confirmed.end());
    std::stable_sort(models.begin(), models.end(),
                     [](const std::pair<std::string, int>& a, const std::pair<std::string, int>& b) { return a.second > b.second; });
    std::string out;
    for (size_t i = 0; i < models.size() && i < max; ++i) {
        out += (i ? ", " : "") + readerName(models[i].first);
        if (models[i].second > 1) out += " (" + std::to_string(models[i].second) + ")";
    }
    if (models.size() > max) out += " +" + std::to_string(models.size() - max);
    return out;
}

int reviewCount(const App& app) {
    int n = static_cast<int>(app.comments.size());
    for (const auto& m : app.confirmed) n += m.second;
    return n;
}

std::string commentHeader(const Comment& c) {
    std::string out;
    for (const std::string& s : {c.by, c.model.empty() ? "" : readerName(c.model), c.version, c.date})
        if (!s.empty()) out += (out.empty() ? "" : " · ") + s;
    return out;
}

std::string fitText(const Compatibility& c) {
    if (c.fit == Fit::Tested) return T("fit_tested");
    if (c.fit == Fit::Likely) return T("fit_likely");
    if (c.why == Why::FirmwareOld) return Tf("fit_old", c.firmware.c_str());
    if (c.why == Why::FirmwareNew) return Tf("fit_new", c.firmware.c_str());
    return T("fit_platform");
}

bool offered(State state, const Compatibility& c) { return state != State::None || c.fit != Fit::No; }

std::string rowText(const App& app, State state, const Compatibility& c, const std::string& lang) {
    const char* what = state == State::Update      ? "state_update"
                       : state == State::Installed ? "state_installed"
                       : state == State::Changed   ? "state_installed"
                       : state == State::Manual    ? "state_manual"
                                                   : nullptr;
    if (what) return std::string(T(what)) + " · " + pick(app.summary, lang);
    if (c.fit == Fit::No) return fitText(c);
    return std::string(T(c.fit == Fit::Tested ? "row_tested" : "row_likely")) + " · " + pick(app.summary, lang);
}

std::string errorText(const std::string& err, const Catalog& catalog, const std::string& lang) {
    auto is = [&](const char* prefix) { return startsWith(err, prefix); };
    if (is("conflict: ")) {
        const std::string id = err.substr(std::strlen("conflict: "));
        const App* other = catalog.find(id);
        return Tf("err_conflict", (other ? pick(other->name, lang) : id).c_str());
    }
    if (is("package: not the approved")) return T("err_changed");
    if (is("package: ")) return Tf("err_package", err.c_str() + std::strlen("package: "));
    if (is("catalog: not published")) return T("err_unpublished");
    if (is("catalog: newer format")) return T("err_format");
    if (is("catalog: ")) return T("err_catalog");
    if (is("no space")) return T("err_space");
    if (is("write: ") || is("cannot write")) return T("err_write");
    if (is("curl ")) return T("err_network");
    if (is("HTTP ")) return Tf("err_server", err.c_str());
    return Tf("err_other", err.c_str());
}

namespace {
const char* const FORMS = "https://github.com/misko903/pocketbook-market/issues/new?template=";
}

std::string developerUrl(const App& app, const std::string& version, const std::string& model, const std::string& firmware) {
    if (!startsWith(app.source, "https://github.com/")) return app.source;
    std::string about = pick(app.name, "en") + (version.empty() ? "" : " " + version);
    for (const std::string& s : {model, firmware})
        if (!s.empty()) about += ", " + s;
    const std::string form = app.source + "/issues/new", url = form + "?body=" + urlEncode(about + "\n\n");
    return url.size() <= QR_MAX_BYTES ? url : form;
}

std::string addAppUrl() { return std::string(FORMS) + "appka.yml"; }

std::string feedbackUrl(Feedback kind, const std::string& app, const std::string& version, const std::string& model,
                        const std::string& firmware) {
    const std::string form = std::string(FORMS) +
                             (kind == Feedback::Bug ? "chyba.yml" : kind == Feedback::Works ? "funguje.yml" : kind == Feedback::Comment ? "komentar.yml" : "napad.yml");
    if (kind == Feedback::Idea) return form;
    std::string url = form;
    // in the order of importance: what does not fit any more is left for the user to write
    auto add = [&url](const char* field, const std::string& value) {
        const std::string part = std::string("&") + field + "=" + urlEncode(value);
        if (!value.empty() && url.size() + part.size() <= QR_MAX_BYTES) url += part;
    };
    add("app", app);
    add("model", model);
    add("version", version);
    add("firmware", firmware);
    return url;
}

}  // namespace mk
