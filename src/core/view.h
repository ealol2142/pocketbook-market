// Screen-independent pieces of the interface.
#pragma once
#include <string>
#include <vector>

#include "catalog.h"
#include "installer.h"

namespace mk {

// A list drawn as rows of equal height between top and bottom, page by page.
class Pager {
public:
    Pager(int top, int bottom, int rowHeight, int count);
    int perPage() const { return perPage_; }
    int pageCount() const;
    int page() const { return page_; }
    int first() const { return page_ * perPage_; }
    void next();
    void prev();
    void show(int index);     // turns to the page with this item

private:
    int perPage_, count_, page_ = 0;
};
// Bottom of the list area: the whole screen when all rows fit on it, else without the paging footer.
int pagerBottom(int top, int screenBottom, int footerHeight, int rowHeight, int count);

// Whether the market looks for a new catalogue by itself when it is opened: age are the seconds since the last time
// (negative: the clock was moved). Online once an hour; it switches Wi-Fi on for that at most once a day.
enum class AutoCheck { No, Check, ConnectFirst };
AutoCheck autoCheck(bool enabled, bool online, long long age);

// The id before or after the given one, "" at the ends and for an unknown one.
std::string neighbour(const std::vector<std::string>& ids, const std::string& id, int step);

int busyPercent(long long now, long long total, int elapsedSeconds);
// The serial of a catalogue is the time it was made, YYYYMMDDhhmm (the first eight were only counted).
std::string catalogDate(long long serial);
// "2026.12.7 (25. 12. 2026 14:10)", or only the date.
std::string catalogName(const Catalog& c);
std::string sizeText(long long bytes);  // "850 kB", "12,3 MB"
std::string categoryName(const std::string& category);
// The languages of an application by their own names: own is the current one, "" when it is not among them; others are at
// most max of the rest, the widespread ones first, and the number of those left out: "English, Deutsch +50".
struct Languages {
    std::string own, others;
};
Languages languageNames(const std::vector<std::string>& codes, const std::string& current, size_t max);
// "PB634 (3), PB635": the models on which users say it works, the most confirmed first, at most max of them.
std::string confirmedModels(const App& app, size_t max);
// Confirmations and comments together.
int reviewCount(const App& app);
// The line above a comment: "anna · PB634 · 0.3.10 · 2026-12-27", without what is not known.
std::string commentHeader(const Comment& c);
// "Tested on your model", "It should work", "Needs firmware 6.10 …"
std::string fitText(const Compatibility& c);
// Whether the lists offer the application: it runs on this reader, or it is already there.
bool offered(State state, const Compatibility& c);
// Second line of an application in a list.
std::string rowText(const App& app, State state, const Compatibility& c, const std::string& lang);
// Text for the user instead of an error of the core, the network or the server.
std::string errorText(const std::string& err, const Catalog& catalog, const std::string& lang);

// The form on GitHub with what the reader knows filled in, short enough for a QR code (qr.h). app: its name.
enum class Feedback { Bug, Works, Idea, Comment };
// A new issue for the developer of the application, with the application and the reader on its first line.
std::string developerUrl(const App& app, const std::string& version, const std::string& model, const std::string& firmware);
std::string addAppUrl();  // the form for a new application
std::string feedbackUrl(Feedback kind, const std::string& app, const std::string& version, const std::string& model,
                        const std::string& firmware);

}  // namespace mk
