#ifndef ATHEX_RISK_STRESS_HPP
#define ATHEX_RISK_STRESS_HPP

#include <cmath>
#include <span>
#include <stdexcept>
#include <vector>

namespace athex {

// Fixed long-only positions in EUR and scenario simple returns in decimal form.
// Each scenario produces hypothetical EUR P&L, not a probability forecast.
inline double scenario_pnl(std::span<const double> exposures,
                           std::span<const double> shocks) {
    if (exposures.empty() || exposures.size() != shocks.size()) {
        throw std::invalid_argument("Exposures and shocks must have equal non-zero lengths.");
    }
    double pnl = 0.0;
    for (std::size_t i = 0; i < exposures.size(); ++i) {
        if (!std::isfinite(exposures[i]) || exposures[i] < 0.0 ||
            !std::isfinite(shocks[i]) || shocks[i] < -1.0) {
            throw std::invalid_argument("Invalid exposure or simple return shock.");
        }
        pnl += exposures[i] * shocks[i];
        if (!std::isfinite(pnl)) {
            throw std::overflow_error("Scenario P&L overflow.");
        }
    }
    return pnl;
}

// A simple deterministic batch interface; no measured performance claim yet.
inline std::vector<double> stress_batch(
    std::span<const double> exposures,
    const std::vector<std::vector<double>>& scenarios) {
    if (scenarios.empty()) {
        throw std::invalid_argument("At least one scenario is required.");
    }
    std::vector<double> results;
    results.reserve(scenarios.size());
    for (const auto& shocks : scenarios) {
        results.push_back(scenario_pnl(exposures, shocks));
    }
    return results;
}

} // namespace athex
#endif
