// Standalone native research engine. Outputs aggregate metrics only.
#include "stress.hpp"
#include <algorithm>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>

int main() {
    try {
        std::string mode;
        if (!(std::cin >> mode)) throw std::invalid_argument("Missing mode");
        std::cout << std::setprecision(17);
        if (mode == "normal_mc") {
            double mu, sigma, confidence;
            unsigned long long seed;
            std::size_t n;
            if (!(std::cin >> mu >> sigma >> confidence >> n >> seed)
                || !std::isfinite(mu) || !std::isfinite(sigma) || sigma < 0
                || !(confidence > 0 && confidence < 1) || n < 100 || n > 10000000)
                throw std::invalid_argument("Invalid Monte Carlo parameters");
            std::mt19937_64 generator(seed);
            std::normal_distribution<double> standard(0.0, 1.0);
            std::vector<double> losses(n);
            for (double& loss : losses) {
                loss = -(mu + sigma * standard(generator));
                if (!std::isfinite(loss)) throw std::overflow_error("Non-finite simulated loss");
            }
            std::sort(losses.begin(), losses.end());
            auto rank = static_cast<std::size_t>(std::ceil(std::round(confidence * n * 1e10) / 1e10));
            double tail = std::round((1-confidence) * n * 1e10) / 1e10;
            std::size_t k = static_cast<std::size_t>(tail);
            double es = 0.0;
            for (std::size_t i = 0; i < k; ++i) es += losses[n-1-i];
            if (tail > k) es += (tail-k)*losses[n-1-k];
            std::cout << losses[std::max<std::size_t>(1,rank)-1] << ' '
                      << (tail > 0 ? es/tail : losses.back()) << '\n';
        } else if (mode == "stress") {
            std::size_t n;
            if (!(std::cin >> n) || n == 0 || n > 10000)
                throw std::invalid_argument("Invalid asset count");
            std::vector<double> exposures(n), shocks(n);
            for (double& e : exposures) if (!(std::cin >> e)) throw std::invalid_argument("Missing exposure");
            for (double& s : shocks) if (!(std::cin >> s)) throw std::invalid_argument("Missing shock");
            std::cout << athex::scenario_pnl(exposures,shocks) << '\n';
        } else throw std::invalid_argument("Unknown mode");
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
