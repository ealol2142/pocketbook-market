#pragma once
#include <string>

namespace mk {

std::string toLower(std::string s);  // ASCII only
std::string trim(const std::string& s);
std::string urlEncode(const std::string& s);
// For searching: lower case without accents, "Knižnica" -> "kniznica"; Latin and Cyrillic letters, UTF-8.
std::string foldText(const std::string& s);
bool startsWith(const std::string& s, const std::string& prefix);

}  // namespace mk
