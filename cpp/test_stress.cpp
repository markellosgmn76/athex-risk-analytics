#include "stress.hpp"
#include <iostream>
#include <limits>

void close(double actual, double expected) {
    if (!std::isfinite(actual) || std::abs(actual - expected) > 1e-9) {
        throw std::runtime_error("Numerical check failed.");
    }
}

template <class F>
void rejects(F fn) {
    try {
        fn();
    } catch (const std::invalid_argument&) {
        return;
    }
    throw std::runtime_error("Expected std::invalid_argument.");
}

int main() {
    // Synthetic test fixtures, not historical market data.
    const std::vector<double> exposures{10000.0, 6000.0, 7500.0};
    const std::vector<std::vector<double>> shocks{
        {-0.02, 0.05, -0.8 / 15.0}, {-1.0, 0.0, 0.0}
    };
    auto results = athex::stress_batch(exposures, shocks);
    close(results[0], -300.0);
    close(results[1], -10000.0);
    rejects([&] { athex::scenario_pnl(exposures, std::vector<double>{0.0}); });
    rejects([&] { athex::scenario_pnl(exposures, std::vector<double>{-1.1, 0.0, 0.0}); });
    rejects([&] { athex::scenario_pnl(exposures, std::vector<double>{0.0, NAN, 0.0}); });
    rejects([&] { athex::stress_batch(exposures, {}); });
    std::cout << "C++ stress scenario checks passed\n";
}
